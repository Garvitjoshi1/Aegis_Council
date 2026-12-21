<p align="center"><img src="assets/logo.svg" alt="Aegis Council logo" width="96" height="96"></p>

# Aegis Council
``Built for a simple reason: the safest prompt is the one where the secret never reaches the model at all.``
**Free, open-source protection against sensitive-data leakage to LLMs.**

People paste API keys, customer PII, passwords and card numbers into chatbots every
day. Aegis Council sits in front of the model: deterministic rules scan and redact
sensitive data **before any model sees your text**, a council of models answers
independently, their claims are checked for consensus, and a rule-based governance
layer — not another model — decides what may pass. Every decision lands in a
tamper-evident, hash-chained audit log.

## Roadmap

- More detectors (UPI IDs, IFSC, crypto addresses) with validators
- Streaming council responses; per-tenant policies
- Optional AES-GCM vault backend; audit export to append-only storage
- Browser extension / chat-app integrations

## License

MIT © Garvit Joshi. Free to use, self-host and build on — including commercially.
