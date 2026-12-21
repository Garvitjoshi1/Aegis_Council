# Changelog

## 0.6.0 — 2026-12-21

Web UI redesigned as a clean GPT-style chat interface (detector/API logic
unchanged):

- Layout: slim sidebar (New chat, sample leaks, live service status, guest
  session, Settings/Terms/Privacy/GitHub) + conversation column with the
  composer pinned at the bottom; sidebar collapses to a hamburger drawer on
  mobile. Empty state with suggestion chips; samples fill the composer and
  never auto-send. Light and dark themes (system/light/dark), one restrained
  amber accent, mono labels and severity chips; no gradients, glass, glow,
  purple or emoji; system font stacks with Devanagari fallback.
- Hidden-prompt flow: on submit the raw prompt is never rendered — a neutral
  "Scanning…" placeholder (with typing indicator) is replaced by the redacted
  text returned by the API. Two explicit actions, "Convene the council" and
  "Scan & redact only"; Enter sends with the last chosen action, Shift+Enter
  for a newline. Replies show verdict chip, risk/findings/agreement, reasons,
  findings, redacted text with copy, and council answers/consensus/final
  answer in collapsible sections. Errors keep the prompt hidden and offer
  retry. Conversation is session-only in memory by default; New chat clears.
- No login, deliberately: a free public demo gains nothing from accounts and
  would take on credential-storage risk. Guest session with an optional
  local display name instead; operators can use `AEGIS_API_KEY`.
- Settings + consent: first-visit banner (Accept preferences / Essential
  only); no tracking cookies, and no local-storage writes at all before a
  consent choice. Essential-only stores just the choice; accepting also
  stores theme/display name. "Remember conversation on this device" is off
  by default and, when on, persists only the redacted transcript — raw
  prompts are never written to storage; turning it off or clearing local
  data deletes the saved copy immediately.
- Terms & Conditions and Privacy notice dialogs, linked from sidebar,
  footer and the consent banner (MIT/no warranty, synthetic examples only,
  audit log holds hashes/redacted text, optional endpoints are the
  operator's responsibility, rate limits, acceptable use).
- Accessibility: WCAG contrast computed for every text/background pair in
  both themes — light worst 5.38:1 (body 17.07:1), dark worst 6.99:1
  (body 14.37:1), all above the 4.5:1 AA bar; 16px minimum body text,
  >=44px targets, visible focus, skip link, aria-live announcements,
  reduced-motion support, responsive 360–1440px.
- Security posture unchanged: strict same-origin CSP, no inline
  script/style, zero innerHTML (textContent/createTextNode only), security
  headers on every response.

## 0.5.0 — 2026-12-21

Web page slimmed down and completely rethemed (detector/API logic unchanged):

- Removed webpage sections 02–05: Audit trail viewer, How it works,
  What it catches, and the API reference. The audit/API endpoints remain
  in the backend; only the page sections and their now-dead JS/CSS went.
  Remaining sections renumbered: 01 Console, 02 Run it yourself.
- New theme, deliberately unlike the previous light audit-report look:
  a dark slate-charcoal "operations console" — near-black blue-grey
  background with a fine blueprint hairline grid, phosphor-amber signal
  accent, off-white text, mono-forward typography (no serif), status-light
  dots and severity chips. No gradients-as-decoration, glass, glow,
  purple or emoji; no webfonts (system stacks with Devanagari fallback).
- Accessibility re-verified after the retheme: WCAG contrast computed for
  every text/background pair, all >= 7.4:1 (body text 14.93:1 on the
  background, 13.83:1 on panels); 16px minimum body text, >=44px tap
  targets, visible focus, skip link, single h1, landmarks, reduced-motion
  support, responsive at 360/768/1024/1440px.
- Security posture unchanged: strict same-origin CSP, no inline
  script/style, zero innerHTML, prompts never stored in the browser,
  security headers on every response.

## 0.4.0 — 2026-12-21

Complete web UI/UX rebuild and security hardening (detector logic unchanged):

- New audit-report theme: bone paper, ink, one deep green, signal colours
  only for findings. No gradients, glassmorphism, glow, emoji or webfonts —
  system font stacks (serif display, grotesque body, mono data) with
  Devanagari fallbacks, so the page renders identically offline with no
  layout shift.
- Complete product page: masthead/nav, hero with live service status,
  console with eight sample leaks, verdict + findings table + highlighted
  redacted text, council answers, consensus/disputed claims, audit viewer
  with chain verification, how-it-works, detector coverage, API reference
  with copyable curl example, self-host instructions, footer.
- Accessibility: WCAG AA contrast verified programmatically for every
  text/background pair (all ≥ 5.86:1, body text 15.44:1), 16px minimum
  body text, ≥44px tap targets, visible focus, skip link, landmarks,
  aria-live status, reduced-motion support, responsive at 360–1440px.
- Security headers on every response: strict same-origin
  Content-Security-Policy (no inline script/style — UI split into
  /static/app.js + /static/app.css), nosniff, frame denial, no-referrer,
  minimal Permissions-Policy, COOP/CORP same-origin, HSTS when behind an
  HTTPS proxy, no-store on API responses. Swagger/ReDoc disabled (CDN
  scripts); no CORS wildcard; 256 KB request-body cap.
- XSS: the frontend uses textContent/createTextNode exclusively (zero
  innerHTML); prompts are never stored in the browser.
- 67 tests passing (8 new security-header tests), ruff clean;
  pip-audit clean for runtime dependencies.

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
