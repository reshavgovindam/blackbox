import time
from threading import Lock


class RateLimiter:
    """Bounded in-process fixed-window limiter, not distributed enforcement."""

    def __init__(self, max_keys: int = 4096):
        self.max_keys = max_keys
        self._windows: dict[str, tuple[float, int]] = {}
        self._lock = Lock()

    def allow(self, key: str, limit: int, seconds: int = 60) -> bool:
        now = time.monotonic()
        with self._lock:
            entry = self._windows.get(key)
            if entry is not None and now < entry[0]:
                if entry[1] >= limit:
                    return False
                self._windows[key] = (entry[0], entry[1] + 1)
                return True

            if len(self._windows) >= self.max_keys:
                self._windows = {
                    k: v for k, v in self._windows.items() if v[0] > now
                }
                if len(self._windows) >= self.max_keys:
                    return False

            self._windows[key] = (now + seconds, 1)
            return True

    def clear(self) -> None:
        with self._lock:
            self._windows.clear()


auth_limiter = RateLimiter()
agent_limiter = RateLimiter()
