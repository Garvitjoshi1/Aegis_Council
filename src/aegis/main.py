"""Aegis Council API + web UI. Run: uvicorn aegis.main:app --port 8000"""
from __future__ import annotations

import logging
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware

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

# Swagger/ReDoc are disabled: they load scripts from a CDN, which the strict
# same-origin Content-Security-Policy below (correctly) blocks. The API is
# documented on the landing page and in the README instead.
app = FastAPI(
    title="Aegis Council",
    version=__version__,
    docs_url=None,
    redoc_url=None,
    description="Free, open-source LLM sensitive-data leakage prevention: "
                "deterministic redaction, multi-model consensus, rule-based governance, "
                "tamper-evident audit.",
)

# --- Security hardening -------------------------------------------------
# Same-origin only: no CORS middleware is installed, so cross-origin browser
# calls are denied by default. The CSP forbids inline script/style, which is
# why the UI ships as /static/app.js + /static/app.css.
CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; "
    "img-src 'self' data:; media-src 'self'; font-src 'self'; connect-src 'self'; "
    "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; "
    "form-action 'self'"
)
MAX_BODY_BYTES = 256 * 1024  # prompts are capped at 20k chars; JSON overhead is small


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        length = request.headers.get("content-length")
        if length and length.isdigit() and int(length) > MAX_BODY_BYTES:
            response = JSONResponse(
                status_code=413, content={"detail": "Request body too large."})
        else:
            response = await call_next(request)
        h = response.headers
        h["Content-Security-Policy"] = CSP
        h["X-Content-Type-Options"] = "nosniff"
        h["X-Frame-Options"] = "DENY"
        h["Referrer-Policy"] = "no-referrer"
        h["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=(), usb=()")
        h["Cross-Origin-Opener-Policy"] = "same-origin"
        h["Cross-Origin-Resource-Policy"] = "same-origin"
        # HSTS only when the request actually arrived over HTTPS (Render and
        # similar proxies terminate TLS and set X-Forwarded-Proto). Sending it
        # on plain-HTTP localhost would be ignored at best, harmful at worst.
        proto = request.headers.get("x-forwarded-proto", request.url.scheme)
        if proto.split(",")[0].strip().lower() == "https":
            h["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        if request.url.path.startswith("/api/"):
            h["Cache-Control"] = "no-store"
        return response


app.add_middleware(SecurityHeadersMiddleware)
app.mount("/static", StaticFiles(directory=STATIC), name="static")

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


@app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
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
