"""Aegis Council API + web UI. Run: uvicorn aegis.main:app --port 8000"""
from __future__ import annotations

import logging
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse

from . import __version__
from .config import get_settings
from .pipeline import AegisPipeline
from .schemas import AnalyzeResponse, CouncilResponse, TextRequest

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("aegis")

settings = get_settings()
pipeline = AegisPipeline(settings)
STATIC = Path(__file__).parent / "static"

app = FastAPI(
    title="Aegis Council",
    version=__version__,
    description="Free, open-source LLM sensitive-data leakage prevention: "
                "deterministic redaction, multi-model consensus, rule-based governance, "
                "tamper-evident audit.",
)

_hits: dict[str, deque] = defaultdict(deque)


def rate_limit(request: Request) -> None:
    now = time.time()
    bucket = _hits[request.client.host if request.client else "unknown"]
    while bucket and bucket[0] < now - 60:
        bucket.popleft()
    if len(bucket) >= settings.rate_limit_per_minute:
        raise HTTPException(429, "Rate limit exceeded; try again in a minute.")
    bucket.append(now)


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    if settings.api_key and x_api_key != settings.api_key:
        raise HTTPException(401, "Missing or invalid X-API-Key header.")


def _validate(text: str) -> None:
    if len(text) > settings.max_prompt_chars:
        raise HTTPException(413, f"Text exceeds {settings.max_prompt_chars} characters.")


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/api/v1/health")
async def health() -> dict:
    return {"status": "ok", "version": __version__,
            "council_members": [m.name for m in pipeline.council],
            "policy_mode": settings.policy_mode,
            "vault_reversible": bool(settings.vault_key)}


@app.get("/api/v1/models")
async def models() -> dict:
    return {"members": [{"name": m.name, "provider": m.provider} for m in pipeline.council],
            "note": "Demo council is built in and free. Add Ollama or any OpenAI-compatible "
                    "endpoint via environment variables — see README."}


@app.post("/api/v1/analyze", response_model=AnalyzeResponse,
          dependencies=[Depends(rate_limit), Depends(require_api_key)])
async def analyze(req: TextRequest) -> dict:
    _validate(req.text)
    return pipeline.analyze(req.text)


@app.post("/api/v1/council", response_model=CouncilResponse,
          dependencies=[Depends(rate_limit), Depends(require_api_key)])
async def council(req: TextRequest) -> dict:
    _validate(req.text)
    result = await pipeline.council_run(req.text)
    log.info("council decision=%s findings=%d", result["decision"], result["finding_count"])
    return result


@app.get("/api/v1/audit", dependencies=[Depends(require_api_key)])
async def audit(limit: int = 50) -> dict:
    return {"entries": pipeline.audit.list(min(limit, 200))}


@app.get("/api/v1/audit/verify", dependencies=[Depends(require_api_key)])
async def audit_verify() -> dict:
    return pipeline.audit.verify()


@app.get("/api/v1/metrics", dependencies=[Depends(require_api_key)])
async def metrics() -> dict:
    return pipeline.metrics.snapshot()


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception) -> JSONResponse:
    log.exception("unhandled error on %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal error."})


def run() -> None:  # console entry point: aegis
    import uvicorn
    uvicorn.run("aegis.main:app", host=settings.host, port=settings.port)


if __name__ == "__main__":
    run()
