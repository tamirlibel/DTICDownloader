"""Rate limiter for polite web scraping."""

import logging
import time
from functools import wraps

import requests

logger = logging.getLogger(__name__)


class Throttle:
    """Rate limiter with exponential backoff on errors."""

    def __init__(self, delay: float = 1.5, max_retries: int = 3, backoff: float = 2.0):
        self.delay = delay
        self.max_retries = max_retries
        self.backoff = backoff
        self._last_request_time = 0.0
        self._request_count = 0

    def wait(self):
        """Wait the configured delay since the last request."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self.delay:
            time.sleep(self.delay - elapsed)
        self._last_request_time = time.time()
        self._request_count += 1

    @property
    def request_count(self) -> int:
        return self._request_count


class ThrottledSession:
    """A requests.Session wrapper with built-in rate limiting and retries."""

    def __init__(
        self,
        delay: float = 1.5,
        max_retries: int = 3,
        backoff: float = 2.0,
        user_agent: str = "DTICThesisCollector/1.0",
        timeout: int = 30,
    ):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": user_agent})
        self.throttle = Throttle(delay, max_retries, backoff)
        self.timeout = timeout

    def get(self, url: str, **kwargs) -> requests.Response:
        """GET request with throttling and retry logic."""
        kwargs.setdefault("timeout", self.timeout)
        last_error = None

        for attempt in range(self.throttle.max_retries + 1):
            self.throttle.wait()
            try:
                response = self.session.get(url, **kwargs)
                if response.status_code == 429 or response.status_code >= 500:
                    wait_time = self.throttle.delay * (self.throttle.backoff ** attempt)
                    logger.warning(
                        "HTTP %d for %s — retrying in %.1fs (attempt %d/%d)",
                        response.status_code,
                        url,
                        wait_time,
                        attempt + 1,
                        self.throttle.max_retries,
                    )
                    time.sleep(wait_time)
                    continue
                response.raise_for_status()
                return response
            except requests.RequestException as e:
                last_error = e
                if attempt < self.throttle.max_retries:
                    wait_time = self.throttle.delay * (self.throttle.backoff ** attempt)
                    logger.warning(
                        "Request error for %s: %s — retrying in %.1fs",
                        url,
                        e,
                        wait_time,
                    )
                    time.sleep(wait_time)

        raise last_error or requests.RequestException(f"Failed to fetch {url}")

    def close(self):
        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
