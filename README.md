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

The web UI is a Gemini-inspired "Liquid Glass" chat interface: a deep
obsidian base (`#0B0D12`) with diffused indigo/sapphire/violet ambient
glows, and translucent glass surfaces throughout — sidebar rail, floating
pill composer, user bubble, council reading canvas — using
`backdrop-filter: blur(24px) saturate(160%)`, 1px gradient specular edges
and an inner top highlight. Accents are electric blue (`#60A5FA`), iris
violet (`#A78BFA`) and champagne gold (`#FBBF24`), used selectively for
primary actions and active states. Dark is the flagship default; a frosted
light variant of the same glass system is available in Settings (dark /
light / system). Motion is 200ms `cubic-bezier(0.2, 0.8, 0.2, 1)` with an
aurora shimmer while the council deliberates, all disabled under
`prefers-reduced-motion`.

Paste a prompt and choose **Convene the council** (full run) or **Scan &
redact only**. Your message is never rendered raw — a neutral "Scanning…"
placeholder is replaced by the redacted text returned by the API, with each
redacted token shown as a severity-tinted frosted pill (lock icon; hover or
focus names what kind of value was hidden, never the value). The reply
shows the governance verdict, findings with severity chips, and collapsible
glass accordions for the redacted text, council answers (with member
avatars) and consensus/disputed claims, plus the final answer on a spacious
reading canvas.

There is deliberately **no account or login**: the demo is free for everyone,
and not storing credentials is the safest option for a security tool. A guest
session with an optional local display name covers personalisation;
self-hosting operators can protect the API with `AEGIS_API_KEY`.

Settings include a consent choice (the site sets no tracking cookies and
writes nothing to local storage until you choose; "Essential only" stores
just that choice), theme and display-name preferences, and an off-by-default
"Remember conversation on this device" toggle that, when enabled, saves only
the *redacted* transcript in your browser — raw prompts are never stored.
Terms & Conditions and a Privacy notice are linked from the sidebar and
consent banner. The UI names Inter/JetBrains Mono first (used if installed
locally) with humanist/mono system stacks behind them — no webfont
downloads, Devanagari fallback included. Contrast is computed on composited
glass-over-glow colours and meets WCAG AA on every text pair in both
themes; the page is served under a strict same-origin
Content-Security-Policy with no inline script or style.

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
