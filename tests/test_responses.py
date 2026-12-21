"""Natural council answers, no boilerplate, direct input -> output UI."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
os.environ.setdefault("AEGIS_AUDIT_DB", os.path.join(tempfile.mkdtemp(), "test_audit.db"))

from fastapi.testclient import TestClient

from aegis.main import app

client = TestClient(app)
BOILERPLATE = ("Based on the material provided", "material provided states",
               "cannot and should not be reconstructed")


def _council(text):
    r = client.post("/api/v1/council", json={"text": text})
    assert r.status_code == 200
    return r.json()


def test_draft_request_gets_a_real_draft():
    body = _council(
        "Please draft a reply to priya.sharma@example.com confirming the "
        "deployment. The staging key is "
        "sk-proj-FAKE1234567890abcdefghijklmnopqrstuv and must not be shared.")
    final = body["final_answer"]
    assert "Subject:" in final and "deployment" in final.lower()
    assert "[REDACTED:EMAIL:" in final          # placeholder, not the address
    assert "priya.sharma@example.com" not in final
    assert "sk-proj" not in final
    for phrase in BOILERPLATE:
        assert phrase not in final
        assert all(phrase not in a["answer"] for a in body["answers"])


def test_rotation_request_gets_steps_not_echo():
    body = _council(
        "Timeouts using mongodb+srv://admin_prod:P@ssw0rd987!@cluster0.example.net/users"
        " — how do I rotate this credential with zero downtime?")
    final = body["final_answer"]
    assert "zero-downtime" in final.lower() or "zero downtime" in final.lower()
    assert "P@ssw0rd987" not in final
    assert body["consensus"]["agreement_score"] >= 0.34


def test_clean_question_answered_directly():
    body = _council(
        "Explain, in simple terms, why deterministic rules are useful for "
        "governing LLM outputs in regulated industries.")
    assert "deterministic" in body["final_answer"].lower()
    assert body["decision"] == "pass"


def test_ui_is_direct_with_plain_words_and_no_deliberation_dump():
    html = client.get("/").text
    assert "What should the council check?" in html
    # plain action words; no version number next to the name
    assert "Hide secrets" in html and ">Send</button>" in html
    assert "Convene" not in html and "Scan &amp; redact" not in html
    assert "topbar-version" not in html and "v0.10.0" not in html
    # resizable sidebar handle
    assert 'role="separator"' in html and "sidebar-resize" in html
    assert "Liquid Glass" not in html
    css = client.get("/static/app.css").text
    assert "#131314" in css and "#0e0e0f" in css and "#1e1f20" in css
    assert "radial-gradient" not in css and "linear-gradient" not in css
    assert "--sidebar-width" in css and ".resize-handle" in css
    js = client.get("/static/app.js").text
    # no deliberation dump anywhere in the reply rendering
    for gone in ("Reviewed by Council", "Agent notes", "Consensus claims",
                 "Disputed claims", "council agreement", "Scan complete"):
        assert gone not in js
    # direct output: critical-only plain alert line, verified badge kept
    assert "items\" + \" hidden: \"" in js or "hidden: " in js
    assert "Verified" in js and "aria-expanded" in js
    assert "Audit entry " in js  # only behind the Verified badge click
    # own prompt shown as entered with copy; saved chat stays redacted
    assert "bubble.textContent = text" in js
    assert "hidden from the model" in js
    # sidebar resize: drag, keyboard, reset, consent-gated save
    assert "pointerdown" in js and "ArrowLeft" in js and "dblclick" in js
    assert "sidebarWidth" in js


def test_health_reports_version_but_ui_does_not():
    assert client.get("/api/v1/health").json()["version"] == "0.10.0"


def test_logo_and_intro_assets():
    html = client.get("/").text
    assert "/static/logo.svg" in html and "apple-touch-icon" in html
    assert 'id="intro-video"' in html and "intro-dark.mp4" in html
    for asset in ("logo.svg", "logo-mark.svg", "favicon-32.png",
                  "apple-touch-icon.png", "intro-dark.mp4", "intro-light.mp4",
                  "intro-dark-poster.png", "intro-light-poster.png"):
        r = client.get("/static/" + asset)
        assert r.status_code == 200 and len(r.content) > 200, asset
    js = client.get("/static/app.js").text
    # intro hides on composer click/typing/sample/send, returns on new chat
    assert "hideIntro" in js and "showIntro" in js
    assert "prefers-reduced-motion" in js
