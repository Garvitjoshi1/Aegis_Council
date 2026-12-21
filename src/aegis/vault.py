"""Redaction vault — reversible only with the vault key.

Pure-stdlib authenticated encryption: keystream from HMAC-SHA256 in counter mode,
encrypt-then-MAC with an independent HMAC key. This keeps the project dependency-free
and free; the construction is standard (HMAC-CTR + EtM) and documented honestly in
the README. If no vault key is configured, only SHA-256 hashes are stored and
redaction is irreversible by design.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os


def _derive(key: str, label: bytes) -> bytes:
    return hmac.new(key.encode(), label, hashlib.sha256).digest()


def _keystream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
    out, counter = b"", 0
    while len(out) < length:
        out += hmac.new(enc_key, nonce + counter.to_bytes(4, "big"), hashlib.sha256).digest()
        counter += 1
    return out[:length]


def encrypt(plaintext: str, vault_key: str) -> str:
    enc_key, mac_key = _derive(vault_key, b"aegis-enc"), _derive(vault_key, b"aegis-mac")
    nonce = os.urandom(16)
    data = plaintext.encode()
    cipher = bytes(a ^ b for a, b in zip(data, _keystream(enc_key, nonce, len(data))))
    tag = hmac.new(mac_key, nonce + cipher, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(nonce + tag + cipher).decode()


def decrypt(token: str, vault_key: str) -> str:
    enc_key, mac_key = _derive(vault_key, b"aegis-enc"), _derive(vault_key, b"aegis-mac")
    blob = base64.urlsafe_b64decode(token.encode())
    nonce, tag, cipher = blob[:16], blob[16:48], blob[48:]
    expected = hmac.new(mac_key, nonce + cipher, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected):
        raise ValueError("vault entry failed authentication (wrong key or tampered)")
    plain = bytes(a ^ b for a, b in zip(cipher, _keystream(enc_key, nonce, len(cipher))))
    return plain.decode()


def seal(value: str, vault_key: str) -> dict:
    """Store an original: encrypted if a key exists, hash-only otherwise."""
    if vault_key:
        return {"mode": "encrypted", "ciphertext": encrypt(value, vault_key),
                "sha256": hashlib.sha256(value.encode()).hexdigest()}
    return {"mode": "hash_only", "sha256": hashlib.sha256(value.encode()).hexdigest()}


def unseal(entry: dict, vault_key: str) -> str:
    if entry.get("mode") != "encrypted":
        raise ValueError("entry is hash-only and irreversible (no vault key was configured)")
    if not vault_key:
        raise ValueError("a vault key is required to restore redacted values")
    return decrypt(entry["ciphertext"], vault_key)
