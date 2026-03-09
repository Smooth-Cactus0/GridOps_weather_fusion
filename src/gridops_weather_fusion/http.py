from __future__ import annotations

import time
from dataclasses import dataclass

import requests


@dataclass(frozen=True)
class RetrySettings:
    max_retries: int
    backoff_seconds: float
    timeout_seconds: int


class HttpClient:
    def __init__(self, retry: RetrySettings):
        self.retry = retry
        self.session = requests.Session()

    def get_json(self, url: str, params: dict[str, object]) -> dict:
        last_error: Exception | None = None
        for attempt in range(1, self.retry.max_retries + 1):
            try:
                response = self.session.get(url, params=params, timeout=self.retry.timeout_seconds)
                response.raise_for_status()
                return response.json()
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                if attempt == self.retry.max_retries:
                    break
                time.sleep(self.retry.backoff_seconds * attempt)

        raise RuntimeError(f"Request failed after {self.retry.max_retries} attempts: {url}") from last_error
