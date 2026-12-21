"""Security hardening: headers, CSP, body limits, no CDN docs, UI assets."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
os.environ.setdefault("AEGIS_AUDIT_DB", os.path.join(tempfile.mkdtemp(), "test_audit.db"))

from fastapi.testclient import TestClient

from aegis.main import app

client = TestClient(app)

EXPECTED = {
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "referrer-policy": "no-referrer",
    "cross-origin-opener-policy": "same-origin",
    "cross-origin-resource-policy": "same-origin",
}


def _assert_headers(resp):
    for name, value in EXPECTED.items():
        assert resp.headers.get(name) == value, name
    csp = resp.headers.get("content-security-policy", "")
    assert "default-src 'self'" in csp
    assert "script-src 'self'" in csp
    assert "frame-ancestors 'none'" in csp
    assert "unsafe-inline" not in csp and "unsafe-eval" not in csp
    assert "camera=()" in resp.headers.get("permissions-policy", "")


def test_headers_on_page_api_and_static():
    for path in ("/", "/api/v1/health", "/static/app.css", "/static/app.js"):
        resp = client.get(path)
        assert resp.status_code == 200, path
        _assert_headers(resp)


def test_headers_on_errors_and_no_store_for_api():
    resp = client.get("/api/v1/does-not-exist")
    assert resp.status_code == 404
    _assert_headers(resp)
    assert client.get("/api/v1/health").headers.get("cache-control") == "no-store"


def test_hsts_only_behind_https():
    plain = client.get("/api/v1/health")
    assert "strict-transport-security" not in plain.headers
    proxied = client.get("/api/v1/health", headers={"x-forwarded-proto": "https"})
    assert "max-age=31536000" in proxied.headers["strict-transport-security"]


def test_no_cors_wildcard():
    resp = client.get("/api/v1/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in resp.headers


def test_oversized_body_rejected():
    resp = client.post("/api/v1/analyze", json={"text": "x" * 300_000})
    assert resp.status_code == 413
    _assert_headers(resp)


def test_docs_disabled_no_cdn():
    assert client.get("/docs").status_code == 404
    assert client.get("/redoc").status_code == 404


def test_ui_has_no_inline_script_or_style():
    html = client.get("/").text
    assert "<script src=\"/static/app.js\"" in html
    assert "<style" not in html
    assert "fonts.googleapis" not in html  # system font stacks, no external fetch
    js = client.get("/static/app.js").text
    assert ".innerHTML" not in js  # textContent-only rendering (XSS guard)
    assert "sessionStorage" not in js
    # Storage is consent-gated (v0.6.0 settings): the only preference write
    # path refuses to write before a consent choice, and the remembered
    # transcript is the redacted one, never the raw prompt (the raw prompt
    # is shown only in the user's own bubble, via textContent).
    assert "if (!prefs.consent) return;" in js
    assert "aegis.chat.v1" in js and "Thinking…" in js


def test_error_responses_do_not_leak_internals():
    resp = client.post("/api/v1/analyze", json={"text": ""})
    assert resp.status_code == 422
    assert "Traceback" not in resp.text and "/home/" not in resp.text
