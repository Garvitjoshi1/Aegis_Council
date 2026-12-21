"""Regression tests for detection gaps found in live testing (Dec 2026).

Each failing prompt class from production is covered, plus variants and
false-positive guards so the broader rules do not flag ordinary prose or code.
"""
from aegis.detectors import scan
from aegis.redaction import redact


def types(text):
    return {f.type for f in scan(text)}


def values(text):
    return [f.value for f in scan(text)]


# --- 1. Connection strings with special characters in the password ---------

def test_mongodb_uri_password_with_at_and_bang():
    text = ("connection string mongodb+srv://admin_prod:P@ssw0rd987!"
            "@cluster0.xyz.mongodb.net/users rotate it")
    findings = scan(text)
    assert "url_credentials" in {f.type for f in findings}
    assert any(f.value == "P@ssw0rd987!" for f in findings)
    assert "P@ssw0rd987!" not in redact(text).redacted_text


def test_connection_string_schemes_and_variants():
    for uri in [
        "postgres://svc:Str0ng#Pass@db.example.com:5432/app",
        "mysql://root:p@ss@word1@10.0.0.5:3306/shop",
        "redis://:onlypassword99@cache.internal:6379/0",
        "amqp://guest:guestpass123@mq.example.com/vhost",
        "https://deploy:T0ken!xyz@ci.example.com/hook",
    ]:
        assert "url_credentials" in types(f"connect via {uri} please"), uri


def test_plain_url_no_credentials():
    assert scan("docs at https://example.com/guide?email=team@example.com here") == [
        f for f in scan("docs at https://example.com/guide?email=team@example.com here")
        if f.type == "email"
    ]


# --- 2. AWS keys and env-style secret assignments ---------------------------

def test_aws_key_pair_committed():
    text = ("AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE and "
            "AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY")
    found = types(text)
    assert "aws_access_key" in found
    assert "secret_assignment" in found
    redacted = redact(text).redacted_text
    assert "AKIAIOSFODNN7EXAMPLE" not in redacted
    assert "wJalrXUtnFEMI" not in redacted


def test_env_and_json_credential_assignments():
    cases = [
        "DATABASE_PASSWORD=Sup3rSecret!99",
        "export JWT_SECRET='a8F3kQ9wZ2vN7pL4rT6y'",
        '"client_secret": "9fK2mQ8wZ4vN7pL3rT6yH1jB"',
        "clientSecret = `mQ8wZ4vN7pL3rT6yH1jB9fK2`",
        "webhook-secret: abcd1234EFGH5678ijkl",
        "SIGNING_KEY=kQ9wZ2vN7pL4rT6yH3jB8fM5",
        "Server=db;User Id=sa;Password=Str0ngPass!42;",
    ]
    for text in cases:
        assert types(text) & {"secret_assignment", "password_assignment"}, text


# --- 3. SSH / prose-stated passphrases --------------------------------------

def test_ssh_passphrase_in_prose():
    text = ("ssh -i ~/.ssh/prod_rsa deploy@192.168.1.45 "
            "using passphrase Winter2026#Secure audit permissions")
    found = types(text)
    assert "password_assignment" in found
    assert "private_key_path" in found
    assert "private_ip" in found
    assert "Winter2026#Secure" not in redact(text).redacted_text


def test_prose_credential_forms():
    for text in [
        "the admin password is Monsoon!4821 for now",
        "passphrase: correct-horse-9-Battery",
        "login with password Sunrise#7788 please",
        "the webhook secret set to Zx9Qw8Er7Ty6Ui5Op4",
    ]:
        assert "password_assignment" in types(text), text


# --- 4. Prefixed provider secrets -------------------------------------------

def test_whsec_and_prefixed_secrets():
    for secret in [
        "whsec_998877665544332211aabbcc",
        "sk_live_51H7exampleFakeKey1234567890ab",
        "xoxb-123456789012-abcdefghijkl",
        "glpat-abcdefghijklmnopqrst",
        "hf_abcdefghijklmnopqrstuvwxyz123456",
        "npm_abcdefghijklmnopqrstuvwxyz1234567890",
        "AIzaSyA1234567890abcdefghijklmnopqrstuv",
    ]:
        assert "prefixed_secret" in types(f"secret {secret} leaked"), secret


# --- Working cases must keep working -----------------------------------------

def test_jwt_and_pii_still_detected():
    jwt = ("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
           "eyJzdWIiOiIxMjM0NTY3ODkwIiwicm9sZSI6ImFkbWluIn0."
           "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c")
    assert "jwt" in types(f"token {jwt} expired?")
    found = types("John Doe (DOB: 04/12/1988, SSN: 123-45-6789) locked out")
    assert "ssn" in found
    assert "date_of_birth" in found


def test_auth_headers():
    assert "basic_auth" in types("Authorization: Basic dXNlcjpwYXNzd29yZA==")
    assert "bearer_token" in types("Authorization: Bearer abcdefghijklmnopqrstuvwxyz0123")


# --- False-positive guards ----------------------------------------------------

def test_benign_prose_not_flagged():
    benign = [
        "Explain how password rotation works with zero downtime.",
        "The password is incorrect and the passphrase is required to log in.",
        "What is the cleanest way to rotate a credential without downtime?",
        "Our token budget is 5000 and the password policy requires 12 characters.",
        "How do I verify an HMAC webhook signature locally?",
        "The secret to good onboarding is clear documentation.",
    ]
    for text in benign:
        assert scan(text) == [], text


def test_code_references_and_placeholders_not_flagged():
    benign = [
        "API_KEY=process.env.API_KEY",
        "const secret = process.env.JWT_SECRET;",
        "password = os.environ['DB_PASSWORD']",
        "api_key = 'your-api-key-here'",
        "AWS_SECRET_ACCESS_KEY=${AWS_SECRET_ACCESS_KEY}",
        "token_count=5000",
        "password_policy=strict",
        "author=garvit",
        "secret_key = 'changeme'",
    ]
    for text in benign:
        assert scan(text) == [], text


def test_dollar_sign_inside_password_is_not_env_reference():
    assert "password_assignment" in types("using passphrase Orbit5594$i2Fak to log in")
    assert scan("API_KEY=$MY_API_KEY") == []
