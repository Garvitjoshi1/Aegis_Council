from aegis.detectors import risk_level, scan


def types(text):
    return {f.type for f in scan(text)}


def test_email_and_phone():
    assert "email" in types("mail me at priya.sharma@example.com please")
    assert "phone" in types("call +91 98765 43210 tomorrow")


def test_api_keys_and_tokens():
    assert "openai_api_key" in types("key sk-proj-FAKE1234567890abcdefghijklmnopqrstuv end")
    assert "aws_access_key" in types("aws AKIAIOSFODNN7EXAMPLE here")
    assert "github_token" in types("token ghp_" + "a" * 36)
    assert "jwt" in types("auth eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.signaturepart123")


def test_secret_and_password_assignments():
    assert "secret_assignment" in types("api_key = 'xK9mQ2wZ8vN4pL7rT5yH3j'")
    assert "password_assignment" in types("the password=TempPass!234 was shared")


def test_credit_card_luhn_guard():
    assert "credit_card" in types("card 4242 4242 4242 4242 on file")
    assert "credit_card" not in types("order number 4242 4242 4242 4241 shipped")  # fails Luhn


def test_indian_ids():
    assert "pan" in types("PAN ABCPE1234F verified")  # 4th char P = person
    assert "pan" not in types("code ABCZE1234F here")  # invalid entity char
    # 234567890124 is a Verhoeff-valid test Aadhaar-style number
    assert "aadhaar" in types("aadhaar 2345 6789 0124 linked")


def test_private_key_and_url_credentials():
    pem = "-----BEGIN PRIVATE KEY-----\nMIIBfake\n-----END PRIVATE KEY-----"
    assert "private_key" in types(pem)
    assert "url_credentials" in types("db at postgres://admin:s3cretpass@db.internal:5432/app")


def test_clean_text_no_findings():
    assert scan("Explain how photosynthesis works in simple terms.") == []
    assert risk_level([]) == "none"


def test_overlap_resolution_prefers_critical():
    findings = scan("api_key=sk-proj-FAKE1234567890abcdefghijklmnopqrstuv")
    assert len(findings) == 1
    assert findings[0].severity == "critical"


def test_redaction_tokens_are_not_leaks():
    assert scan("password=[REDACTED:PASSWORD_ASSIGNMENT:b541f9e2] was rotated") == []
