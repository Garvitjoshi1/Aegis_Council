# Changelog

## 0.10.0 — 2026-12-21

Logo + intro animation (detector/API logic unchanged).

- **Logo:** minimal shield outline holding three vertical bars — the
  three council members, middle bar taller. Single-colour, no
  gradients; SVG tile + transparent `currentColor` mark in `assets/`
  and `static/`, PNG favicon (32px) and apple-touch icon (180px).
  Shown in the sidebar brand, topbar, favicon, empty state and README.
- **Intro:** short (~3.2s) self-hosted MP4 on the clean new-page state
  only — shield draws itself, bars settle in, wordmark fades up, then
  rests still. Dark and light variants (~18 KB each, muted, no loop,
  poster fallback). Disappears (fade + collapse, video paused) when
  the user clicks into the composer, starts typing, picks a sample, or
  sends; replays on New chat. `prefers-reduced-motion` gets the static
  final frame with no autoplay. Nothing about it is stored.

## 0.9.0 — 2026-12-21

Direct input → output simplification (detector logic unchanged, API
shapes backward-compatible, calm matte theme kept):

- Your prompt now shows as you entered it, with a **Copy** button on the
  bubble, plus a small "N values hidden from the model" note when
  findings exist. It is rendered with textContent only, sent nowhere
  except the API call, and never persisted — a remembered conversation
  still stores the redacted transcript only, and restored bubbles show
  the redacted version. The safe text keeps its own Copy button.
- No version number next to the Aegis Council name in the UI (the health
  API still reports it).
- Resizable sidebar: drag handle on the edge (200–420px, shown as px and
  % of screen to assistive tech), arrow-key resize, double-click resets
  to 252px; width persists only with consent. Mobile drawer unaffected.
- The deliberation dump is gone: no verdict/agreement line, no agent
  notes, no consensus/disputed claim lists, no repeated redacted text.
  The reply is the answer directly. Only critical/high findings or a
  flag/block decision add one short plain line ("2 critical items
  hidden: split secret fragment, openai api key."), expandable to the
  quiet type + severity list. Clean runs show no review row. Verified
  badge and Copy stay in the footer; Hide-secrets mode returns the safe
  text with the same critical-only line.
- Plain words: "Scan & redact only" → **Hide secrets**, "Convene" →
  **Send** in both modes; placeholder, tooltips and privacy text updated.
  API endpoint names unchanged.
- Tests: 72 passing; UI assertions updated for plain labels, no
  deliberation text, resize handle, and version-free branding.

## 0.8.0 — 2026-12-21

Calm flagship refactor: matte UI and natural chat answers (detector logic
unchanged, API shapes backward-compatible):

- Response output: the built-in council no longer parrots the prompt back
  with "Based on the material provided… cannot and should not be
  reconstructed" boilerplate. Responders are intent-aware and answer the
  request directly using redacted placeholders — drafting emails, giving
  credential-rotation / incident / migration steps, debugging guidance,
  summaries and explanations — deterministically and offline, with at most
  one short security line when something was redacted. Analyst/Skeptic
  return concise review notes sharing the answer's key points verbatim, so
  consensus agreement stays meaningful (0.44–0.62 across the 17 samples).
  The final answer is the Synthesizer's direct answer, not stitched
  consensus claims.
- Chat UI: council deliberation collapses into one quiet disclosure row
  ("Reviewed by Council (3 agents · N items redacted)", aria-expanded)
  holding verdict, findings, agent notes, consensus/disputed claims and
  redacted text; scan-only gets a matching "Scan complete" row. Raw audit
  hashes are gone from the message — a small Verified badge copies and
  reveals the entry hash + verdict signature on click.
- Visual design: Liquid Glass removed. Uniform matte dark canvas
  (`#131314`), flat sidebar (`#0E0E0F`, 252px), hairline
  `rgba(255,255,255,0.06)` borders, solid surfaces; blur only on floating
  elements (sticky header, menu, dialogs, consent). Unified composer card
  (`#1E1F20`, 24px radius) with an in-box toolbar — Scan & redact only
  mode pill on the left, character count and a single white Convene/Send
  pill on the right; one short placeholder, no duplicated helper text.
  Empty state is just the headline and four sample chips. Sidebar keeps
  New chat, single-line samples, and a minimal user row ("Hello · No
  account needed") with a gear menu for Settings/Terms/Privacy/GitHub;
  the status card and disclaimer box are gone. Sentence case everywhere;
  severity is a quiet dot plus muted word. Matte light theme preserved.
- Accessibility: WCAG contrast computed for every text pair — dark body
  15.15:1, muted 8.86:1, faint 6.60:1 (worst pair 5.04:1 on the user
  bubble), send button 15.15:1, token pill 7.29:1; light body 17.04:1,
  muted 8.45:1, faint 6.39:1 (worst pair 5.60:1), pill 6.83:1. All clear
  the 4.5:1 AA bar. 15–16px body, 1.6 line-height, 720px measure, >=44px
  targets, visible focus, aria-live, single h1, responsive 360–1440px
  with a mobile sidebar drawer.
- Security posture unchanged: strict same-origin CSP, no inline
  script/style, zero innerHTML, security headers on every response,
  consent-gated storage of redacted text only.

## 0.7.0 — 2026-12-21

Web UI redesigned to a Gemini-inspired "Liquid Glass" aesthetic (detector/API
logic and all v0.6.0 functionality/layout preserved: chat, sidebar, composer
with Convene/Scan actions, redacted-only transcript, settings/consent/terms,
guest session):

- Palette & glass system: deep obsidian base (`#0B0D12`) with diffused
  indigo/sapphire/muted-violet radial ambient glows behind the chat; liquid
  glass on sidebar, composer dock, user bubble and council cards —
  rgba(255,255,255,0.03–0.07) fills, `backdrop-filter: blur(24px)
  saturate(160%)` (with `@supports` fallback to opaque frosted fills),
  1px gradient specular borders (135deg, white 0.18 → 0.03) and
  `inset 0 1px 0 rgba(255,255,255,0.12)` top highlights. Accents shifted
  from amber/orange to electric blue `#60A5FA`, iris violet `#A78BFA` and
  champagne gold `#FBBF24` for primary actions/active states. Dark is the
  flagship default; the light theme is the same glass system frosted white
  over a pale aurora (toggle + Settings dark/light/system preserved).
- Typography: Inter / Plus Jakarta Sans named first with a humanist system
  stack behind them (-0.015em heading tracking), JetBrains Mono named first
  for redacted tokens/badges with mono system stack behind — still zero
  webfont downloads, Devanagari fallback kept. All-caps tracked labels
  replaced with sentence-case micro-labels (11px, 500 weight); section
  headers are collapsible glass accordions with chevron transitions instead
  of divider lines.
- Components: floating pill composer (28px radius, elevated soft shadow,
  animated iridescent rim on focus); "Convene the council" is a luminous
  blue→violet gradient button with ink text, "Scan & redact only" a frosted
  glass pill; hints are low-contrast micro-text plus button tooltips.
  Redacted tokens are frosted glass pills with a lock icon and
  severity-tinted fills (rose critical, orange high, amber medium, sky
  low); hover/focus tooltip names the hidden type and severity, never the
  value; pills are keyboard-focusable. Council synthesis/final answer sit
  on a frosted reading canvas (max-width 780px, 28–32px padding, 1.65
  line-height); council answers and consensus are glass accordions with
  member avatar initials (Analyst/Skeptic/Synthesizer). Sidebar is a
  translucent rail with rounded-xl hover pills, a New chat pill, and a
  compact glass status pill with pulsing emerald dot ("Operational ·
  Analyst · Skeptic · Synthesizer"); Settings/Terms/Privacy/GitHub/MIT
  links now appear in the sidebar only (footer duplication removed).
- Motion: 200ms `cubic-bezier(0.2, 0.8, 0.2, 1)` transitions on
  hover/focus/accordions, aurora shimmer sweep while the council
  deliberates; everything disabled under `prefers-reduced-motion`.
- Accessibility: WCAG contrast computed on composited glass-over-glow
  colours (worst-case backdrop) — dark body 11.26:1, muted 6.95:1,
  11px micro-labels 5.88:1 (opacity raised from the spec's 0.5 to pass),
  links 4.79:1, severity chips/pills 5.73–6.85:1, primary button ink on
  gradient stops 7.64/7.14:1; light body 14.49:1, micro-labels 5.62:1,
  chips 5.21–6.20:1. Every text pair clears the 4.5:1 AA bar in both
  themes. 16px minimum body text, >=44px targets, visible focus, skip
  link, aria-live announcements, responsive 360–1440px.
- Security posture unchanged: strict same-origin CSP, no inline
  script/style, zero innerHTML (textContent/createTextNode only), security
  headers on every response, consent-gated storage of redacted text only.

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
