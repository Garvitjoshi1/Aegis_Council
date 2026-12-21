import pytest

from aegis import vault
from aegis.redaction import redact, restore

TEXT = "Email priya@example.com, card 4242 4242 4242 4242, key sk-proj-FAKE1234567890abcdefghijklmnopqrstuv"


def test_redaction_removes_values():
    r = redact(TEXT)
    assert "priya@example.com" not in r.redacted_text
    assert "4242" not in r.redacted_text
    assert "sk-proj" not in r.redacted_text
    assert r.redacted_text.count("[REDACTED:") == 3


def test_public_findings_never_leak_values():
    for f in redact(TEXT).public_findings():
        assert "value" not in f


def test_round_trip_with_vault_key():
    r = redact(TEXT, vault_key="correct horse battery staple")
    assert restore(r.redacted_text, r.vault_entries, "correct horse battery staple") == TEXT


def test_wrong_key_fails():
    r = redact(TEXT, vault_key="right-key")
    with pytest.raises(ValueError):
        restore(r.redacted_text, r.vault_entries, "wrong-key")


def test_hash_only_is_irreversible():
    r = redact(TEXT)  # no vault key
    assert all(e["mode"] == "hash_only" for e in r.vault_entries.values())
    with pytest.raises(ValueError):
        restore(r.redacted_text, r.vault_entries, "any-key")


def test_vault_tamper_detected():
    token = vault.encrypt("secret", "k")
    blob = bytearray(__import__("base64").urlsafe_b64decode(token))
    blob[-1] ^= 1
    bad = __import__("base64").urlsafe_b64encode(bytes(blob)).decode()
    with pytest.raises(ValueError):
        vault.decrypt(bad, "k")
