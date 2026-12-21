from __future__ import annotations

from pydantic import BaseModel, Field


class TextRequest(BaseModel):
    text: str = Field(min_length=1, description="Prompt or document to process.")


class FindingOut(BaseModel):
    type: str
    severity: str
    confidence: float
    start: int
    end: int
    placeholder: str


class AnalyzeResponse(BaseModel):
    redacted_text: str
    findings: list[FindingOut]
    finding_count: int
    risk_level: str
    decision: str
    reasons: list[str]


class MemberAnswerOut(BaseModel):
    member: str
    provider: str
    answer: str
    error: str | None = None


class ConsensusOut(BaseModel):
    agreement_score: float | None
    consensus_claims: list[str]
    disputed_claims: list[str]


class CouncilResponse(BaseModel):
    redacted_prompt: str
    findings: list[FindingOut]
    finding_count: int
    risk_level: str
    answers: list[MemberAnswerOut]
    consensus: ConsensusOut
    decision: str
    reasons: list[str]
    final_answer: str | None
    audit_entry_id: str
    audit_entry_hash: str
    verdict_signature: str
