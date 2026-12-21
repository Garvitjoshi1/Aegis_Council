# Changelog

## 0.2.0 — 2026-12-21

Detection hardening from live testing:

- Connection strings: passwords containing `@`, `!` and other special
  characters now parse correctly (greedy match to the last `@` before the
  host) across mongodb/postgres/mysql/redis/amqp/https and other schemes,
  including password-only DSNs (`redis://:pass@host`).
- Credential assignments: segment-based key matching catches
  `AWS_SECRET_ACCESS_KEY=`, `"client_secret": "…"`, `clientSecret = …`,
  `webhook-secret: …`, DSN `Password=…;` and similar, with entropy and
  placeholder guards so `process.env.API_KEY`, `${SECRET}`,
  `your-api-key-here` and `token_count=5000` are not flagged.
- Prose credentials: "using passphrase X", "the password is X",
  "webhook secret set to X" are detected, while ordinary prose
  ("the password is incorrect") is not.
- Prefixed provider secrets: `whsec_`, `sk_live_`/`rk_live_`, `xoxb-` and
  other Slack tokens, `glpat-`, `hf_`, `npm_`, `pypi-`, `dop_v1_`, SendGrid,
  Google API keys, Shopify, Groq, xAI, Replicate and more.
- Also added: HTTP Basic auth, private-key file paths, internal IPs,
  dates of birth. A `$` inside a password is no longer mistaken for an
  environment-variable reference.
- Regression test suite for every reported case plus false-positive guards;
  39 tests passing.

## 0.1.0 — 2026-12-21

Initial release: deterministic scan/redact, multi-model council, claim
consensus, rule-based governance, hash-chained HMAC-signed audit log,
FastAPI API + web UI, Docker/CI, MIT license.
