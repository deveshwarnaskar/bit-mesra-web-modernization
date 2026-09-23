"""Typed models, configurations, and structured errors for HTTP fetching (CRAWL-009).

Defines immutable configuration with mandatory safety boundary validation,
result containers with safe header filtering, and structured exceptions.
Pure models with zero live networking.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING

from bit_crawler.robots.parser import DEFAULT_USER_AGENT
from bit_crawler.scope.policy import ALLOWED_HOST

if TYPE_CHECKING:
    from bit_crawler.robots.models import RobotsDecision
    from bit_crawler.scope.models import ScopeDecision

DEFAULT_ALLOWED_HOST: str = ALLOWED_HOST
DEFAULT_REQUESTS_PER_SECOND: float = 0.5
DEFAULT_TIMEOUT_SECONDS: float = 20.0
DEFAULT_MAX_RETRIES: int = 2
DEFAULT_CONCURRENCY: int = 1

SAFE_RESPONSE_HEADERS: frozenset[str] = frozenset(
    {
        "content-type",
        "content-length",
        "location",
        "retry-after",
        "etag",
        "last-modified",
    }
)


@dataclass(frozen=True)
class FetchConfig:
    """Immutable configuration governing HTTP fetching safety boundaries.

    All defaults strictly adhere to project safety constraints.
    Live networking is disabled by default and can ONLY be enabled
    by explicit caller argument (no environment variable override).
    Configuration cannot broaden or weaken approved safety limits.
    """

    live_network_enabled: bool = False
    allowed_host: str = DEFAULT_ALLOWED_HOST
    follow_subdomains: bool = False
    requests_per_second: float = DEFAULT_REQUESTS_PER_SECOND
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
    max_retries: int = DEFAULT_MAX_RETRIES
    user_agent: str = DEFAULT_USER_AGENT

    def __post_init__(self) -> None:
        if self.allowed_host != DEFAULT_ALLOWED_HOST:
            raise ValueError(
                f"allowed_host cannot differ from '{DEFAULT_ALLOWED_HOST}', "
                f"got '{self.allowed_host}'"
            )
        if self.follow_subdomains is not False:
            raise ValueError("follow_subdomains must be False")
        if not (0 < self.requests_per_second <= 0.5):
            raise ValueError(
                f"requests_per_second must satisfy 0 < rps <= 0.5, "
                f"got {self.requests_per_second}"
            )
        if not (0 < self.timeout_seconds <= 20.0):
            raise ValueError(
                f"timeout_seconds must satisfy 0 < timeout <= 20.0, "
                f"got {self.timeout_seconds}"
            )
        if not (0 <= self.max_retries <= 2):
            raise ValueError(
                f"max_retries must satisfy 0 <= retries <= 2, got {self.max_retries}"
            )
        if self.user_agent != DEFAULT_USER_AGENT:
            raise ValueError(
                f"user_agent cannot differ from '{DEFAULT_USER_AGENT}', "
                f"got '{self.user_agent}'"
            )


class CaseInsensitiveMapping(Mapping[str, str]):
    """Immutable case-insensitive mapping for HTTP response headers."""

    def __init__(
        self,
        data: Mapping[str, str] | None = None,
    ) -> None:
        self._store: dict[str, tuple[str, str]] = {}
        if data is not None:
            for k, v in data.items():
                self._store[k.lower()] = (k, v)

    def __getitem__(self, key: str) -> str:
        low = key.lower()
        if low not in self._store:
            raise KeyError(key)
        return self._store[low][1]

    def __len__(self) -> int:
        return len(self._store)

    def __iter__(self) -> Iterator[str]:
        return (k for k, _ in self._store.values())

    def __contains__(self, key: object) -> bool:
        if isinstance(key, str):
            return key.lower() in self._store
        return False

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Mapping):
            return NotImplemented
        if len(self) != len(other):
            return False
        for k, v in other.items():
            if not isinstance(k, str) or k.lower() not in self._store:
                return False
            if self._store[k.lower()][1] != v:
                return False
        return True

    def get(self, key: str, default: str | None = None) -> str | None:
        low = key.lower()
        if low in self._store:
            return self._store[low][1]
        return default

    def __repr__(self) -> str:
        items_dict = {k: v for k, v in self._store.values()}
        return f"CaseInsensitiveMapping({items_dict!r})"


@dataclass(frozen=True)
class FetchResult:
    """Immutable result of an executed HTTP fetch.

    Preserves safe response metadata for subsequent processing
    and snapshot persistence (CRAWL-010). Sensitive headers such as
    Set-Cookie and auth tokens are stripped via SAFE_RESPONSE_HEADERS.
    """

    requested_url: str
    normalized_url: str
    method: str
    status_code: int
    response_url: str
    headers: CaseInsensitiveMapping
    body: bytes
    attempt_count: int


class FetcherError(Exception):
    """Base exception for all crawler fetcher errors."""


class LiveNetworkDisabledError(FetcherError):
    """Raised when an HTTP fetch is attempted while live networking is disabled."""


class MethodNotAllowedError(FetcherError):
    """Raised when an unsupported HTTP method is requested (only GET/HEAD allowed)."""


class ScopeBlockedError(FetcherError):
    """Raised when a URL is rejected by CRAWL-007 scope policy or bootstrap rules.

    Public message is sanitized and never echoes sensitive URL/query contents.
    """

    def __init__(
        self,
        message: str = "URL blocked by scope policy.",
        *,
        decision: ScopeDecision | None = None,
    ) -> None:
        super().__init__(message)
        self.decision = decision


class RobotsBlockedError(FetcherError):
    """Raised when a URL is rejected or uncertain under CRAWL-008 robots policy.

    Public message is sanitized and never echoes target path or query data.
    """

    def __init__(
        self,
        message: str = "Target disallowed by robots policy.",
        *,
        decision: RobotsDecision | None = None,
    ) -> None:
        super().__init__(message)
        self.decision = decision


class TransportFailureError(FetcherError):
    """Raised when an HTTP transport failure persists after all retry attempts.

    Stores strictly sanitized attributes (attempts and reason class name).
    Public message never echoes target URL, query data, or raw exception text.
    """

    def __init__(
        self,
        message: str,
        *,
        attempts: int,
        reason: str,
    ) -> None:
        super().__init__(message)
        self.attempts = attempts
        self.reason = reason


__all__ = [
    "DEFAULT_ALLOWED_HOST",
    "DEFAULT_CONCURRENCY",
    "DEFAULT_MAX_RETRIES",
    "DEFAULT_REQUESTS_PER_SECOND",
    "DEFAULT_TIMEOUT_SECONDS",
    "SAFE_RESPONSE_HEADERS",
    "CaseInsensitiveMapping",
    "FetchConfig",
    "FetchResult",
    "FetcherError",
    "LiveNetworkDisabledError",
    "MethodNotAllowedError",
    "RobotsBlockedError",
    "ScopeBlockedError",
    "TransportFailureError",
]
