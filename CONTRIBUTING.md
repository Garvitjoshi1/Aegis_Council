# Contributing to Aegis Council

Thanks for helping keep LLM use safe and free for everyone.

## Setup

```bash
git clone <your-fork>
cd aegis-council
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
uvicorn aegis.main:app --reload --port 8000
```

## Guidelines

- **Free forever:** no paid dependency, no required API key, no telemetry.
- **Deterministic first:** detectors and governance must stay rule-based and
  reproducible. New detectors need checksum/validation guards against false
  positives, plus tests for both detection and non-detection.
- **Never log or store raw sensitive values** — hashes, types and redacted
  text only.
- Keep the dependency list tiny (FastAPI, uvicorn, pydantic, httpx; stdlib
  for crypto and storage).
- Run `ruff check src tests` and `pytest -q` before opening a PR.
- New model providers must be provider-agnostic adapters in
  `src/aegis/providers.py` and must fail soft (a dead provider never breaks
  the council).

## Good first issues

- New detector types (e.g. IFSC, UPI IDs, crypto wallet addresses) with validators.
- Additional free providers (local inference servers with OpenAI-compatible APIs).
- UI accessibility and internationalisation.
