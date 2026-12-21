"""Deterministic governance: rules decide, models only propose.

Decisions: PASS (clean), REDACT (sensitive data removed, proceed),
FLAG (human review advised), BLOCK (do not proceed / do not release answer).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .consensus import ConsensusResult
from .detectors import SEVERITY_ORDER, Finding


@dataclass
class Verdict:
    decision: str  # pass | redact | flag | block
    reasons: list[str] = field(default_factory=list)


def govern_input(findings: list[Finding], policy_mode: str = "redact") -> Verdict:
    if not findings:
        return Verdict("pass", ["No sensitive data detected in input."])
    worst = max(findings, key=lambda f: SEVERITY_ORDER[f.severity]).severity
    kinds = sorted({f.type for f in findings})
    if worst == "critical" and policy_mode == "block":
        return Verdict("block", [f"Critical sensitive data in input ({', '.join(kinds)}); "
                                  "policy_mode=block refuses to process it."])
    if worst == "critical" and policy_mode == "flag":
        return Verdict("flag", [f"Critical sensitive data redacted ({', '.join(kinds)}); "
                                 "flagged for human review per policy_mode=flag."])
    return Verdict("redact", [f"{len(findings)} sensitive item(s) redacted before any model "
                               f"saw the text ({', '.join(kinds)})."])


def govern_output(
    output_findings: list[Finding],
    consensus_result: ConsensusResult,
    consensus_threshold: float = 0.34,
    input_verdict: Verdict | None = None,
) -> Verdict:
    reasons: list[str] = list(input_verdict.reasons) if input_verdict else []
    if output_findings:
        worst = max(output_findings, key=lambda f: SEVERITY_ORDER[f.severity]).severity
        kinds = sorted({f.type for f in output_findings})
        if worst == "critical":
            reasons.append(f"Council answer contained critical sensitive data ({', '.join(kinds)}); "
                           "answer withheld.")
            return Verdict("block", reasons)
        reasons.append(f"Sensitive data in council answer redacted ({', '.join(kinds)}).")
        return Verdict("redact", reasons)
    if consensus_result.member_count > 1 and consensus_result.agreement_score < consensus_threshold:
        reasons.append(
            f"Council agreement {consensus_result.agreement_score:.2f} is below threshold "
            f"{consensus_threshold:.2f}; human review advised before acting on this answer.")
        return Verdict("flag", reasons)
    if input_verdict and input_verdict.decision in ("redact", "flag"):
        return Verdict(input_verdict.decision, reasons)
    reasons.append("Answer clean; council agreement acceptable.")
    return Verdict("pass", reasons)
