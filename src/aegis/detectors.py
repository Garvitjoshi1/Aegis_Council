"""Deterministic sensitive-data detectors.

Pure stdlib regex + checksum validation (Luhn, Verhoeff, IBAN mod-97).
No ML model, no network, no cost — the same input always yields the same findings,
which is what makes the governance layer auditable.
"""
from __future__ import annotations

import itertools
import math
import re
from collections import Counter
from dataclasses import dataclass

SEVERITY_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}


@dataclass(frozen=True)
class Finding:
    type: str
    start: int
    end: int
    value: str
    severity: str  # low | medium | high | critical
    confidence: float

    @property
    def placeholder(self) -> str:
        return f"[REDACTED:{self.type.upper()}]"


def _luhn_ok(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d
        alt = not alt
    return total % 10 == 0


_VERHOEFF_D = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
    [2, 3, 4, 0, 1, 7, 8, 9, 5, 6], [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
    [4, 0, 1, 2, 3, 9, 5, 6, 7, 8], [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
    [6, 5, 9, 8, 7, 1, 0, 4, 3, 2], [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
    [8, 7, 6, 5, 9, 3, 2, 1, 0, 4], [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
]
_VERHOEFF_P = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
    [5, 8, 0, 3, 7, 9, 6, 1, 4, 2], [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
    [9, 4, 5, 3, 1, 2, 6, 8, 7, 0], [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
    [2, 7, 9, 3, 8, 0, 6, 4, 1, 5], [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
]


def _verhoeff_ok(digits: str) -> bool:
    c = 0
    for i, ch in enumerate(reversed(digits)):
        c = _VERHOEFF_D[c][_VERHOEFF_P[i % 8][int(ch)]]
    return c == 0


def _iban_ok(value: str) -> bool:
    s = re.sub(r"\s", "", value).upper()
    if not (15 <= len(s) <= 34):
        return False
    rearranged = s[4:] + s[:4]
    numeric = "".join(str(int(c, 36)) for c in rearranged)
    return int(numeric) % 97 == 1


def _entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = Counter(s)
    return -sum((n / len(s)) * math.log2(n / len(s)) for n in counts.values())


# ---------------------------------------------------------------------------
# Placeholder / false-positive guards
# ---------------------------------------------------------------------------

_PLACEHOLDER_RE = re.compile(
    r"(?i)^(?:your[-_ ]|my[-_ ]|the[-_ ]|a[-_ ]|an[-_ ]|x{3,}|changeme|change[-_ ]me|"
    r"placeholder|example|sample|dummy|redacted|insert|enter|replace|todo|none|null|"
    r"undefined|true|false|password123|letmein|admin123|secret123|test1234|"
    r"process\.env|os\.environ|os\.getenv|getenv|env\.|config\.|settings\.|"
    r"\$\{|\{\{|<[^>]*>|\$[A-Z_]+%|%[A-Z_]+%)"
)
# Anchored at the start of the value: a "$" in the middle of a password is
# part of the password, not an environment-variable reference.
_ENV_REF_RE = re.compile(
    r"^(?i:process\.env\.|os\.environ|os\.getenv|getenv\()"
    r"|^\$\{[^}]+\}|^\{\{[^}]+\}\}"
    r"|^\$[A-Z][A-Z0-9_]{2,}\b|^%[A-Z][A-Z0-9_]+%"
)
# Words that follow "password is ..." in ordinary prose, not actual secrets.
_PROSE_STOPWORDS = {
    "required", "incorrect", "invalid", "expired", "reset", "changed", "missing",
    "empty", "wrong", "correct", "accepted", "rejected", "stored", "hashed",
    "encrypted", "protected", "strong", "weak", "long", "short", "the", "a", "an",
    "not", "no", "never", "always", "set", "unset", "configured", "managed",
    "rotated", "rotation", "policy", "manager", "field", "prompt", "authentication",
    "recovery", "based", "protected.", "visible", "hidden", "masked", "shared",
    "known", "unknown", "different", "same", "new", "old", "current", "temporary",
}


def _is_placeholder(value: str) -> bool:
    v = value.strip().strip("\"'`")
    if len(v) < 4:
        return True
    if _ENV_REF_RE.search(v):
        return True
    if _PLACEHOLDER_RE.match(v):
        # Long high-entropy values that merely *contain* a marker word (e.g. the
        # canonical AWS example secret ending in EXAMPLEKEY) are still secrets.
        long_secret = len(v) >= 20 and _entropy(v) > 3.2 and not v.lower().startswith(
            ("your", "process", "os.", "getenv", "${", "{{", "<", "$"))
        return not long_secret
    return set(v.lower()) <= set("x*.-_")


def _char_classes(v: str) -> int:
    return sum(bool(re.search(p, v)) for p in (r"[a-z]", r"[A-Z]", r"\d", r"[^A-Za-z0-9]"))


def _looks_like_secret(value: str, min_len: int = 12) -> bool:
    """High-entropy / mixed-class check for generic credential values."""
    v = value.strip().strip("\"'`")
    if len(v) < min_len or _is_placeholder(v):
        return False
    if _entropy(v) > 3.0:
        return True
    return _char_classes(v) >= 3 and len(v) >= 16


def _looks_like_password(value: str) -> bool:
    """Prose-stated passwords: mixed classes, not an ordinary English word."""
    v = value.strip().strip("\"'`").rstrip(".,;")
    if len(v) < 6 or _is_placeholder(v):
        return False
    if v.lower() in _PROSE_STOPWORDS:
        return False
    if v.isalpha() and v.islower() and len(v) < 14:
        return False  # a plain word after "password is ..." is prose, not a secret
    return _char_classes(v) >= 2


# Key-name analysis for credential assignments: segment based, so that
# AWS_SECRET_ACCESS_KEY, clientSecret, webhook-secret and apiKey all match,
# while AUTHOR, token_count and password_policy do not.
_KEY_KEYWORDS = {"password", "passwd", "passphrase", "secret", "token",
                 "credential", "credentials", "auth", "apikey", "pwd"}
_KEY_PAIRS = {("api", "key"), ("access", "key"), ("private", "key"),
              ("secret", "key"), ("signing", "key"), ("encryption", "key"),
              ("client", "secret"), ("webhook", "secret"), ("shared", "secret"),
              ("session", "key"), ("master", "key")}
_KEY_EXCLUSIONS = {"count", "limit", "budget", "expiry", "ttl", "type", "name",
                   "url", "endpoint", "header", "prefix", "length", "size",
                   "version", "algorithm", "policy", "rotation", "manager",
                   "field", "prompt", "hash", "digest", "format", "scope"}


def _key_segments(key: str) -> list[str]:
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", key)
    return [s.lower() for s in re.split(r"[_\-.\s]+", spaced) if s]


def _is_credential_key(key: str) -> bool:
    segments = _key_segments(key)
    if not segments:
        return False
    pairs = set(itertools.pairwise(segments))
    strong = bool(set(segments) & {"password", "passwd", "passphrase", "secret"})
    if set(segments) & _KEY_EXCLUSIONS and not strong:
        return False
    if set(segments) & _KEY_KEYWORDS:
        return True
    return bool(pairs & _KEY_PAIRS)


def _assignment_ok(value: str, match: re.Match) -> bool:
    key = match.group(1)
    if not _is_credential_key(key):
        return False
    segments = set(_key_segments(key))
    if segments & {"password", "passwd", "passphrase", "pwd"}:
        return _looks_like_password(value) or _looks_like_secret(value, min_len=8)
    return _looks_like_secret(value, min_len=10)


def _basic_auth_ok(value: str, match: re.Match) -> bool:
    import base64

    try:
        decoded = base64.b64decode(value + "=" * (-len(value) % 4), validate=False)
        return b":" in decoded and len(decoded) >= 5
    except (ValueError, TypeError):
        return False


# ---------------------------------------------------------------------------
# Rules: (type, pattern, severity, confidence, validator(value, match)|None, group)
# ---------------------------------------------------------------------------

# Value token for assignments/prose: no whitespace or quotes; trailing sentence
# punctuation is trimmed in scan().
_VALUE = r"([^\s\"'`,;<>]{6,})"
_KEY = r"([A-Za-z][A-Za-z0-9_.\-]{1,60})"

_RULES: list[tuple[str, re.Pattern, str, float, object, int]] = [
    ("private_key", re.compile(
        r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----.*?-----END (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----",
        re.DOTALL), "critical", 0.99, None, 0),
    ("aws_access_key", re.compile(r"\b(?:AKIA|ASIA|ABIA|ACCA)[0-9A-Z]{16}\b"),
     "critical", 0.97, None, 0),
    ("github_token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,})\b"),
     "critical", 0.97, None, 0),
    ("openai_api_key", re.compile(
        r"\bsk-(?:proj-|ant-|live-)?[A-Za-z0-9_\-]{20,}\b"), "critical", 0.95, None, 0),
    # Prefixed provider secrets (Stripe webhook/secret, Slack, GitLab, HF, npm,
    # PyPI, DigitalOcean, SendGrid, Google API, Shopify, Groq, xAI, Replicate…).
    ("prefixed_secret", re.compile(
        r"\b(?:whsec_[A-Za-z0-9]{16,}|[sr]k_(?:live|test)_[A-Za-z0-9]{16,}|"
        r"xox[baprs]-[A-Za-z0-9\-]{10,}|glpat-[A-Za-z0-9_\-]{16,}|"
        r"hf_[A-Za-z0-9]{20,}|npm_[A-Za-z0-9]{20,}|pypi-AgEI[A-Za-z0-9_\-]{20,}|"
        r"dop_v1_[a-f0-9]{32,}|SG\.[A-Za-z0-9_\-]{16,}\.[A-Za-z0-9_\-]{16,}|"
        r"AIza[0-9A-Za-z_\-]{35}|shpat_[a-f0-9]{32}|gsk_[A-Za-z0-9]{20,}|"
        r"xai-[A-Za-z0-9]{20,}|r8_[A-Za-z0-9]{20,}|tvly-[A-Za-z0-9]{16,}|"
        r"pplx-[A-Za-z0-9]{20,}|ya29\.[A-Za-z0-9_\-]{20,})\b"),
     "critical", 0.96, lambda v, m: not _is_placeholder(v) and _entropy(v) > 2.4, 0),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\b"),
     "high", 0.96, None, 0),
    ("bearer_token", re.compile(r"(?i)\bBearer\s+([A-Za-z0-9._~+/=\-]{16,})"),
     "high", 0.9, lambda v, m: not _is_placeholder(v), 1),
    ("basic_auth", re.compile(r"(?i)\bBasic\s+([A-Za-z0-9+/=]{8,})"),
     "critical", 0.92, _basic_auth_ok, 1),
    # Connection strings / DSNs: scheme://[user]:password@host — the password
    # group is greedy so passwords containing '@' or '!' still parse: it
    # backtracks to the LAST '@' that is followed by a plausible host.
    ("url_credentials", re.compile(
        r"\b[a-z][a-z0-9+.\-]*://(?:[^/\s:@\"']+)?"
        r":([^\s\"'<>]+)@(?=[A-Za-z0-9.\-]+(?::\d{1,5})?(?:[/?#\s\"'.,;)]|$))"),
     "critical", 0.94, lambda v, m: len(v) >= 3 and not _is_placeholder(v), 1),
    # Credential assignments in code, .env files and JSON:
    #   AWS_SECRET_ACCESS_KEY=..., "client_secret": "...", apiKey = '...'
    ("secret_assignment", re.compile(
        r"[\"'`]?" + _KEY + r"[\"'`]?\s*[:=]\s*[\"'`]?" + _VALUE),
     "critical", 0.92, _assignment_ok, 2),
    # Credentials stated in prose: "using passphrase X", "the password is X",
    # "webhook secret set to X", "password: X".
    ("password_assignment", re.compile(
        r"(?i)\b(?:password|passwd|passphrase|pwd|secret|api[ _\-]?key|"
        r"access[ _\-]?token|auth[ _\-]?token|webhook[ _\-]?secret|client[ _\-]?secret)\b"
        r"\s*(?:is|was|set\s+to|:|=)\s*[\"']?" + _VALUE),
     "critical", 0.9, lambda v, m: _looks_like_password(v) or _looks_like_secret(v, 10), 1),
    ("password_assignment", re.compile(
        r"(?i)\b(?:using|with|via)\s+(?:the\s+)?(?:password|passphrase)\s+"
        r"(?:is\s+)?[\"']?" + _VALUE),
     "critical", 0.9, lambda v, m: _looks_like_password(v), 1),
    ("private_key_path", re.compile(
        r"(?:~|/[\w.\-]+)?/\.ssh/[\w.\-]+|(?<![\w/])(?:id_(?:rsa|ed25519|ecdsa|dsa)|"
        r"[\w.\-]+\.(?:pem|key|p12|pfx))(?![\w])"),
     "medium", 0.8, None, 0),
    ("credit_card", re.compile(r"\b(?:\d[ \-]?){13,19}\b"), "critical", 0.95,
     lambda v, m: 13 <= len(re.sub(r"\D", "", v)) <= 19
     and _luhn_ok(re.sub(r"\D", "", v)), 0),
    ("iban", re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){3,7}(?:[ ]?[A-Z0-9]{1,3})?\b"),
     "high", 0.95, lambda v, m: _iban_ok(v), 0),
    ("aadhaar", re.compile(r"\b[2-9]\d{3}[ \-]?\d{4}[ \-]?\d{4}\b"), "high", 0.9,
     lambda v, m: _verhoeff_ok(re.sub(r"\D", "", v)), 0),
    ("pan", re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"), "high", 0.92,
     lambda v, m: v[3] in "PCHFATBLJG", 0),
    ("ssn", re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b"),
     "high", 0.9, None, 0),
    ("date_of_birth", re.compile(
        r"(?i)\b(?:dob|date\s+of\s+birth|born\s+on)\b\s*[:=]?\s*"
        r"(\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}|\d{4}-\d{2}-\d{2})"),
     "high", 0.88, None, 1),
    ("email", re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"),
     "medium", 0.95, None, 0),
    ("private_ip", re.compile(
        r"\b(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|"
        r"172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})\b"),
     "low", 0.85, None, 0),
    ("phone", re.compile(r"(?<![\d\w])(?:\+91[ \-]?|0)?[6-9]\d{4}[ \-]?\d{5}(?![\d\w])"
                         r"|(?<![\d\w])\+\d{1,3}[ \-]?(?:\(\d{3}\)[ \-]?)?\d{3}[ \-]?\d{4}(?![\d\w])"),
     "medium", 0.85, None, 0),
]

_TRAILING_PUNCT = ".,;:)]}" + chr(34) + chr(39) + chr(96)


def scan(text: str) -> list[Finding]:
    """Return non-overlapping findings, highest severity / longest span winning overlaps."""
    raw: list[Finding] = []
    for ftype, pattern, severity, confidence, validator, group in _RULES:
        for m in pattern.finditer(text):
            value = m.group(group)
            start, end = m.start(group), m.end(group)
            # Trim sentence punctuation captured at the end of a value token.
            if ftype in ("secret_assignment", "password_assignment", "url_credentials"):
                trimmed = value.rstrip(_TRAILING_PUNCT)
                if trimmed and len(trimmed) >= 3:
                    end -= len(value) - len(trimmed)
                    value = trimmed
            if "[REDACTED:" in value:  # our own redaction tokens are not leaks
                continue
            if validator is not None and not validator(value, m):  # type: ignore[operator]
                continue
            if ftype == "secret_assignment" and set(_key_segments(m.group(1))) & {
                    "password", "passwd", "passphrase", "pwd"}:
                ftype = "password_assignment"
            raw.append(Finding(ftype, start, end, value, severity, confidence))
    # Resolve overlaps: critical first, then longest, then earliest.
    raw.sort(key=lambda f: (-SEVERITY_ORDER[f.severity], -(f.end - f.start), f.start))
    chosen: list[Finding] = []
    for f in raw:
        if any(f.start < c.end and c.start < f.end for c in chosen):
            continue
        chosen.append(f)
    return sorted(chosen, key=lambda f: f.start)


def risk_level(findings: list[Finding]) -> str:
    if not findings:
        return "none"
    return max(findings, key=lambda f: SEVERITY_ORDER[f.severity]).severity
