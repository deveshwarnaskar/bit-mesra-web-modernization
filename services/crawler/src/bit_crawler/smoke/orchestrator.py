"""Controlled live smoke crawl orchestrator (CRAWL-016).

Integrates SafeFetcher, robots policy, scope policy, SQLite registry,
scheduler state machine, snapshot store, HTML link extractor, link graph
persistence, URL classification, and discovery reports into a single
bounded, safe workflow.
"""

from __future__ import annotations

import logging
import sqlite3
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import TextIO
from urllib.parse import urljoin, urlsplit

from bit_crawler.classification.classifier import classify_url
from bit_crawler.db.connection import connect_database
from bit_crawler.db.migrations import migrate
from bit_crawler.http.fetcher import SafeFetcher
from bit_crawler.http.models import (
    FetchConfig,
    FetchResult,
    LiveNetworkDisabledError,
    RobotsBlockedError,
    ScopeBlockedError,
    TransportFailureError,
)
from bit_crawler.link_graph.repository import LinkGraphRepository
from bit_crawler.links.extractor import extract_links
from bit_crawler.normalization.url import normalize_url
from bit_crawler.registry.enums import (
    CrawlState,
    DiscoverySourceType,
    UrlClassification,
)
from bit_crawler.registry.repository import RegistryRepository
from bit_crawler.reports.generator import DiscoveryReportGenerator
from bit_crawler.robots.models import RobotsAction, RobotsDecision
from bit_crawler.robots.policy import (
    evaluate_robots_failure,
    evaluate_robots_response,
)
from bit_crawler.scheduler.scheduler import CrawlScheduler
from bit_crawler.scope.policy import ALLOWED_HOST
from bit_crawler.smoke.banner import format_safety_banner
from bit_crawler.smoke.models import SmokeConfig, SmokeRunSummary
from bit_crawler.smoke.repository import SmokeObservationRepository
from bit_crawler.snapshots.store import SnapshotStore

logger = logging.getLogger(__name__)

SUPPORTED_HTML_MEDIA_TYPES = frozenset({"text/html", "application/xhtml+xml"})


class SmokeOrchestrator:
    """Orchestrates a bounded, controlled live smoke crawl."""

    def __init__(
        self,
        config: SmokeConfig,
        *,
        fetcher: SafeFetcher | None = None,
        clock: Callable[[], datetime] | None = None,
        stdout: TextIO | None = None,
        stderr: TextIO | None = None,
    ) -> None:
        self.config = config
        self._custom_fetcher = fetcher
        self._clock = clock if clock is not None else (lambda: datetime.now(UTC))
        self._stdout = stdout if stdout is not None else sys.stdout
        self._stderr = stderr if stderr is not None else sys.stderr

    def print_safety_banner(self) -> None:
        """Print the deterministic safety configuration block."""
        banner = format_safety_banner(
            live_enabled=self.config.live,
            max_urls=self.config.max_urls,
        )
        self._stdout.write(banner)
        self._stdout.flush()

    def run(self) -> SmokeRunSummary:
        """Execute the bounded smoke crawl workflow."""
        # 1. Print safety banner before any outbound request or initialization
        self.print_safety_banner()

        # 2. Enforce explicit --live flag before network construction
        if not self.config.live:
            err_msg = (
                "Error: Live network activity is disabled by default. "
                "Explicit --live flag is required to perform smoke crawl.\n"
            )
            self._stderr.write(err_msg)
            self._stderr.flush()
            raise LiveNetworkDisabledError(
                "Explicit --live flag is required to perform smoke crawl."
            )

        # 3. Construct or reuse SafeFetcher
        if self._custom_fetcher is not None:
            fetcher = self._custom_fetcher
        else:
            fetcher = SafeFetcher(
                FetchConfig(
                    live_network_enabled=True,
                    allowed_host=ALLOWED_HOST,
                )
            )

        # 4. Migrate and connect database
        migrate(self.config.db_path)
        connection = connect_database(self.config.db_path)

        try:
            return self._execute_crawl(connection, fetcher)
        finally:
            connection.close()

    def _execute_crawl(
        self,
        connection: sqlite3.Connection,
        fetcher: SafeFetcher,
    ) -> SmokeRunSummary:
        # Initialize repositories and stores
        registry = RegistryRepository(connection)
        scheduler = CrawlScheduler(connection)
        link_graph = LinkGraphRepository(connection)
        observations = SmokeObservationRepository(connection)
        snapshot_store = SnapshotStore(
            self.config.storage_root,
            run_id=self.config.run_id,
        )

        # 5. Robots bootstrap
        robots_decision = self._bootstrap_robots(fetcher)
        if robots_decision.action not in (
            RobotsAction.PARSE_AND_OBEY,
            RobotsAction.CONTINUE_PUBLIC_ONLY,
        ):
            stop_reason = f"Robots stop condition: {robots_decision.action.value}"
            self._stdout.write(f"Crawl stopped before content: {stop_reason}\n")
            self._stdout.flush()
            return self._build_summary(
                connection,
                content_attempts=0,
                successful_snapshots=0,
                reports_written=None,
                stop_reason=stop_reason,
            )

        # 6. Recover interrupted fetches from prior crashes
        scheduler.recover_interrupted()

        # 7. Seed handling
        now = self._clock()
        fetchable_seeds = 0
        for seed in self.config.seeds:
            norm = normalize_url(seed)
            if norm.normalized_url is None:
                self._stderr.write(f"Warning: Skipping malformed seed: {seed}\n")
                self._stderr.flush()
                continue

            cls_dec = classify_url(seed, normalization_result=norm)
            norm_url = norm.normalized_url
            is_homepage = norm_url in (
                "https://bitmesra.ac.in/",
                "http://bitmesra.ac.in/",
                "https://bitmesra.ac.in",
                "http://bitmesra.ac.in",
            )
            source_type = (
                DiscoverySourceType.HOMEPAGE_MANUAL_SEED
                if is_homepage
                else DiscoverySourceType.MANUAL_REVIEW_SEED
            )

            is_internal_page = (
                cls_dec.classification == UrlClassification.PAGE
                and urlsplit(norm_url).hostname == ALLOWED_HOST
            )
            initial_state = (
                CrawlState.PENDING if is_internal_page else CrawlState.EXCLUDED
            )

            url_rec = registry.register_url(
                raw_url=seed,
                normalized_url=norm_url,
                classification=cls_dec.classification,
                crawl_state=initial_state,
                seen_at=now,
            )
            registry.record_discovery(
                url_id=url_rec.id,
                source_type=source_type,
                discovered_raw_url=seed,
                discovered_at=now,
            )
            if is_internal_page:
                fetchable_seeds += 1

        # 8. Queue ready URLs
        scheduler.queue_ready()

        # 9. Bounded claim and fetch loop
        content_fetch_attempts = 0
        successful_snapshots = 0
        stop_reason = ""

        try:
            while content_fetch_attempts < self.config.max_urls:
                claim = scheduler.claim_next()
                if claim is None:
                    # Newly discovered pages may be added during this invocation.
                    # Queue only PENDING rows here so retryable failures created
                    # in this invocation are deferred until the next invocation.
                    scheduler.queue_pending()
                    claim = scheduler.claim_next()
                    if claim is None:
                        stop_reason = "Queue exhausted"
                        break

                content_fetch_attempts += 1
                now = self._clock()

                try:
                    fetch_result = fetcher.fetch(
                        claim.normalized_url,
                        method="GET",
                        robots_decision=robots_decision,
                    )
                except ScopeBlockedError:
                    observations.update_observation(
                        claim.id,
                        error_code="scope_blocked",
                        error_detail="URL blocked by scope policy",
                    )
                    scheduler.mark_excluded(
                        claim.id,
                        error_code="scope_blocked",
                        error_detail="URL blocked by scope policy",
                    )
                    continue
                except RobotsBlockedError:
                    observations.update_observation(
                        claim.id,
                        error_code="robots_disallowed",
                        error_detail="Target disallowed by robots policy",
                    )
                    scheduler.mark_excluded(
                        claim.id,
                        error_code="robots_disallowed",
                        error_detail="Target disallowed by robots policy",
                    )
                    continue
                except TransportFailureError as exc:
                    observations.update_observation(
                        claim.id,
                        error_code="transport_failure",
                        error_detail=exc.reason,
                    )
                    scheduler.mark_retryable(
                        claim.id,
                        error_code="transport_failure",
                        error_detail=exc.reason,
                    )
                    continue
                except Exception as exc:
                    observations.update_observation(
                        claim.id,
                        error_code="unexpected_error",
                        error_detail=exc.__class__.__name__,
                    )
                    scheduler.mark_retryable(
                        claim.id,
                        error_code="unexpected_error",
                        error_detail=exc.__class__.__name__,
                    )
                    raise

                # Process HTTP response
                status = fetch_result.status_code
                content_type_raw = fetch_result.headers.get("content-type")
                observations.update_observation(
                    claim.id,
                    http_status=status,
                    content_type=content_type_raw,
                    final_url=fetch_result.response_url,
                )

                if 200 <= status <= 299:
                    primary_media = (
                        content_type_raw.split(";")[0].strip().lower()
                        if content_type_raw
                        else ""
                    )
                    if primary_media in SUPPORTED_HTML_MEDIA_TYPES:
                        if len(fetch_result.body) == 0:
                            observations.update_observation(
                                claim.id,
                                error_code="empty_response_body",
                                error_detail="Empty HTML response body",
                            )
                            scheduler.mark_review_required(
                                claim.id,
                                error_code="empty_response_body",
                                error_detail="Empty HTML response body",
                            )
                        else:
                            # Successful HTML page
                            store_record = snapshot_store.store(
                                fetch_result,
                                fetched_at=now,
                                run_id=self.config.run_id,
                            )
                            observations.update_observation(
                                claim.id,
                                content_hash=store_record.sha256,
                            )
                            scheduler.mark_fetched(claim.id, fetched_at=now)
                            successful_snapshots += 1

                            # Extract and persist links
                            self._process_html_links(
                                source_url_id=claim.id,
                                fetch_result=fetch_result,
                                registry=registry,
                                link_graph=link_graph,
                                scheduler=scheduler,
                                observation_time=now,
                            )
                    else:
                        # Non-HTML response on a page candidate URL
                        observations.update_observation(
                            claim.id,
                            error_code="unexpected_content_type",
                            error_detail=f"Expected HTML, got {content_type_raw}",
                        )
                        scheduler.mark_review_required(
                            claim.id,
                            error_code="unexpected_content_type",
                            error_detail=f"Expected HTML, got {content_type_raw}",
                        )
                elif 300 <= status <= 399:
                    # Redirect outcome: do not auto-follow
                    observations.update_observation(
                        claim.id,
                        error_code="http_redirect",
                        error_detail=f"HTTP redirect {status}",
                    )
                    scheduler.mark_review_required(
                        claim.id,
                        error_code="http_redirect",
                        error_detail=f"HTTP redirect {status}",
                    )
                    location = fetch_result.headers.get("location")
                    if location:
                        self._process_redirect_location(
                            source_url_id=claim.id,
                            source_fetch_result=fetch_result,
                            location_raw=location,
                            registry=registry,
                            observation_time=now,
                        )
                elif status in (401, 403):
                    # Access denied -> host stop
                    observations.update_observation(
                        claim.id,
                        error_code="access_denied",
                        error_detail=f"HTTP {status}",
                    )
                    scheduler.mark_review_required(
                        claim.id,
                        error_code="access_denied",
                        error_detail=f"HTTP {status}",
                    )
                    stop_reason = f"Access denied (HTTP {status})"
                    break
                elif status == 429:
                    # Rate limited -> host backoff stop
                    observations.update_observation(
                        claim.id,
                        error_code="rate_limited",
                        error_detail="HTTP 429",
                    )
                    scheduler.mark_review_required(
                        claim.id,
                        error_code="rate_limited",
                        error_detail="HTTP 429",
                    )
                    stop_reason = "Rate limited (HTTP 429)"
                    break
                elif 400 <= status <= 499:
                    # Other 4xx -> terminal client failure
                    observations.update_observation(
                        claim.id,
                        error_code="http_client_error",
                        error_detail=f"HTTP {status}",
                    )
                    scheduler.mark_failed_terminal(
                        claim.id,
                        error_code="http_client_error",
                        error_detail=f"HTTP {status}",
                    )
                elif 500 <= status <= 599:
                    # 5xx -> retryable server error
                    observations.update_observation(
                        claim.id,
                        error_code="http_server_error",
                        error_detail=f"HTTP {status}",
                    )
                    scheduler.mark_retryable(
                        claim.id,
                        error_code="http_server_error",
                        error_detail=f"HTTP {status}",
                    )
                else:
                    observations.update_observation(
                        claim.id,
                        error_code="unexpected_http_status",
                        error_detail=f"HTTP {status}",
                    )
                    scheduler.mark_review_required(
                        claim.id,
                        error_code="unexpected_http_status",
                        error_detail=f"HTTP {status}",
                    )

            if not stop_reason and content_fetch_attempts >= self.config.max_urls:
                stop_reason = f"Reached max_urls limit ({self.config.max_urls})"

        except KeyboardInterrupt:
            self._stdout.write(
                "\nCrawl interrupted. Current durable state will be recovered on "
                "the next invocation using the same --db and --run-id.\n"
            )
            self._stdout.flush()
            raise

        # 10. Generate discovery reports if requested
        reports_written = None
        if self.config.reports_dir is not None:
            report_gen = DiscoveryReportGenerator(connection)
            report_gen.write_reports(self.config.reports_dir)
            reports_written = self.config.reports_dir

        summary = self._build_summary(
            connection,
            content_attempts=content_fetch_attempts,
            successful_snapshots=successful_snapshots,
            reports_written=reports_written,
            stop_reason=stop_reason,
        )

        self._print_summary(summary)
        return summary

    def _bootstrap_robots(self, fetcher: SafeFetcher) -> RobotsDecision:
        robots_url = f"https://{ALLOWED_HOST}/robots.txt"
        try:
            result = fetcher.fetch_robots(robots_url)
            retry_after = result.headers.get("retry-after")
            return evaluate_robots_response(
                result.status_code,
                result.body,
                retry_after=retry_after,
            )
        except TransportFailureError as exc:
            return evaluate_robots_failure(reason=exc.reason)
        except ScopeBlockedError:
            return evaluate_robots_failure(reason="scope_blocked")
        except Exception as exc:
            return evaluate_robots_failure(reason=exc.__class__.__name__)

    def _process_html_links(
        self,
        *,
        source_url_id: int,
        fetch_result: FetchResult,
        registry: RegistryRepository,
        link_graph: LinkGraphRepository,
        scheduler: CrawlScheduler,
        observation_time: datetime,
    ) -> None:
        source_url = fetch_result.response_url or fetch_result.normalized_url
        links = extract_links(fetch_result.body, source_url=source_url)

        for link in links:
            dest = link.resolved_destination
            dest_parts = urlsplit(dest)
            dest_scheme = dest_parts.scheme.lower()
            raw_host = (dest_parts.hostname or "").lower()
            is_internal = raw_host in {ALLOWED_HOST, f"www.{ALLOWED_HOST}"}

            if dest_scheme not in ("http", "https"):
                # Non-web hrefs (mailto:, tel:, javascript:, etc.)
                link_graph.record_link(
                    source_url_id=source_url_id,
                    link=link,
                    is_internal=False,
                    discovered_at=observation_time,
                )
                continue

            norm = normalize_url(dest)
            if norm.normalized_url is None:
                # Malformed destination URL
                link_graph.record_link(
                    source_url_id=source_url_id,
                    link=link,
                    is_internal=is_internal,
                    discovered_at=observation_time,
                )
                continue

            cls_dec = classify_url(dest, normalization_result=norm)
            # Decide internal identity from the canonical normalized URL so the
            # documented www alias remains an internal BIT URL.
            is_internal = urlsplit(norm.normalized_url).hostname == ALLOWED_HOST
            is_schedulable_page = (
                cls_dec.classification == UrlClassification.PAGE and is_internal
            )
            child_state = (
                CrawlState.PENDING if is_schedulable_page else CrawlState.EXCLUDED
            )

            child_rec = registry.register_url(
                raw_url=dest,
                normalized_url=norm.normalized_url,
                classification=cls_dec.classification,
                crawl_state=child_state,
                seen_at=observation_time,
            )
            registry.record_discovery(
                url_id=child_rec.id,
                source_type=DiscoverySourceType.CRAWLER_INTERNAL_LINK,
                discovered_raw_url=link.raw_href,
                parent_url_id=source_url_id,
                discovered_at=observation_time,
            )
            link_graph.record_link(
                source_url_id=source_url_id,
                link=link,
                destination_url_id=child_rec.id,
                is_internal=is_internal,
                discovered_at=observation_time,
            )

    def _process_redirect_location(
        self,
        *,
        source_url_id: int,
        source_fetch_result: FetchResult,
        location_raw: str,
        registry: RegistryRepository,
        observation_time: datetime,
    ) -> None:
        base_url = (
            source_fetch_result.response_url or source_fetch_result.normalized_url
        )
        resolved = urljoin(base_url, location_raw)
        norm = normalize_url(resolved)
        if norm.normalized_url is None:
            return

        cls_dec = classify_url(resolved, normalization_result=norm)
        is_internal = urlsplit(norm.normalized_url).hostname == ALLOWED_HOST
        is_schedulable_page = (
            cls_dec.classification == UrlClassification.PAGE and is_internal
        )
        dest_state = CrawlState.PENDING if is_schedulable_page else CrawlState.EXCLUDED

        loc_rec = registry.register_url(
            raw_url=resolved,
            normalized_url=norm.normalized_url,
            classification=cls_dec.classification,
            crawl_state=dest_state,
            seen_at=observation_time,
        )
        registry.record_discovery(
            url_id=loc_rec.id,
            source_type=DiscoverySourceType.REDIRECT_DESTINATION,
            discovered_raw_url=location_raw,
            parent_url_id=source_url_id,
            discovered_at=observation_time,
        )

    def _build_summary(
        self,
        connection: sqlite3.Connection,
        *,
        content_attempts: int,
        successful_snapshots: int,
        reports_written: Path | None,
        stop_reason: str,
    ) -> SmokeRunSummary:
        def count_query(sql: str) -> int:
            row = connection.execute(sql).fetchone()
            return int(row[0]) if row else 0

        registered_urls = count_query("SELECT COUNT(*) FROM urls")
        queued_remaining = count_query(
            "SELECT COUNT(*) FROM urls "
            "WHERE crawl_state IN ('queued', 'pending', 'failed_retryable')"
        )
        fetched_count = count_query(
            "SELECT COUNT(*) FROM urls WHERE crawl_state = 'fetched'"
        )
        failed_retryable = count_query(
            "SELECT COUNT(*) FROM urls WHERE crawl_state = 'failed_retryable'"
        )
        failed_terminal = count_query(
            "SELECT COUNT(*) FROM urls WHERE crawl_state = 'failed_terminal'"
        )
        review_required = count_query(
            "SELECT COUNT(*) FROM urls WHERE crawl_state = 'review_required'"
        )
        excluded = count_query(
            "SELECT COUNT(*) FROM urls WHERE crawl_state = 'excluded'"
        )
        template_junk = count_query(
            "SELECT COUNT(*) FROM urls "
            "WHERE classification = 'legacy_template_junk_candidate'"
        )
        documents = count_query(
            "SELECT COUNT(*) FROM urls WHERE classification = 'document'"
        )
        external = count_query(
            "SELECT COUNT(*) FROM urls "
            "WHERE classification IN ('external_reference', 'external_service')"
        )

        return SmokeRunSummary(
            run_id=self.config.run_id,
            content_fetch_attempts=content_attempts,
            successful_snapshots=successful_snapshots,
            registered_urls=registered_urls,
            queued_remaining=queued_remaining,
            fetched_count=fetched_count,
            failed_retryable_count=failed_retryable,
            failed_terminal_count=failed_terminal,
            review_required_count=review_required,
            excluded_count=excluded,
            template_junk_count=template_junk,
            documents_count=documents,
            external_count=external,
            reports_written=reports_written,
            stop_reason=stop_reason,
        )

    def _print_summary(self, summary: SmokeRunSummary) -> None:
        reports_line = (
            f"reports path if written: {summary.reports_written}"
            if summary.reports_written
            else "reports path if written: none"
        )
        out = (
            "\n============================================================\n"
            "BIT MESRA CRAWLER — SMOKE RUN SUMMARY\n"
            "============================================================\n"
            f"run_id: {summary.run_id}\n"
            f"stop reason: {summary.stop_reason}\n"
            f"content attempts this invocation: {summary.content_fetch_attempts}\n"
            f"successful HTML snapshots: {summary.successful_snapshots}\n"
            f"registered URLs: {summary.registered_urls}\n"
            f"queued/remaining estimate: {summary.queued_remaining}\n"
            f"fetched count: {summary.fetched_count}\n"
            f"failed_retryable count: {summary.failed_retryable_count}\n"
            f"failed_terminal count: {summary.failed_terminal_count}\n"
            f"review_required count: {summary.review_required_count}\n"
            f"excluded count: {summary.excluded_count}\n"
            f"template junk candidates registered: {summary.template_junk_count}\n"
            f"documents registered: {summary.documents_count}\n"
            f"external references/services registered: {summary.external_count}\n"
            f"{reports_line}\n"
            "============================================================\n"
        )
        if summary.queued_remaining > 0:
            out += (
                f"\nTo resume this crawl, run:\n"
                f"bit-crawler smoke --live --db {self.config.db_path} "
                f"--storage-root {self.config.storage_root} "
                f"--run-id {self.config.run_id} "
                f"--seed {self.config.seeds[0]} --max-urls {self.config.max_urls}\n"
            )
        self._stdout.write(out)
        self._stdout.flush()


__all__ = ["SmokeOrchestrator"]
