"""In-memory metrics: counts, decisions, latency. No external service needed."""
from __future__ import annotations

import threading
import time
from collections import Counter


class Metrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.started_at = time.time()
        self.requests: Counter = Counter()
        self.decisions: Counter = Counter()
        self.findings_by_type: Counter = Counter()
        self._latencies_ms: list[float] = []

    def record(self, endpoint: str, decision: str | None, finding_types: list[str],
               latency_ms: float) -> None:
        with self._lock:
            self.requests[endpoint] += 1
            if decision:
                self.decisions[decision] += 1
            self.findings_by_type.update(finding_types)
            self._latencies_ms.append(latency_ms)
            self._latencies_ms = self._latencies_ms[-1000:]

    def snapshot(self) -> dict:
        with self._lock:
            total = sum(self.decisions.values())
            lat = sorted(self._latencies_ms)
            p95 = lat[int(len(lat) * 0.95) - 1] if len(lat) >= 20 else (lat[-1] if lat else 0.0)
            return {
                "uptime_seconds": round(time.time() - self.started_at, 1),
                "requests": dict(self.requests),
                "decisions": dict(self.decisions),
                "block_rate": round(self.decisions.get("block", 0) / total, 4) if total else 0.0,
                "findings_by_type": dict(self.findings_by_type),
                "latency_ms_avg": round(sum(lat) / len(lat), 2) if lat else 0.0,
                "latency_ms_p95": round(p95, 2),
            }
