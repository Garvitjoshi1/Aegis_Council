<p align="center"><img src="assets/logo.svg" alt="Aegis Council logo" width="96" height="96"></p>

# Aegis Council

**Free, open-source protection against sensitive-data leakage to LLMs.**

People paste API keys, customer PII, passwords and card numbers into chatbots every
day. Aegis Council sits in front of the model: deterministic rules scan and redact
sensitive data **before any model sees your text**, a council of models answers
independently, their claims are checked for consensus, and a rule-based governance
layer — not another model — decides what may pass. Every decision lands in a
tamper-evident, hash-chained audit log.

It runs **completely free**: the built-in demo council needs no API keys and no
network. Optionally add free local models via [Ollama](https://ollama.com) or any
OpenAI-compatible endpoint you already have access to. MIT licensed — use it,
self-host it, build on it.

## Web UI

The web UI is a calm, matte chat interface in the restraint of Claude,
Gemini and ChatGPT: a uniform dark canvas (`#131314`), a flat darker
sidebar (`#0E0E0F`, 252px), hairline borders, solid neutral surfaces and
generous empty space. No gradients, glows or heavy blur — backdrop blur is
used only where elements genuinely float over scrolling text (sticky
header, menu, dialogs, consent banner). A matte light theme is available
in Settings (dark / light / system); dark is the default. Motion is a
quiet 180ms ease, disabled under `prefers-reduced-motion`.

The logo is a shield (the aegis) holding three bars — the three council
members, the middle one standing taller as the synthesizer. It is a
single-colour mark: white on dark, dark on light, crisp from a 16px
favicon up. Source files live in `assets/` (`logo.svg` tile,
`logo-mark.svg` transparent `currentColor` mark, PNG sizes, and the
intro videos). On a clean new page a short intro plays once — the
shield draws itself, the bars settle in, the wordmark fades up — and
it disappears as soon as you click into the composer or start typing.
It is a small self-hosted MP4 (dark and light variants, ~18 KB each),
muted, no loop; reduced-motion visitors see the static final frame.

Type or paste a prompt and press **Send** — or toggle **Hide secrets**
first to get just the safe text back, with no answer. Your prompt is
shown as you entered it, with a **Copy** button so you can take it back;
it goes nowhere except the API call and is never saved. A small note
under it says how many values were hidden from the model. The safe
(redacted) text has its own Copy button, with each redacted token shown
as a calm inline pill (lock icon; hover or focus names what kind of
value was hidden, never the value).

Input in, answer out: the reply is just the answer — the built-in
council answers the request itself (drafting the email, giving the
rotation steps, explaining the concept) using the redacted placeholders,
deterministically and offline. The only extra line ever shown is a short
plain warning when something critical was hidden ("2 critical items
hidden: split secret fragment, openai api key.") or the run was
flagged/blocked, expandable to the list of what was hidden. Clean runs
show no review row at all. Audit hashes hide behind a small **Verified**
badge in the message footer; clicking it copies and reveals the entry
hash and verdict signature. The sidebar drags wider or narrower
(200–420px, arrow keys on the handle, double-click resets), and its
width is remembered only with your consent, like the other preferences.

There is deliberately **no account or login**: the demo is free for everyone,
and not storing credentials is the safest option for a security tool. A guest
session with an optional local display name covers personalisation;
self-hosting operators can protect the API with `AEGIS_API_KEY`.

Settings include a consent choice (the site sets no tracking cookies and
writes nothing to local storage until you choose; "Essential only" stores
just that choice), theme, display-name and sidebar-width preferences, and an off-by-default
"Remember conversation on this device" toggle that, when enabled, saves only
the *redacted* transcript in your browser — raw prompts are never stored.
Terms & Conditions and a Privacy notice live in the sidebar gear menu and
the consent banner. Typography is system/humanist sans (15–16px, 1.6
line-height, 720px content width) with mono reserved for redacted tokens
and hashes — no webfont downloads, Devanagari fallback included. Contrast
is computed for every text pair and meets WCAG AA in both themes (worst
pair 5.04:1 dark, 5.60:1 light); the page is served under a strict
same-origin Content-Security-Policy with no inline script or style.

## How it works

```mermaid
flowchart LR
    U[User prompt / document] --> S[1. Deterministic scan<br/>PII · secrets · cards · IDs]
    S --> R[2. Redact<br/>tokens replace values]
    R --> C[3. Council<br/>models answer independently]
    C --> K[4. Claim consensus<br/>majority-supported claims]
    K --> G[5. Governance rules<br/>pass / redact / flag / block]
    G --> A[6. Hash-chained audit log<br/>HMAC-signed verdicts]
    G --> O[Final answer]
```

1. **Scan** — regex + checksum-validated detectors (Luhn for cards, Verhoeff for
   Aadhaar, mod-97 for IBAN, entropy checks for secret assignments). Detects emails,
   phones, credit cards, Aadhaar/PAN/SSN/IBAN, dates of birth, API keys
   (OpenAI/AWS/GitHub), prefixed provider secrets (`whsec_`, `sk_live_`, `xoxb-`,
   `glpat-`, `hf_`, `npm_`, …), JWTs, bearer/basic auth, private keys and key
   paths, internal IPs, and credentials in every common shape: connection
   strings with special characters in the password
   (`mongodb+srv://user:P@ss!@host`), `.env`/JSON/code assignments
   (`AWS_SECRET_ACCESS_KEY=…`, `"client_secret": "…"`, `clientSecret = …`),
   and passwords stated in prose ("using passphrase …"). Also covered:
   split/concatenated secret fragments (`prefix = "ghp_99aB"` plus an appended
   high-entropy fragment), contextual passwords with no `=`/`:` ("type
   BlueCoffee#99 into the override box", "the PIN is …"), partial secrets with
   hints ("root / Hunter2... last four digits are the year"), YAML/JSON
   name/value pairs (Kubernetes `env: - name: DB_PASS / value: …`), proxy
   URL credentials with IP hosts, and security-question answers (mother's
   maiden name, first pet) as account-recovery PII. Placeholder and
   environment-variable references (`your-api-key-here`, `process.env.API_KEY`,
   `${SECRET}`), UUIDs/session IDs/cache keys, git SHAs and order numbers are
   deliberately not flagged.
2. **Redact** — values become stable tokens like `[REDACTED:EMAIL:1a2b3c4d]`.
   Originals are stored only as hashes, or encrypted if you set a vault key.
3. **Council** — three built-in deterministic responders (Analyst, Skeptic,
   Synthesizer) plus any Ollama / OpenAI-compatible models you configure. Members
   only ever see redacted text.
4. **Consensus** — answers are split into claims; claims supported by a majority
   of members (token-overlap clustering) form the consensus. Low agreement flags
   the answer for human review.
5. **Governance** — deterministic rules decide **pass / redact / flag / block**.
   If a model answer itself contains critical sensitive data, it is withheld.
6. **Audit** — each run appends a hash-chained, HMAC-signed entry to SQLite.
   Raw sensitive values are never stored. `GET /api/v1/audit/verify` detects
   any tampering with history.

## Quickstart (free, one command)

```bash
pip install -e . && aegis          # or: uvicorn aegis.main:app --port 8000
# open http://localhost:8000
```

Or with Docker:

```bash
docker compose up --build          # http://localhost:8000
```

Try the demo prompts (fake secrets included) without a server:

```bash
make demo
```

## Free deployment options

| Option | Cost | Steps |
|---|---|---|
| **Local** | Free | `pip install -e . && aegis` |
| **Hugging Face Spaces** | Free tier | Create a Docker Space, push this repo, set `AEGIS_PORT=7860` and expose port 7860 in the Space settings. |
| **Render** | Free tier | New Web Service → Docker → this repo. Set `AEGIS_SIGNING_SECRET`; free instances sleep when idle. |
| **Fly.io** | Free allowance | `fly launch` (detects the Dockerfile), `fly deploy`, `fly secrets set AEGIS_SIGNING_SECRET=...` |
| **Any VPS / home server** | Your hardware | `docker compose up -d` behind your reverse proxy. |

Before exposing any deployment publicly, set `AEGIS_SIGNING_SECRET` (long random
string) and `AEGIS_API_KEY` (clients send it as `X-API-Key`).

## Add free real models (optional)

Local models with Ollama — free, private, offline:

```bash
ollama pull llama3.1 && ollama pull mistral
OLLAMA_MODELS=llama3.1,mistral aegis
```

Any OpenAI-compatible endpoint (e.g. a free-tier key you already hold):

```bash
OPENAI_COMPAT_BASE_URL=https://api.groq.com/openai/v1 \
OPENAI_COMPAT_API_KEY=your-key \
OPENAI_COMPAT_MODELS=llama-3.1-8b-instant aegis
```

Configured models join the demo council; a provider that is down fails soft and
never breaks a run.

## API

```bash
# Scan + redact only
curl -s localhost:8000/api/v1/analyze -H 'Content-Type: application/json' \
  -d '{"text":"mail priya@example.com, card 4242 4242 4242 4242"}'

# Full pipeline: redact → council → consensus → governance → audit
curl -s localhost:8000/api/v1/council -H 'Content-Type: application/json' \
  -d '{"text":"Reply to priya@example.com. Key sk-proj-FAKE1234567890abcdefghijklmnopqrstuv must stay secret."}'

curl -s localhost:8000/api/v1/health
curl -s localhost:8000/api/v1/models
curl -s localhost:8000/api/v1/audit
curl -s localhost:8000/api/v1/audit/verify
curl -s localhost:8000/api/v1/metrics
```

Interactive docs at `http://localhost:8000/docs`.

## Configuration

All settings are environment variables; zero config works. See
[`.env.example`](.env.example).

| Variable | Default | Meaning |
|---|---|---|
| `AEGIS_POLICY_MODE` | `redact` | `redact` / `block` / `flag` when critical secrets appear in input |
| `AEGIS_API_KEY` | *(empty)* | If set, API calls require `X-API-Key` |
| `AEGIS_VAULT_KEY` | *(empty)* | Enables reversible redaction (originals encrypted at rest) |
| `AEGIS_SIGNING_SECRET` | dev value | Signs audit entries and verdicts — change in production |
| `AEGIS_AUDIT_DB` | `aegis_audit.db` | SQLite audit database path |
| `AEGIS_RATE_LIMIT_PER_MINUTE` | `60` | Per-IP rate limit |
| `AEGIS_CONSENSUS_THRESHOLD` | `0.34` | Below this agreement, answers are flagged |
| `OLLAMA_MODELS` | *(empty)* | Comma-separated local Ollama models to add to the council |
| `OPENAI_COMPAT_*` | *(empty)* | Base URL / key / models for an OpenAI-compatible endpoint |

## Security model & honest limitations

- **Deterministic first.** Detection and governance are rules, not models, so
  behaviour is reproducible and auditable. Models only propose; rules dispose.
- **Crypto with stdlib only.** Audit chain: SHA-256 hash linking + HMAC-SHA256
  signatures. Vault: HMAC-CTR keystream with encrypt-then-MAC, keys derived per
  purpose. This avoids heavy dependencies and keeps the project free and
  auditable; if you need FIPS-validated primitives, swap `vault.py` for AES-GCM
  from `cryptography` behind the same interface.
- **No raw secrets at rest.** Audit stores hashes and redacted text only.
  Without `AEGIS_VAULT_KEY`, redaction is irreversible by design.
- **Detection is not perfect.** Regex/checksum detectors miss free-text names,
  obfuscated or split secrets, and context-dependent identifiers, and can
  occasionally false-positive. Treat Aegis as a strong safety layer, not a
  compliance guarantee. Defence in depth still applies: least-privilege keys,
  secret rotation, and user education.
- The demo council is extractive and deterministic — it demonstrates the full
  pipeline offline but is not a substitute for real models. Add Ollama or an
  API provider for generative answers; governance applies identically.

## Development

```bash
pip install -e ".[dev]"
make test    # pytest
make lint    # ruff
make run     # dev server with reload
```

CI (GitHub Actions) runs lint + tests on Python 3.11 and 3.12.

## Roadmap

- More detectors (UPI IDs, IFSC, crypto addresses) with validators
- Streaming council responses; per-tenant policies
- Optional AES-GCM vault backend; audit export to append-only storage
- Browser extension / chat-app integrations

## License

MIT © Garvit Joshi. Free to use, self-host and build on — including commercially.
