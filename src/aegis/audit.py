"""Tamper-evident, hash-chained audit log (SQLite).

Each entry links to the previous entry's SHA-256 hash and is HMAC-signed.
Altering or deleting any historical entry breaks the chain and is detected
by verify(). Raw sensitive values are never stored — only hashes, redacted
text, finding types and the governance decision.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import sqlite3
import threading
import time
import uuid

GENESIS = "0" * 64


def _canonical(payload: dict) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


class AuditLog:
    def __init__(self, db_path: str, signing_secret: str):
        self.db_path = db_path
        self.secret = signing_secret.encode()
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock, self._conn:
            self._conn.execute(
                """CREATE TABLE IF NOT EXISTS audit (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    entry_id TEXT, ts REAL, event TEXT, payload TEXT,
                    prev_hash TEXT, entry_hash TEXT, signature TEXT)"""
            )

    def _last_hash(self) -> str:
        row = self._conn.execute(
            "SELECT entry_hash FROM audit ORDER BY seq DESC LIMIT 1").fetchone()
        return row["entry_hash"] if row else GENESIS

    def append(self, event: str, payload: dict) -> dict:
        with self._lock:
            entry = {
                "entry_id": uuid.uuid4().hex,
                "ts": time.time(),
                "event": event,
                "payload": payload,
                "prev_hash": self._last_hash(),
            }
            entry["entry_hash"] = hashlib.sha256(_canonical(entry).encode()).hexdigest()
            entry["signature"] = hmac.new(
                self.secret, entry["entry_hash"].encode(), hashlib.sha256).hexdigest()
            with self._conn:
                self._conn.execute(
                    "INSERT INTO audit (entry_id, ts, event, payload, prev_hash, entry_hash, signature)"
                    " VALUES (?,?,?,?,?,?,?)",
                    (entry["entry_id"], entry["ts"], event, _canonical(payload),
                     entry["prev_hash"], entry["entry_hash"], entry["signature"]))
            return entry

    def list(self, limit: int = 50) -> list[dict]:
        rows = self._conn.execute(
            "SELECT * FROM audit ORDER BY seq DESC LIMIT ?", (limit,)).fetchall()
        return [
            {"seq": r["seq"], "entry_id": r["entry_id"], "ts": r["ts"], "event": r["event"],
             "payload": json.loads(r["payload"]), "prev_hash": r["prev_hash"],
             "entry_hash": r["entry_hash"], "signature": r["signature"]}
            for r in rows
        ]

    def verify(self) -> dict:
        rows = self._conn.execute("SELECT * FROM audit ORDER BY seq ASC").fetchall()
        prev = GENESIS
        for r in rows:
            entry = {"entry_id": r["entry_id"], "ts": r["ts"], "event": r["event"],
                     "payload": json.loads(r["payload"]), "prev_hash": r["prev_hash"]}
            expected_hash = hashlib.sha256(_canonical(entry).encode()).hexdigest()
            expected_sig = hmac.new(
                self.secret, r["entry_hash"].encode(), hashlib.sha256).hexdigest()
            if r["prev_hash"] != prev or expected_hash != r["entry_hash"] \
                    or not hmac.compare_digest(expected_sig, r["signature"]):
                return {"valid": False, "entries": len(rows), "broken_at_seq": r["seq"]}
            prev = r["entry_hash"]
        return {"valid": True, "entries": len(rows), "broken_at_seq": None}

    def sign_verdict(self, verdict: dict) -> str:
        return hmac.new(self.secret, _canonical(verdict).encode(), hashlib.sha256).hexdigest()
