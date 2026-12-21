"""Claim-level consensus across council members.

Answers are split into claims (sentences). Claims from different members are
clustered by token-overlap (Jaccard) similarity. A claim supported by a majority
of members is a consensus claim; the agreement score is the share of all claims
that reached majority support. Deterministic and explainable — no judge model.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

_STOP = {"the", "a", "an", "and", "or", "of", "to", "in", "is", "are", "was", "were", "be", "been", "it", "its", "this", "that", "with", "for", "on", "as", "at", "by", "from"}
_SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+")


def extract_claims(text: str) -> list[str]:
    claims = []
    for part in _SENTENCE.split(text.strip()):
        part = re.sub(r"\s+", " ", part).strip(" -*•")
        if len(part.split()) >= 4:
            claims.append(part)
    return claims


def _tokens(claim: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", claim.lower()) if t not in _STOP and len(t) > 2}


def _similar(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


@dataclass
class ConsensusResult:
    agreement_score: float
    consensus_claims: list[str] = field(default_factory=list)
    disputed_claims: list[str] = field(default_factory=list)
    member_count: int = 0


def consensus(answers: list[str], similarity_threshold: float = 0.45) -> ConsensusResult:
    members = [extract_claims(a) for a in answers]
    n = len(answers)
    if n == 0:
        return ConsensusResult(0.0, [], [], 0)
    majority = n // 2 + 1
    clusters: list[dict] = []  # {tokens, text, supporters:set[int]}
    for idx, claims in enumerate(members):
        for claim in claims:
            toks = _tokens(claim)
            best, best_sim = None, 0.0
            for cluster in clusters:
                sim = _similar(toks, cluster["tokens"])
                if sim > best_sim:
                    best, best_sim = cluster, sim
            if best is not None and best_sim >= similarity_threshold:
                best["supporters"].add(idx)
                if len(claim) > len(best["text"]):
                    best["text"] = claim
            else:
                clusters.append({"tokens": toks, "text": claim, "supporters": {idx}})
    agreed = [c["text"] for c in clusters if len(c["supporters"]) >= majority]
    disputed = [c["text"] for c in clusters if len(c["supporters"]) < majority]
    total = len(clusters)
    score = round(len(agreed) / total, 4) if total else 0.0
    return ConsensusResult(score, agreed, disputed, n)
