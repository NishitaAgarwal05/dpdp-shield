from collections import deque
from math import ceil
from threading import Lock
from time import monotonic


class SlidingWindowRateLimiter:
    def __init__(self, limit: int, window_seconds: float) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self._requests: deque[float] = deque()
        self._lock = Lock()

    def check_request(self) -> int | None:
        with self._lock:
            now = monotonic()
            cutoff = now - self.window_seconds
            while self._requests and self._requests[0] <= cutoff:
                self._requests.popleft()

            if len(self._requests) >= self.limit:
                return max(1, ceil(self.window_seconds - (now - self._requests[0])))

            self._requests.append(now)
            return None
