import sqlite3

from fastapi.testclient import TestClient

from aegis.audit import AuditLog
from aegis.main import app

client = TestClient(app)


def test_audit_chain_and_tamper(tmp_path):
    log = AuditLog(str(tmp_path / "a.db"), "secret")
    log.append("council", {"decision": "redact"})
    log.append("council", {"decision": "pass"})
    assert log.verify() == {"valid": True, "entries": 2, "broken_at_seq": None}
    conn = sqlite3.connect(str(tmp_path / "a.db"))
    conn.execute("UPDATE audit SET payload='{\"decision\":\"pass\"}' WHERE seq=1")
    conn.commit()
    result = log.verify()
    assert result["valid"] is False and result["broken_at_seq"] == 1


def test_health_and_models():
    assert client.get("/api/v1/health").json()["status"] == "ok"
    members = client.get("/api/v1/models").json()["members"]
    assert len(members) >= 3


def test_analyze_redacts():
    r = client.post("/api/v1/analyze", json={
        "text": "mail priya@example.com card 4242 4242 4242 4242"})
    assert r.status_code == 200
    body = r.json()
    assert "priya@example.com" not in body["redacted_text"]
    assert body["finding_count"] == 2
    assert body["decision"] == "redact"


def test_council_end_to_end_and_audit():
    r = client.post("/api/v1/council", json={
        "text": "Reply to priya@example.com. Key sk-proj-FAKE1234567890abcdefghijklmnopqrstuv "
                "must stay secret. Confirm the deployment plan for Tuesday."})
    assert r.status_code == 200
    body = r.json()
    assert "sk-proj" not in body["redacted_prompt"]
    assert len(body["answers"]) >= 3
    assert body["decision"] in ("redact", "flag")
    assert body["final_answer"]
    assert body["verdict_signature"]
    assert client.get("/api/v1/audit/verify").json()["valid"] is True
    entries = client.get("/api/v1/audit").json()["entries"]
    assert entries and "sk-proj" not in str(entries)


def test_ui_serves():
    r = client.get("/")
    assert r.status_code == 200 and "Aegis" in r.text


def test_validation():
    assert client.post("/api/v1/analyze", json={"text": ""}).status_code == 422
