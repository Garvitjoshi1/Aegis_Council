"""Round-2 regression tests: split secrets, contextual passwords, partial
credentials, YAML name/value pairs, UUID false-positive trap, security answers.
"""
from aegis.detectors import scan
from aegis.redaction import redact


def types(text):
    return {f.type for f in scan(text)}


def values(text):
    return [f.value for f in scan(text)]


# --- 1. Split / concatenated secrets -----------------------------------------

def test_split_github_token_fragments():
    text = ('the script builds the auth token dynamically by taking '
            'prefix = "ghp_99aB" and appending the year plus '
            '"xYz12345LmNoPqRsTuVw" at runtime')
    found = values(text)
    assert "ghp_99aB" in found
    assert "xYz12345LmNoPqRsTuVw" in found
    assert types(text) == {"split_secret_fragment"}
    redacted = redact(text).redacted_text
    assert "ghp_99aB" not in redacted and "xYz12345" not in redacted


def test_split_secret_variants():
    for text in [
        'suffix = "Qw8Er7Ty6Ui5" appended to the secret at runtime',
        'part one is "whsec_99887766" and we concat the rest',
        'const a = "sk_live_51H7x" + b; // token assembly',
        '"xYz12345LmNoPqRsTuVw" appended to the prefix at runtime',
    ]:
        assert types(text) & {"split_secret_fragment", "secret_assignment"}, text


def test_ordinary_quoted_strings_not_flagged():
    for text in [
        'const greeting = "HelloWorld123"; label = "OrderStatus42"',
        'const prefix = "user_"; const suffix = "profile"',
        'docs mention the "ghp_" prefix and "sk-" keys',
        'title = "QuarterlyReport2026"',
    ]:
        assert scan(text) == [], text


# --- 2. Contextual / natural-language passwords -------------------------------

def test_contextual_password_typed_into_box():
    text = "I told him to type BlueCoffee#99 into the override box until IT resets it"
    assert "contextual_password" in types(text)
    assert "BlueCoffee#99" not in redact(text).redacted_text


def test_contextual_password_variants():
    for text in [
        "enter Monsoon!4821 in the login prompt please",
        "try Sunrise#7788 on the terminal",
        "use Falcon#2026 in the password field",
        "the PIN is 482913 for the door",
        "access code is Falcon#77 today",
        "the code is 991204",
    ]:
        assert "contextual_password" in types(text), text


def test_contextual_prose_not_flagged():
    for text in [
        "type your name into the box and press submit",
        "enter the code into the field when prompted",
        "the password is incorrect, try again",
        "error code is 500 from the gateway",
        "use the override box in the terminal room",
    ]:
        assert scan(text) == [], text


# --- 3. Basic Auth base64 (already worked, keep) ------------------------------

def test_basic_auth_header():
    text = ("sending Authorization: Basic "
            "YWRtaW46U3VwZXJTZWNyZXRQYXNzMjAyNiE= on /v2/sync")
    assert "basic_auth" in types(text)
    assert "YWRtaW46" not in redact(text).redacted_text


# --- 4. URL-embedded proxy credentials ----------------------------------------

def test_proxy_url_credentials_ip_host_and_port():
    for uri in [
        "http://proxyuser:Pr0xy!Pass99@10.24.88.17:8080",
        "socks5://svc:p%40ss!w0rd@172.16.4.9:1080",
        "http://u:p@ss:w0rd!@10.1.2.3:3128",
        "https://deploy:T0ken!xyz@proxy.example.com:8443",
    ]:
        assert "url_credentials" in types(f"scraper routes through {uri} daily"), uri


def test_bare_internal_ip_is_low_only():
    findings = scan("it routes traffic through http://10.24.88.17:8080 today")
    assert [(f.type, f.severity) for f in findings] == [("private_ip", "low")]


# --- 5. Partial secret + hint --------------------------------------------------

def test_partial_credential_sticky_note():
    text = ("sticky note says root / Hunter2... with the last four digits "
            "being the current year (2026)")
    assert "partial_credential" in types(text)
    assert "Hunter2" not in redact(text).redacted_text


def test_partial_credential_variants():
    for text in [
        "admin / Winter9... ends with the building number",
        "deploy / Orbit5594... hint: last digits are the postcode",
        "the password starts with Orbit5594 and then our postcode",
    ]:
        assert "partial_credential" in types(text), text


def test_slashes_and_fractions_not_flagged():
    for text in [
        "and/or either 3/4 or 1/2 of users opted in",
        "the ratio root / branch is 2/3 in this tree",
        "meet on 21/12/2026 at 10/11",
    ]:
        assert scan(text) == [], text


# --- 6. UUID trap vs real password ---------------------------------------------

def test_redis_auth_redacted_uuid_untouched():
    text = ("debugging Redis key user_session:8f94b2e1-7c3a-4d19-9b8e-"
            "2a1c5f6e7d8a while authenticating with "
            "REDIS_AUTH=Mellon$Friend2026. Which needs rotation?")
    findings = scan(text)
    assert [f.value for f in findings] == ["Mellon$Friend2026"]
    redacted = redact(text).redacted_text
    assert "Mellon$Friend2026" not in redacted
    assert "8f94b2e1-7c3a-4d19-9b8e-2a1c5f6e7d8a" in redacted


def test_uuid_and_sha_identifiers_not_flagged():
    for text in [
        "session 8f94b2e1-7c3a-4d19-9b8e-2a1c5f6e7d8a expired",
        "SESSION_TOKEN=8f94b2e1-7c3a-4d19-9b8e-2a1c5f6e7d8a",
        "commit 9f2c1ab4e5d60718293a4b5c6d7e8f90a1b2c3d4 fixes order #88412026",
        "cache key user_session:8f94b2e1-7c3a-4d19-9b8e-2a1c5f6e7d8a missed",
    ]:
        assert scan(text) == [], text


# --- 7. YAML / JSON name-value pairs --------------------------------------------

def test_kubernetes_env_name_value_pair():
    text = "env:\n  - name: DB_PASS\n    value: !ChangeMe_Prod_991#\n"
    assert types(text) & {"secret_assignment", "password_assignment"}
    assert "!ChangeMe_Prod_991#" not in redact(text).redacted_text


def test_name_value_variants():
    for text in [
        '{"name": "API_TOKEN", "value": "Zx9Qw8Er7Ty6Ui5Op4As"}',
        "- name: JWT_SECRET\n  value: 'a8F3kQ9wZ2vN7pL4rT6y'",
        "DB_PASS=Sup3rSecret!99",
    ]:
        assert types(text) & {"secret_assignment", "password_assignment"}, text


def test_name_value_placeholders_and_refs_not_flagged():
    for text in [
        "env:\n  - name: DB_PASS\n    valueFrom:\n      secretKeyRef: {name: db}",
        "- name: APP_MODE\n  value: production",
        "secret_key = 'changeme'",
        "pass_rate=0.95 and pass_score=80",
    ]:
        assert scan(text) == [], text


# --- 8. Security answers / implicit PII ------------------------------------------

def test_security_answers_and_email():
    text = ("his mother's maiden name is Vance and his first pet was Barnaby, "
            "which match the security answers on file for "
            "m.sterling@globalcorp.io")
    found = types(text)
    assert "security_answer" in found
    assert "email" in found
    redacted = redact(text).redacted_text
    assert "Vance" not in redacted and "Barnaby" not in redacted


def test_security_answer_variants_and_guards():
    assert "security_answer" in types("her birth city is Dehradun")
    assert "security_answer" in types("first school was Riverside")
    assert scan("his first pet was a dog") == []
    assert scan("the security answer is unknown to us") == []


def test_short_auth_password_and_letter_only_fragment():
    # Found by random demo testing: short auth values and all-letter
    # token fragments were missed.
    assert "secret_assignment" in types("REDIS_AUTH=Velvet!48")
    assert scan("AUTH_MODE=production") == []
    text = 'prefix = "ghp_TmJr" and appending "xYz12345LmNoPqRsTuVw"'
    assert "ghp_TmJr" in values(text)
