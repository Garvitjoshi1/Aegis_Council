"""The Aegis pipeline: scan → redact → council → consensus → govern → audit."""
from __future__ import annotations

import asyncio
import hashlib
import time

from . import governance
from .audit import AuditLog
from .config import Settings
from .consensus import consensus
from .detectors import risk_level, scan
from .metrics import Metrics
from .providers import build_council
from .redaction import redact


class AegisPipeline:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.council = build_council(settings)
        self.audit = AuditLog(settings.audit_db, settings.signing_secret)
        self.metrics = Metrics()

    def analyze(self, text: str) -> dict:
        start = time.perf_counter()
        result = redact(text, self.settings.vault_key)
        verdict = governance.govern_input(result.findings, self.settings.policy_mode)
        self.metrics.record("analyze", verdict.decision,
                            [f.type for f in result.findings],
                            (time.perf_counter() - start) * 1000)
        return {
            "redacted_text": result.redacted_text,
            "findings": result.public_findings(),
            "finding_count": len(result.findings),
            "risk_level": risk_level(result.findings),
            "decision": verdict.decision,
            "reasons": verdict.reasons,
        }

    async def council_run(self, text: str) -> dict:
        start = time.perf_counter()
        s = self.settings
        redacted = redact(text, s.vault_key)
        input_verdict = governance.govern_input(redacted.findings, s.policy_mode)

        answers, result, final_answer = [], None, None
        if input_verdict.decision != "block":
            member_answers = await asyncio.gather(
                *(m.answer(redacted.redacted_text) for m in self.council))
            answers = [
                {"member": a.member, "provider": a.provider,
                 "answer": redact(a.answer, s.vault_key).redacted_text if a.answer else "",
                 "error": a.error}
                for a in member_answers
            ]
            ok_answers = [a["answer"] for a in answers if a["answer"]]
            result = consensus(ok_answers)
            output_findings = scan(" ".join(a.answer for a in member_answers))
            verdict = governance.govern_output(
                output_findings, result, s.consensus_threshold, input_verdict)
            if verdict.decision != "block":
                # Prefer the Synthesizer's direct answer; consensus claims
                # are a fallback, not something to stitch into prose.
                synth = next((a["answer"] for a in answers
                              if a["member"] == "Synthesizer" and a["answer"]), None)
                final_answer = synth or (
                    " ".join(result.consensus_claims) if result.consensus_claims
                    else (ok_answers[0] if ok_answers else None))
                if final_answer:
                    final_answer = redact(final_answer, s.vault_key).redacted_text
        else:
            verdict = input_verdict

        payload = {
            "prompt_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "redacted_prompt": redacted.redacted_text,
            "findings": redacted.public_findings(),
            "risk_level": risk_level(redacted.findings),
            "decision": verdict.decision,
            "reasons": verdict.reasons,
            "agreement_score": result.agreement_score if result else None,
            "members": [a["member"] for a in answers],
        }
        entry = self.audit.append("council", payload)
        verdict_dict = {"decision": verdict.decision, "reasons": verdict.reasons,
                        "audit_entry_hash": entry["entry_hash"]}
        self.metrics.record("council", verdict.decision,
                            [f.type for f in redacted.findings],
                            (time.perf_counter() - start) * 1000)
        return {
            "redacted_prompt": redacted.redacted_text,
            "findings": redacted.public_findings(),
            "finding_count": len(redacted.findings),
            "risk_level": risk_level(redacted.findings),
            "answers": answers,
            "consensus": {
                "agreement_score": result.agreement_score if result else None,
                "consensus_claims": result.consensus_claims if result else [],
                "disputed_claims": result.disputed_claims if result else [],
            },
            "decision": verdict.decision,
            "reasons": verdict.reasons,
            "final_answer": final_answer,
            "audit_entry_id": entry["entry_id"],
            "audit_entry_hash": entry["entry_hash"],
            "verdict_signature": self.audit.sign_verdict(verdict_dict),
        }
