"""Deterministic sensitive-data detectors.

Pure stdlib regex + checksum validation (Luhn, Verhoeff, IBAN mod-97).
No ML model, no network, no cost — the same input always yields the same findings,
which is what makes the governance layer auditable.
"""
from __future__ import annotations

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


# (type, pattern, severity, confidence, validator or None, group)
_RULES: list[tuple[str, re.Pattern, str, float, object, int]] = [
    ("private_key", re.compile(
        r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----.*?-----END (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----",
        re.DOTALL), "critical", 0.99, None, 0),
    ("aws_access_key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), "critical", 0.97, None, 0),
    ("github_token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,})\b"),
     "critical", 0.97, None, 0),
    ("openai_api_key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b"), "critical", 0.95, None, 0),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
     "high", 0.96, None, 0),
    ("bearer_token", re.compile(r"(?i)\bBearer\s+([A-Za-z0-9._~+/=-]{16,})"), "high", 0.9, None, 1),
    ("url_credentials", re.compile(r"\b[a-z][a-z0-9+.-]*://[^/\s:@]+:([^/\s@]{3,})@"),
     "critical", 0.92, None, 1),
    ("secret_assignment", re.compile(
        r"(?i)\b(?:api[_-]?key|secret|access[_-]?token|auth[_-]?token|client[_-]?secret)\b"
        r"\s*[:=]\s*[\"']?([A-Za-z0-9._~+/=-]{12,})"), "critical", 0.9,
     lambda v: _entropy(v) > 3.0, 1),
    ("password_assignment", re.compile(
        r"(?i)\b(?:password|passwd|pwd)\b\s*[:=]\s*[\"']?([^\s\"']{6,})"), "critical", 0.9, None, 1),
    ("credit_card", re.compile(r"\b(?:\d[ -]?){13,19}\b"), "critical", 0.95,
     lambda v: 13 <= len(re.sub(r"\D", "", v)) <= 19 and _luhn_ok(re.sub(r"\D", "", v)), 0),
    ("iban", re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){3,7}(?:[ ]?[A-Z0-9]{1,3})?\b"),
     "high", 0.95, _iban_ok, 0),
    ("aadhaar", re.compile(r"\b[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}\b"), "high", 0.9,
     lambda v: _verhoeff_ok(re.sub(r"\D", "", v)), 0),
    ("pan", re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"), "high", 0.92,
     lambda v: v[3] in "PCHFATBLJG", 0),
    ("ssn", re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b"), "high", 0.9, None, 0),
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
     "medium", 0.95, None, 0),
    ("phone", re.compile(r"(?<![\d\w])(?:\+91[ -]?|0)?[6-9]\d{4}[ -]?\d{5}(?![\d\w])"
                         r"|(?<![\d\w])\+\d{1,3}[ -]?(?:\(\d{3}\)[ -]?)?\d{3}[ -]?\d{4}(?![\d\w])"),
     "medium", 0.85, None, 0),
]


def scan(text: str) -> list[Finding]:
    """Return non-overlapping findings, highest severity / longest span winning overlaps."""
    raw: list[Finding] = []
    for ftype, pattern, severity, confidence, validator, group in _RULES:
        for m in pattern.finditer(text):
            value = m.group(group)
            if "[REDACTED:" in value:  # our own redaction tokens are not leaks
                continue
            if validator is not None and not validator(value):  # type: ignore[operator]
                continue
            raw.append(Finding(ftype, m.start(group), m.end(group), value, severity, confidence))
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
