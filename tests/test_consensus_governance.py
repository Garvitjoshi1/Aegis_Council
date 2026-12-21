from aegis import governance
from aegis.consensus import consensus
from aegis.detectors import scan


def test_consensus_majority_claims():
    answers = [
        "The deployment finished successfully on Tuesday. Rollback is available if needed.",
        "The deployment finished successfully on Tuesday. Monitoring looks healthy overall.",
        "The deployment finished successfully on Tuesday. Rollback is available if needed.",
    ]
    r = consensus(answers)
    assert r.agreement_score > 0
    assert any("deployment finished" in c for c in r.consensus_claims)


def test_consensus_disagreement():
    r = consensus(["Cats are small domestic mammals kept as pets.",
                   "Quantum computers use qubits and superposition principles.",
                   "The stock market rose sharply during morning trading."])
    assert r.agreement_score == 0.0


def test_govern_input_modes():
    findings = scan("key sk-proj-FAKE1234567890abcdefghijklmnopqrstuv")
    assert governance.govern_input(findings, "redact").decision == "redact"
    assert governance.govern_input(findings, "block").decision == "block"
    assert governance.govern_input(findings, "flag").decision == "flag"
    assert governance.govern_input([], "block").decision == "pass"


def test_govern_output_blocks_critical_leak():
    leak = scan("here is sk-proj-FAKE1234567890abcdefghijklmnopqrstuv for you")
    ok = consensus(["Same answer here for everyone.", "Same answer here for everyone."])
    assert governance.govern_output(leak, ok).decision == "block"


def test_govern_output_flags_low_agreement():
    low = consensus(["Cats are small domestic mammals kept as pets.",
                     "Quantum computers use qubits and superposition principles.",
                     "The stock market rose sharply during morning trading."])
    assert governance.govern_output([], low, 0.34).decision == "flag"
