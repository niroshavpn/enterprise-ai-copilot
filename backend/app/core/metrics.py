import threading
from collections import defaultdict


class Metrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.requests = 0
        self.errors = 0
        self.latencies_ms: list[float] = []
        self.tool_calls: dict[str, int] = defaultdict(int)

    def record_request(self, latency_ms: float, is_error: bool) -> None:
        with self._lock:
            self.requests += 1
            self.errors += int(is_error)
            self.latencies_ms.append(latency_ms)
            self.latencies_ms = self.latencies_ms[-1000:]

    def record_tool(self, name: str) -> None:
        with self._lock:
            self.tool_calls[name] += 1

    def snapshot(self) -> dict:
        with self._lock:
            lat = sorted(self.latencies_ms)
            p50 = lat[len(lat) // 2] if lat else 0.0
            p95 = lat[int(len(lat) * 0.95) - 1] if len(lat) >= 20 else (lat[-1] if lat else 0.0)
            return {
                "requests": self.requests,
                "errors": self.errors,
                "error_rate": round(self.errors / self.requests, 3) if self.requests else 0.0,
                "latency_ms_p50": round(p50, 1),
                "latency_ms_p95": round(p95, 1),
                "tool_calls": dict(self.tool_calls),
            }


metrics = Metrics()
