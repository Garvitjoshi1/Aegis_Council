# Changelog

## 0.3.0 — 2026-12-21

Detection round 2 from live testing (8 new cases, previously 3/8):

- Split/concatenated secrets: quoted provider-prefix fragments
  (`prefix = "ghp_99aB"`) and high-entropy quoted fragments in a
  secret-assembly context (append/concat/token language) are redacted;
  ordinary quoted strings in code are not flagged.
- Contextual passwords with no `=` or `:`: "type BlueCoffee#99 into the
  override box", "enter … in the login prompt", "the PIN is …",
  "access code is …" — while "type your name into the box" and
  "the password is incorrect" stay clean.
- Partial secrets + hints: "root / Hunter2... last four digits are the
  current year" flagged as `partial_credential`; fractions and and/or
  are not.
- YAML/JSON name/value pairs: Kubernetes `env: - name: DB_PASS` /
  `value: !ChangeMe_Prod_991#` (and the JSON form) detected; `valueFrom`
  secret references and plain `changeme` are not. `DB_PASS`-style keys
  and short auth values (`REDIS_AUTH=Velvet!48`) now count.
- UUID trap fixed explicitly: UUIDs, session IDs and cache keys
  (`user_session:8f94b2e1-…`) are never flagged as secrets, while the
  real `REDIS_AUTH=…` beside them is fully redacted.
- Security-question answers (mother's maiden name, first pet, birth
  city, …) flagged as account-recovery PII.
- Proxy URL credentials with IP hosts/ports and symbol passwords
  verified; a bare internal IP remains low severity only.
- 59 tests passing; fresh random synthetic demo 20/20 across all
  categories plus benign traps (UUIDs, git SHAs, order numbers).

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
