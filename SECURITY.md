# Security Policy

## Reporting a vulnerability

Please report security issues privately via GitHub Security Advisories on this
repository (Security → Report a vulnerability), or by email to the maintainer.
Do not open a public issue for an exploitable flaw. We aim to acknowledge
reports within 7 days.

## Security model (summary)

- Sensitive data is detected and redacted by deterministic rules **before**
  any model provider receives text.
- Raw sensitive values are never written to the audit log; only SHA-256
  hashes, finding types and redacted text are stored.
- Audit entries are hash-chained and HMAC-signed; tampering is detectable
  via `GET /api/v1/audit/verify`.
- Redaction is irreversible unless `AEGIS_VAULT_KEY` is set, in which case
  originals are stored encrypted (HMAC-CTR + encrypt-then-MAC, stdlib only)
  and restorable only with that key.
- Set a strong `AEGIS_SIGNING_SECRET` and `AEGIS_API_KEY` before exposing
  the service beyond localhost.
- Every HTTP response carries a strict same-origin Content-Security-Policy
  (no inline script/style, no framing), `X-Content-Type-Options: nosniff`,
  `Referrer-Policy: no-referrer`, a minimal `Permissions-Policy`, and
  same-origin COOP/CORP. HSTS is sent when the request arrives over HTTPS
  (directly or via a proxy's `X-Forwarded-Proto`). There is no CORS
  allowance by default, request bodies are capped at 256 KB, API responses
  are `Cache-Control: no-store`, and error responses never include stack
  traces or filesystem paths.
- The web UI renders all user/API text via `textContent` (no `innerHTML`)
  and never stores prompts in browser storage.

## Known limitations

Regex/checksum detection cannot catch every form of sensitive data (e.g.
names in free text, obfuscated secrets, or context-dependent identifiers).
Aegis Council reduces leakage risk; it is not a compliance guarantee. See the
README for the full discussion.
