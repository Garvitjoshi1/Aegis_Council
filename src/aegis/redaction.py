"""Redaction: replace sensitive spans with stable tokens before any model sees text."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from . import vault
from .detectors import Finding, scan


@dataclass
class RedactionResult:
    redacted_text: str
    findings: list[Finding]
    # token -> sealed original (encrypted or hash-only). Never sent to models.
    vault_entries: dict[str, dict] = field(default_factory=dict)

    def public_findings(self) -> list[dict]:
        """Findings safe to return over the API: type/severity/span, never the value."""
        return [
            {"type": f.type, "severity": f.severity, "confidence": f.confidence,
             "start": f.start, "end": f.end, "placeholder": _token(f)}
            for f in self.findings
        ]


def _token(f: Finding) -> str:
    digest = hashlib.sha256(f.value.encode()).hexdigest()[:8]
    return f"[REDACTED:{f.type.upper()}:{digest}]"


def redact(text: str, vault_key: str = "") -> RedactionResult:
    findings = scan(text)
    entries: dict[str, dict] = {}
    out, cursor = [], 0
    for f in findings:
        token = _token(f)
        entries[token] = vault.seal(f.value, vault_key)
        out.append(text[cursor:f.start])
        out.append(token)
        cursor = f.end
    out.append(text[cursor:])
    return RedactionResult("".join(out), findings, entries)


def restore(redacted_text: str, vault_entries: dict[str, dict], vault_key: str) -> str:
    """Restore originals. Requires the vault key used at redaction time."""
    result = redacted_text
    for token, entry in vault_entries.items():
        result = result.replace(token, vault.unseal(entry, vault_key))
    return result
