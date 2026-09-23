"""Safe, controlled HTTP transport implementation for the crawler (CRAWL-009).

Enforces strict safety boundaries:
- Outbound networking disabled by default (explicit live flag required).
- Content fetches gated by CRAWL-007 scope policy and CRAWL-008 robots policy.
- Narrow bootstrap path strictly restricted to '/robots.txt' on bitmesra.ac.in.
- GET and HEAD methods only.
- Redirects disabled (follow_redirects=False).
- Cookies disabled; no persistent cookie jar; Set-Cookie stripped from results.
- Authentication disabled (auth=None, trust_env=False).
- Serialized execution (concurrency 1) and deterministic rate limiting.
- Configurable timeouts and retries on transient transport failures.
- Zero database interactions or disk writes.
"""

from __future__ import annotations

import threading
import time
import urllib.parse
from collections.abc import Callable

import httpx

from bit_crawler.http.models import (
    DEFAULT_REQUESTS_PER_SECOND,
    SAFE_RESPONSE_HEADERS,
    CaseInsensitiveMapping,
    FetchConfig,
    FetchResult,
    LiveNetworkDisabledError,
    MethodNotAllowedError,
    RobotsBlockedError,
    ScopeBlockedError,
    TransportFailureError,
)
from bit_crawler.normalization.url import normalize_url
from bit_crawler.registry.enums import UrlClassification
from bit_crawler.robots.models import RobotsAction, RobotsDecision
from bit_crawler.robots.policy import is_path_allowed
from bit_crawler.scope.models import HostScope, ScopeAction
from bit_crawler.scope.policy import ALLOWED_HOST, evaluate_scope

ALLOWED_METHODS = frozenset({"GET", "HEAD"})


class RateLimiter:
    """Thread-safe, deterministic rate limiter with injectable clock and sleep."""

    def __init__(
        self,
        requests_per_second: float = DEFAULT_REQUESTS_PER_SECOND,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.requests_per_second = requests_per_second
        self._clock = clock
        self._sleep_fn = sleep_fn
        self._last_request_time: float | None = None
        self._lock = threading.Lock()

    def acquire(self) -> float:
        """Enforce spacing before outbound request. Returns slept duration."""
        with self._lock:
            if self.requests_per_second <= 0:
                return 0.0
            min_interval = 1.0 / self.requests_per_second
            now = self._clock()
            slept = 0.0
            if self._last_request_time is not None:
                elapsed = now - self._last_request_time
                if elapsed < min_interval:
                    slept = min_interval - elapsed
                    self._sleep_fn(slept)
            self._last_request_time = self._clock()
            return slept


class SafeFetcher:
    """Controlled, safe HTTP fetcher enforcing all project safety defaults."""

    def __init__(
        self,
        config: FetchConfig | None = None,
        *,
        transport: httpx.BaseTransport | None = None,
        clock: Callable[[], float] = time.monotonic,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.config = config if config is not None else FetchConfig()

        is_mock = isinstance(transport, httpx.MockTransport)
        has_custom_clock = clock is not time.monotonic
        has_custom_sleep = sleep_fn is not time.sleep

        if not is_mock and (has_custom_clock or has_custom_sleep):
            raise ValueError(
                "Custom clock/sleep only permitted with httpx.MockTransport."
            )

        self._transport = transport
        self._clock = clock
        self._sleep_fn = sleep_fn
        self._lock = threading.Lock()
        self._rate_limiter = RateLimiter(
            requests_per_second=self.config.requests_per_second,
            clock=clock,
            sleep_fn=sleep_fn,
        )

    def fetch(
        self,
        url: str,
        *,
        method: str = "GET",
        robots_decision: RobotsDecision,
    ) -> FetchResult:
        """Fetch content for a public in-scope URL.

        Requires:
        - HTTP method must be GET or HEAD.
        - Live networking enabled on config.
        - URL must normalize and pass CRAWL-007 scope policy as an allowed PAGE.
        - Caller must provide a RobotsDecision permitting the target path.
        """
        # 1. Method policy check
        method_upper = method.strip().upper()
        if method_upper not in ALLOWED_METHODS:
            raise MethodNotAllowedError(
                f"Method '{method}' not permitted. Only GET and HEAD allowed."
            )

        # 2. Live network check BEFORE any transport invocation
        if not self.config.live_network_enabled:
            raise LiveNetworkDisabledError(
                "Outbound network activity is disabled by default. "
                "Set live_network_enabled=True explicitly."
            )

        # 3. URL Normalization
        norm = normalize_url(url)
        if norm.normalized_url is None:
            raise ScopeBlockedError("Malformed URL blocked by scope policy.")

        # 4. Scope policy gate
        scope_decision = evaluate_scope(url, normalization_result=norm)
        if (
            scope_decision.host_scope != HostScope.ALLOWED
            or scope_decision.classification != UrlClassification.PAGE
            or scope_decision.action != ScopeAction.FETCH_CANDIDATE
        ):
            raise ScopeBlockedError(
                "URL blocked by scope policy.",
                decision=scope_decision,
            )

        # 5. Robots policy gate
        if robots_decision is None or not isinstance(robots_decision, RobotsDecision):
            raise RobotsBlockedError(
                "A valid RobotsDecision is required for content fetching."
            )

        if robots_decision.action in (
            RobotsAction.REVIEW,
            RobotsAction.STOP_HOST_REVIEW,
            RobotsAction.BACK_OFF,
        ):
            raise RobotsBlockedError(
                f"Robots policy action '{robots_decision.action}' disallows crawling.",
                decision=robots_decision,
            )

        target_url = norm.normalized_url
        split = urllib.parse.urlsplit(target_url)
        target_path = split.path or "/"
        if split.query:
            target_path = f"{target_path}?{split.query}"

        if not is_path_allowed(
            robots_decision, target_path, user_agent=self.config.user_agent
        ):
            raise RobotsBlockedError(
                "Target disallowed by robots policy.",
                decision=robots_decision,
            )

        # 6. Transport execution
        return self._execute_request(
            raw_url=url,
            target_url=target_url,
            method=method_upper,
        )

    def fetch_robots(self, url: str) -> FetchResult:
        """Fetch robots.txt for the allowed host before a RobotsDecision exists.

        Bootstrap exception strictly limited to:
        - Exact allowed host (bitmesra.ac.in).
        - Exact path '/robots.txt'.
        - GET method only.
        - No query parameters, no subdomains, no external hosts.
        """
        # 1. Live network check
        if not self.config.live_network_enabled:
            raise LiveNetworkDisabledError(
                "Outbound network activity is disabled by default. "
                "Set live_network_enabled=True explicitly."
            )

        # 2. URL Normalization
        norm = normalize_url(url)
        if norm.normalized_url is None:
            raise ScopeBlockedError("Malformed robots URL blocked by scope policy.")

        target_url = norm.normalized_url
        split = urllib.parse.urlsplit(target_url)

        # 3. Host boundary check (architectural constant bitmesra.ac.in)
        if split.hostname != ALLOWED_HOST:
            raise ScopeBlockedError(
                f"Robots bootstrap only permitted for allowed host '{ALLOWED_HOST}'."
            )

        # 4. Scheme check
        if split.scheme not in ("http", "https"):
            raise ScopeBlockedError("Robots bootstrap requires http or https scheme.")

        # 5. Path check (exact /robots.txt)
        if split.path != "/robots.txt":
            raise ScopeBlockedError("Robots bootstrap path must be '/robots.txt'.")

        # 6. Query check (no query allowed)
        if split.query:
            raise ScopeBlockedError("Robots bootstrap query parameters not permitted.")

        # 7. Transport execution with GET
        return self._execute_request(
            raw_url=url,
            target_url=target_url,
            method="GET",
        )

    def _execute_request(
        self,
        *,
        raw_url: str,
        target_url: str,
        method: str,
    ) -> FetchResult:
        """Execute request under serialized lock, rate limiting, and retry handling."""
        with self._lock:
            max_attempts = 1 + max(0, self.config.max_retries)
            last_exc: Exception | None = None

            for attempt in range(1, max_attempts + 1):
                self._rate_limiter.acquire()

                try:
                    with httpx.Client(
                        transport=self._transport,
                        timeout=httpx.Timeout(self.config.timeout_seconds),
                        follow_redirects=False,
                        trust_env=False,
                    ) as client:
                        request = client.build_request(
                            method=method,
                            url=target_url,
                            headers={
                                "User-Agent": self.config.user_agent,
                                "Accept": "*/*",
                            },
                        )
                        response = client.send(request)
                        body_bytes = response.content if method != "HEAD" else b""
                        safe_headers = {
                            k: v
                            for k, v in response.headers.items()
                            if k.lower() in SAFE_RESPONSE_HEADERS
                        }
                        return FetchResult(
                            requested_url=raw_url,
                            normalized_url=target_url,
                            method=method,
                            status_code=response.status_code,
                            response_url=str(response.url),
                            headers=CaseInsensitiveMapping(safe_headers),
                            body=body_bytes,
                            attempt_count=attempt,
                        )
                except httpx.TransportError as exc:
                    last_exc = exc
                    if attempt < max_attempts:
                        continue
                    reason = exc.__class__.__name__
                    raise TransportFailureError(
                        f"HTTP transport failed after {attempt} attempts: {reason}",
                        attempts=attempt,
                        reason=reason,
                    ) from exc
                except Exception as exc:
                    reason = exc.__class__.__name__
                    raise TransportFailureError(
                        f"HTTP transport failed after {attempt} attempts: {reason}",
                        attempts=attempt,
                        reason=reason,
                    ) from exc

            reason = last_exc.__class__.__name__ if last_exc else "unknown"
            raise TransportFailureError(
                f"HTTP transport failed after {max_attempts} attempts: {reason}",
                attempts=max_attempts,
                reason=reason,
            )


__all__ = [
    "RateLimiter",
    "SafeFetcher",
]
