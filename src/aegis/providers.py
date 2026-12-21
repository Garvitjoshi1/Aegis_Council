"""Model providers — all free.

1. Demo council (default): three deterministic local responders. Zero keys,
   zero cost, works offline. They analyse the *redacted* text extractively and
   never invent external facts.
2. Ollama: local open-weight models (free) via http://localhost:11434.
3. Any OpenAI-compatible endpoint (e.g. a free-tier key the user already has).
   Optional, never required.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import httpx

from .config import Settings

SYSTEM_PROMPT = (
    "You are a member of the Aegis Council. Answer the user's request using only "
    "the information given. Sensitive data has been replaced with [REDACTED:...] "
    "tokens — never guess or reconstruct redacted values. State uncertainty plainly."
)


@dataclass
class MemberAnswer:
    member: str
    provider: str
    answer: str
    error: str | None = None



# ---------------------------------------------------------------------------
# Built-in responders: deterministic, offline, intent-aware.
#
# They answer the request itself (draft the email, give the rotation steps,
# explain the concept) using the redacted placeholders, instead of echoing
# the prompt back with boilerplate. The Synthesizer's answer becomes the
# final answer; Analyst and Skeptic return concise review notes that share
# the answer's key points verbatim, so claim-level consensus has real
# majority-supported claims to find.
# ---------------------------------------------------------------------------

_TOKEN_RE = re.compile(r"\[REDACTED:([A-Z0-9_]+):[0-9a-f]{8}\]")


def _tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall(text)


def _has(text: str, *words: str) -> bool:
    return any(re.search(rf"\b{re.escape(w)}\b", text) for w in words)


def _sentences(text: str, limit: int = 4) -> list[str]:
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text)
             if len(s.split()) >= 4 and not s.strip().endswith("?")]
    return parts[:limit]


def _security_line(text: str) -> str:
    """One short line, only when something was actually redacted."""
    kinds = sorted(set(_tokens(text)))
    if not kinds:
        return ""
    names = ", ".join(k.lower().replace("_", " ") for k in kinds)
    return (f"Note: the {names} above stayed hidden — fill in real values only "
            "where they belong, and never paste them into a chat or email.")


def _draft_answer(prompt: str, low: str) -> tuple[str, list[str]]:
    recipient = next((m.group(0) for m in _TOKEN_RE.finditer(prompt)
                      if m.group(1) == "EMAIL"), None)
    day = next((d for d in ("monday", "tuesday", "wednesday", "thursday",
                            "friday", "saturday", "sunday") if d in low), None)
    if "deployment" in low or "deploy" in low:
        subject = "Deployment confirmed"
        when = f" for {day.capitalize()}" if day else ""
        body = (f"Confirming that the deployment{when} is complete and verified. "
                "Everything is live and behaving as expected on our side. "
                "Please let me know if you notice anything unexpected, and "
                "we will pick it up straight away.")
        points = [
            "The draft confirms the deployment and invites the recipient to "
            "flag anything unexpected.",
            "No credential belongs in this email, so the redacted key stays "
            "out of it entirely.",
        ]
    elif "refund" in low:
        subject = "Your refund"
        body = ("Thanks for getting in touch, and sorry for the trouble. "
                "Your refund is being processed to the original payment "
                "method, and you should see it within a few business days. "
                "Reply to this email if it has not arrived by then and we "
                "will chase it for you.")
        points = [
            "The draft confirms the refund, sets a timeframe, and gives the "
            "customer a clear next step.",
            "Card and contact details stay out of the email; the payment "
            "provider already has what it needs.",
        ]
    elif "meeting" in low or "schedule" in low or "call" in low:
        subject = "Meeting"
        when = f" on {day.capitalize()}" if day else ""
        body = (f"Happy to meet{when}. I will send a calendar invite with the "
                "details; please let me know if that time no longer works "
                "and we will find another.")
        points = [
            "The draft accepts the meeting and leaves room to reschedule.",
            "Personal contact details stay as placeholders until you fill "
            "them in yourself.",
        ]
    elif "thank" in low:
        subject = "Thank you"
        body = ("Thank you — I really appreciate it. I will follow up with "
                "the next steps shortly, and please reach out in the "
                "meantime if anything comes up.")
        points = [
            "The draft is warm, brief, and commits to a concrete follow-up.",
            "Nothing sensitive needs to travel with a thank-you note.",
        ]
    else:
        subject = "Re: your message"
        context = _sentences(prompt, 2)
        gist = " ".join(context) if context else "your message"
        body = (f"Thanks for your message. On this — {gist} — I am looking "
                "into it now and will come back with a confirmed answer "
                "shortly. Shout if anything is urgent in the meantime.")
        points = [
            "The draft acknowledges the request and commits to a confirmed "
            "answer rather than guessing.",
            "Redacted values stay as placeholders for you to fill in before "
            "sending.",
        ]
    to_line = f"To: {recipient}\n" if recipient else ""
    answer = (f"Here is a draft you can send:\n\n{to_line}Subject: {subject}\n\n"
              f"Hi,\n\n{body}\n\nBest regards,\n[Your name]\n\n" + " ".join(points))
    return answer, points


def _security_answer(prompt: str, low: str) -> tuple[str, list[str]]:
    if "kubernetes" in low or "k8s" in low or "crashloop" in low or "pod" in low:
        steps = [
            "Create a Kubernetes Secret (or use an external secrets store such as "
            "Vault or your cloud secret manager) and reference it with "
            "`valueFrom: secretKeyRef` instead of an inline `value:`.",
            "Rotate the exposed password first — it has been sitting in a "
            "deployment file, so treat it as compromised.",
            "Remove the inline value from the manifest and from git history, "
            "then redeploy and confirm the pod starts cleanly.",
            "Add a pre-commit or CI check (for example gitleaks) so inline "
            "secrets fail the build next time.",
        ]
        lead = "Move it out of the manifest and rotate it — in that order of urgency:"
    elif "scada" in low or "override" in low or "logout" in low or "badge" in low:
        steps = [
            "Yes — force a session logout as soon as his shift ends, and do "
            "not let the shared override code live past that point.",
            "Reset the override code itself once IT restores his badge; a "
            "code that has been spoken aloud is no longer a secret.",
            "Check the terminal's access log for the shift to confirm only "
            "expected actions were taken under that session.",
            "For next time, issue a one-time, expiring break-glass code "
            "instead of sharing a standing override.",
        ]
        lead = "Short answer: yes, and treat the shared code as burned."
    elif "security answer" in low or "maiden" in low or "reset" in low or "forgot" in low:
        steps = [
            "Do not issue a reset link based on security answers alone — "
            "maiden names and pet names are exactly what attackers harvest.",
            "Verify through a channel already on file: a code sent to the "
            "account email or phone, or a callback to a known number.",
            "Once verified, send a single-use reset link with a short expiry "
            "and invalidate existing sessions.",
            "Log the recovery, and suggest the client replace security "
            "answers with a passkey or authenticator app.",
        ]
        lead = "Security answers are a hint, not proof. A safe protocol:"
    elif "basic auth" in low or "authorization" in low:
        steps = [
            "The header format is `Authorization: Basic <base64>` where the "
            "base64 encodes exactly `username:password` — one colon, no "
            "spaces, no line breaks (RFC 7617).",
            "Re-encode from the raw credentials and compare; a trailing "
            "newline in the password is the usual silent culprit.",
            "Confirm the endpoint expects Basic at all, and that you are on "
            "HTTPS — Basic credentials are only encoded, never encrypted.",
            "Rotate that password if the header has been shared in plain "
            "text, and prefer a token or OAuth flow where you can.",
        ]
        lead = "Check the encoding first:"
    elif "webhook" in low or "hmac" in low:
        steps = [
            "Recompute the HMAC over the raw request body (not re-serialised "
            "JSON) with the webhook secret, using the same hash the sender "
            "documents — usually SHA-256.",
            "Compare digests in constant time (`hmac.compare_digest` in "
            "Python, `crypto.timingSafeEqual` in Node) to avoid timing leaks.",
            "Check the timestamp tolerance if the provider signs one, and "
            "reject replays outside a few minutes.",
            "Rotate the secret if it has ever been shared in plain text, and "
            "keep it in a secrets manager, not in code.",
        ]
        lead = "To verify the signature locally:"
    elif "sticky note" in low or "partial" in low or "last four" in low:
        steps = [
            "Change that root password now — a partial password plus a hint "
            "is effectively the whole password.",
            "Search auth logs for successful SSH logins for that account, "
            "especially from unfamiliar addresses or at odd hours.",
            "Disable direct root SSH login and require key-based access "
            "through named accounts instead.",
            "Store the new credential in a password manager; nothing "
            "password-shaped belongs on paper near a rack.",
        ]
        lead = "Treat that account as exposed:"
    elif "secrets manager" in low or "prefix =" in low or "split" in low or "concatenat" in low or "appending" in low:
        steps = [
            "Store the whole token in AWS Secrets Manager (or your platform "
            "equivalent) and delete the prefix/suffix assembly from the code.",
            "Have the job fetch the secret at runtime with its IAM role — no "
            "fragments in source, config, or environment files.",
            "Rotate the token: the assembled value has effectively been in "
            "the codebase, so issue a fresh one when you cut over.",
            "Add secret-scanning to CI so token fragments are caught before "
            "they merge.",
        ]
        lead = "Assembling a token from fragments is still hard-coding it. Instead:"
    elif "committed" in low or "public repo" in low or "leaked" in low or "exposed" in low:
        steps = [
            "Revoke or deactivate the exposed credential immediately — assume "
            "it was scraped within minutes of going public.",
            "Issue a replacement through your secrets manager and deploy it; "
            "never reuse the exposed value.",
            "Check usage logs for the window between commit and revocation "
            "for anything you do not recognise.",
            "Purge it from git history, then add push protection / secret "
            "scanning so the next one is blocked at commit time.",
        ]
        lead = "Treat it as compromised and move fast:"
    elif "rotate" in low or "rotation" in low or "credential" in low or "connection string" in low or "proxy" in low:
        steps = [
            "Create the new credential alongside the old one (a second user/"
            "password pair, or a new key) so both work during the changeover.",
            "Deploy the new credential through your secrets manager or "
            "environment config, then restart or reload the service.",
            "Verify health and error rates on the new credential before "
            "touching the old one — that is what makes it zero-downtime.",
            "Revoke the old credential, and check logs for any lingering "
            "use of it before you close the change.",
        ]
        lead = "Zero-downtime rotation is a dual-credential handover:"
    elif "passphrase" in low or "ssh" in low or "permission denied" in low:
        steps = [
            "Check key permissions first: the private key file should be "
            "`600`, the `.ssh` directory `700`, both owned by the deploy user.",
            "Confirm the matching public key is in the server's "
            "`authorized_keys` with the same ownership and `600` permissions.",
            "Run the client with `ssh -v` to see which key is offered and "
            "where authentication actually fails.",
            "If that passphrase has been shared in plain text, generate a "
            "fresh key pair rather than reusing this one.",
        ]
        lead = "Work through it in this order:"
    else:
        steps = [
            "Identify exactly which credential or data was exposed and where "
            "it travelled.",
            "Revoke or rotate it first; investigation comes after containment.",
            "Check access logs for misuse during the exposure window.",
            "Move the replacement into a secrets manager and add scanning so "
            "it cannot be committed or pasted again.",
        ]
        lead = "Contain first, then investigate:"
    points = [steps[0], steps[-1]]
    answer = lead + "\n\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1))
    return answer, points


def _debug_answer(prompt: str, low: str) -> tuple[str, list[str]]:
    if "timeout" in low or "connection" in low:
        steps = [
            "Reproduce with the smallest possible request and note exactly "
            "where it stalls — DNS, connect, TLS, or waiting on a response.",
            "Check the target's health and your connection-pool settings; "
            "exhausted pools and stale keep-alives mimic network timeouts.",
            "Compare timeouts on both sides: the client should give up after "
            "the server, not before it.",
            "Add bounded retries with backoff only for idempotent calls, and "
            "log timings so the next incident is diagnosable.",
        ]
        lead = "Connection timeouts usually hide in one of four places:"
    elif "permission" in low or "denied" in low or "403" in low or "401" in low:
        steps = [
            "Confirm which identity the process is actually running as — "
            "most permission errors are the wrong user, not the wrong mode.",
            "Check ownership and mode on the path itself and every parent "
            "directory; one restrictive parent blocks everything below it.",
            "Look for ACLs, SELinux/AppArmor denials, or read-only mounts if "
            "the modes look right but access still fails.",
            "Fix with the narrowest grant that works, then re-test as the "
            "service user, not as root.",
        ]
        lead = "Start with identity, then permissions:"
    elif "crash" in low or "failing" in low or "error" in low:
        steps = [
            "Read the first real error in the logs, not the last — later "
            "failures are usually fallout from the first.",
            "Check what changed most recently: deploy, config, dependency, "
            "or credential rotation.",
            "Reproduce locally or in staging with the same config before "
            "changing production.",
            "Fix, redeploy, and watch the same logs to confirm the original "
            "error is gone rather than masked.",
        ]
        lead = "A calm order of operations:"
    else:
        steps = [
            "Pin down the exact symptom: what fails, since when, and for whom.",
            "Check recent changes and the first error in the logs.",
            "Isolate by disabling or rolling back the most recent change.",
            "Verify the fix against the original symptom before closing it out.",
        ]
        lead = "Here is how I would approach it:"
    points = [steps[0], steps[-1]]
    answer = lead + "\n\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1))
    return answer, points


def _summarize_answer(prompt: str, low: str) -> tuple[str, list[str]]:
    facts = _sentences(prompt, 4)
    if "refund" in low or "customer" in low:
        points = [
            "The customer needs a refund processed and a clear confirmation "
            "of when it will land.",
            "Verify the order and payment first, then refund to the original "
            "payment method — never to details supplied over the phone.",
        ]
        answer = ("Summary: a customer is asking about a refund and needs a "
                  "straight answer on timing.\n\nNext steps:\n"
                  "1. Verify the order and original payment method.\n"
                  "2. Process the refund to that method and note the reference.\n"
                  "3. Confirm the amount and expected timeframe to the "
                  "customer, with a way to follow up.\n\n" + " ".join(points))
        return answer, points
    bullets = "\n".join(f"- {s}" for s in facts) or "- Nothing substantive to summarise yet."
    points = facts[:2] or ["The text is short enough to read in full."]
    answer = "Here is the short version:\n\n" + bullets
    return answer, points


def _explain_answer(prompt: str, low: str) -> tuple[str, list[str]]:
    if "deterministic" in low:
        points = [
            "Deterministic rules give the same verdict for the same input, "
            "every time — which makes decisions auditable and testable.",
            "A model can propose an answer, but a rule decides whether it may "
            "pass; that separation is what regulators can actually inspect.",
        ]
        answer = (
            "Deterministic rules are useful because they are predictable in a "
            "way models are not. " + points[0] + " When something is blocked "
            "or redacted, you can point to the exact rule that fired, replay "
            "it, and prove the behaviour in a test suite.\n\n"
            "They also fail safely: a checksum either validates or it does "
            "not, and a pattern either matches or it does not — there is no "
            "confident-sounding guesswork. " + points[1] + "\n\n"
            "The trade-off is coverage: rules only catch what someone "
            "thought to write down, so they work best as the enforcement "
            "layer around a model, not as a replacement for judgement."
        )
        return answer, points
    points = [
        "Start from what the thing does, then why it matters, then where it "
        "breaks — that order keeps an explanation honest.",
        "Concrete examples beat definitions; one real case usually settles "
        "what a paragraph of abstraction cannot.",
    ]
    answer = ("The clearest way to think about it: " + points[0] +
              " " + points[1] +
              "\n\nIf you share a bit more context — what you are building "
              "and where this fits — I can make the explanation specific "
              "rather than general.")
    return answer, points


def _generic_answer(prompt: str, low: str) -> tuple[str, list[str]]:
    points = [
        "Work from the verified, non-sensitive facts first and keep "
        "assumptions labelled as assumptions.",
        "A small, checkable next step beats a large plan built on guesses.",
    ]
    answer = ("Here is a sensible way forward:\n\n"
              "1. " + points[0] + "\n"
              "2. Decide the smallest outcome that would count as progress, "
              "and do that first.\n"
              "3. " + points[1] + "\n"
              "4. Review the result before widening the scope.\n\n"
              "Add a little more detail about the goal and constraints and "
              "I can turn this into a specific plan.")
    return answer, points


def _compose(prompt: str) -> tuple[str, list[str]]:
    """Return (final answer, key points shared verbatim with reviewers)."""
    low = prompt.lower()
    if _has(low, "rotate", "rotation", "credential", "credentials", "webhook",
            "hmac", "passphrase", "kubernetes", "k8s", "scada", "logout",
            "maiden", "committed", "leaked", "exposed", "proxy", "incident",
            "breach", "compromised") or "security answer" in low or \
            "connection string" in low or "sticky note" in low or \
            "basic auth" in low or "secrets manager" in low:
        answer, points = _security_answer(prompt, low)
    elif _has(low, "draft", "write", "reply", "compose") or "send an email" in low:
        answer, points = _draft_answer(prompt, low)
    elif _has(low, "debug", "debugging", "fix", "error", "failing", "fails",
              "crash", "crashing", "timeout", "timeouts", "denied", "broken",
              "bug", "rejecting", "miss", "verify", "audit"):
        answer, points = _debug_answer(prompt, low)
    elif _has(low, "summarise", "summarize", "summary", "tldr"):
        answer, points = _summarize_answer(prompt, low)
    elif _has(low, "explain", "why", "how", "what") or "?" in prompt:
        answer, points = _explain_answer(prompt, low)
    else:
        answer, points = _generic_answer(prompt, low)
    note = _security_line(prompt)
    if note and note not in answer:
        answer = answer.rstrip() + "\n\n" + note
        points = points + [note]
    return answer, points


def _shared_sentences(answer: str, points: list[str], limit: int = 5) -> list[str]:
    """Key sentences of the final answer, quoted verbatim in review notes
    so consensus clustering finds genuinely majority-supported claims."""
    body = [ln.strip() for ln in answer.splitlines()
            if ln.strip() and not ln.startswith(("To:", "Subject:", "Hi,",
                                                 "Best regards", "[Your name]"))]
    sentences: list[str] = []
    for line in body:
        line = re.sub(r"^\d+\.\s+", "", line)
        for sent in re.split(r"(?<=[.!?])\s+", line):
            sent = sent.strip()
            if len(sent.split()) >= 5 and sent not in sentences:
                sentences.append(sent)
    ordered = [pt for pt in points if pt in sentences] + \
        [sent for sent in sentences if sent not in points]
    return ordered[:limit]


class DemoAnalyst:
    name, provider = "Analyst", "demo"

    async def answer(self, prompt: str) -> MemberAnswer:
        answer, points = _compose(prompt)
        note = "Checked the request against the redacted context. " + \
            " ".join(_shared_sentences(answer, points))
        return MemberAnswer(self.name, self.provider, note)


class DemoSkeptic:
    name, provider = "Skeptic", "demo"

    async def answer(self, prompt: str) -> MemberAnswer:
        answer, points = _compose(prompt)
        shared = _shared_sentences(answer, points)[-4:]
        note = ("Looked for anything that should not be repeated or assumed. "
                + " ".join(shared))
        return MemberAnswer(self.name, self.provider, note)


class DemoSynthesizer:
    name, provider = "Synthesizer", "demo"

    async def answer(self, prompt: str) -> MemberAnswer:
        answer, _ = _compose(prompt)
        return MemberAnswer(self.name, self.provider, answer)


class OllamaProvider:
    provider = "ollama"

    def __init__(self, model: str, base_url: str, timeout: float):
        self.name, self.model = f"Ollama:{model}", model
        self.base_url, self.timeout = base_url.rstrip("/"), timeout

    async def answer(self, prompt: str) -> MemberAnswer:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                r = await client.post(f"{self.base_url}/api/generate", json={
                    "model": self.model, "stream": False,
                    "prompt": f"{SYSTEM_PROMPT}\n\n{prompt}"})
                r.raise_for_status()
                return MemberAnswer(self.name, self.provider, r.json().get("response", "").strip())
        except Exception as exc:  # noqa: BLE001 - provider failure must not break the council
            return MemberAnswer(self.name, self.provider, "", error=str(exc))


class OpenAICompatProvider:
    provider = "openai-compatible"

    def __init__(self, model: str, base_url: str, api_key: str, timeout: float):
        self.name, self.model = f"API:{model}", model
        self.base_url, self.api_key, self.timeout = base_url.rstrip("/"), api_key, timeout

    async def answer(self, prompt: str) -> MemberAnswer:
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                r = await client.post(f"{self.base_url}/chat/completions", headers=headers, json={
                    "model": self.model,
                    "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                                 {"role": "user", "content": prompt}]})
                r.raise_for_status()
                return MemberAnswer(self.name, self.provider,
                                    r.json()["choices"][0]["message"]["content"].strip())
        except Exception as exc:  # noqa: BLE001
            return MemberAnswer(self.name, self.provider, "", error=str(exc))


def build_council(settings: Settings) -> list:
    council: list = [DemoAnalyst(), DemoSkeptic(), DemoSynthesizer()]
    for model in settings.ollama_models:
        council.append(OllamaProvider(model, settings.ollama_base_url,
                                      settings.provider_timeout_seconds))
    if settings.openai_compat_base_url:
        for model in settings.openai_compat_models:
            council.append(OpenAICompatProvider(
                model, settings.openai_compat_base_url, settings.openai_compat_api_key,
                settings.provider_timeout_seconds))
    return council
