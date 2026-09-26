"""Controlled full discovery crawl orchestrator (CRAWL-017).

Coordinates the Gate 3 full public discovery crawl by consuming the complete
seed union (sitemap evidence, recon outlinks, canonical homepage, manual seeds,
crawler internal links, and redirect destinations) with deterministic
classification reconciliation, robust pause/resume durability, and comprehensive
Gate 3 inventory reporting.
"""

from __future__ import annotations

import logging
import sqlite3
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import TextIO
from urllib.parse import urlsplit

from bit_crawler.classification.classifier import classify_url
from bit_crawler.db.connection import connect_database
from bit_crawler.db.migrations import migrate
from bit_crawler.discovery.models import DiscoveryConfig, DiscoveryRunSummary
from bit_crawler.discovery.reconciliation import reconcile_url_classifications
from bit_crawler.http.fetcher import SafeFetcher
from bit_crawler.http.models import (
    FetchConfig,
    LiveNetworkDisabledError,
)
from bit_crawler.link_graph.repository import LinkGraphRepository
from bit_crawler.normalization.url import normalize_url
from bit_crawler.recon.importer import import_recon_seeds
from bit_crawler.registry.enums import (
    CrawlState,
    DiscoverySourceType,
    UrlClassification,
)
from bit_crawler.registry.repository import RegistryRepository
from bit_crawler.reports.generator import DiscoveryReportGenerator
from bit_crawler.robots.models import RobotsAction
from bit_crawler.scheduler.scheduler import CrawlScheduler
from bit_crawler.scope.policy import ALLOWED_HOST
from bit_crawler.smoke.banner import format_safety_banner
from bit_crawler.smoke.orchestrator import (
    bootstrap_robots,
    process_claimed_url,
)
from bit_crawler.smoke.repository import SmokeObservationRepository
from bit_crawler.snapshots.store import SnapshotStore

logger = logging.getLogger(__name__)


class DiscoveryOrchestrator:
    """Orchestrates a bounded, resumable Gate 3 full discovery crawl."""

    def __init__(
        self,
        config: DiscoveryConfig,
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
            max_urls=self.config.max_pages_per_invocation,
        )
        self._stdout.write(banner)
        self._stdout.flush()

    def run(self) -> DiscoveryRunSummary:
        """Execute the bounded full discovery crawl workflow."""
        # 1. Print safety banner before any outbound request or initialization
        self.print_safety_banner()

        # 2. Enforce explicit --live flag before network construction
        if not self.config.live:
            err_msg = (
                "Error: Live network activity is disabled by default. "
                "Explicit --live flag is required to perform discovery crawl.\n"
            )
            self._stderr.write(err_msg)
            self._stderr.flush()
            raise LiveNetworkDisabledError(
                "Explicit --live flag is required to perform discovery crawl."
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
    ) -> DiscoveryRunSummary:
        # Initialize repositories and stores
        registry = RegistryRepository(connection)
        scheduler = CrawlScheduler(connection)
        link_graph = LinkGraphRepository(connection)
        observations = SmokeObservationRepository(connection)
        snapshot_store = SnapshotStore(
            self.config.storage_root,
            run_id=self.config.run_id,
        )

        # 3. Recover interrupted fetches from prior crashes
        scheduler.recover_interrupted()

        # 4. Seed Union Handling (OFFLINE)
        now = self._clock()

        # 4a. Import official recon seeds (sitemap.xml and all_outlinks.csv) OFFLINE
        import_result = import_recon_seeds(
            self.config.evidence_dir,
            registry,
            observed_at=now,
            crawl_run_id=None,
        )

        # 4b. Register canonical homepage seed OFFLINE
        homepage_url = f"https://{ALLOWED_HOST}/"
        hp_norm = normalize_url(homepage_url)
        if hp_norm.normalized_url is not None:
            hp_dec = classify_url(homepage_url, normalization_result=hp_norm)
            hp_rec = registry.register_url(
                raw_url=homepage_url,
                normalized_url=hp_norm.normalized_url,
                classification=hp_dec.classification,
                crawl_state=CrawlState.PENDING,
                seen_at=now,
            )
            registry.record_discovery(
                url_id=hp_rec.id,
                source_type=DiscoverySourceType.HOMEPAGE_MANUAL_SEED,
                discovered_raw_url=homepage_url,
                discovered_at=now,
            )

        # 4c. Register additional manual review seeds OFFLINE
        for seed in self.config.seeds:
            norm = normalize_url(seed)
            if norm.normalized_url is None:
                self._stderr.write(f"Warning: Skipping malformed seed: {seed}\n")
                self._stderr.flush()
                continue

            dec = classify_url(seed, normalization_result=norm)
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
                dec.classification == UrlClassification.PAGE
                and urlsplit(norm_url).hostname == ALLOWED_HOST
            )
            initial_state = (
                CrawlState.PENDING if is_internal_page else CrawlState.EXCLUDED
            )

            url_rec = registry.register_url(
                raw_url=seed,
                normalized_url=norm_url,
                classification=dec.classification,
                crawl_state=initial_state,
                seen_at=now,
            )
            registry.record_discovery(
                url_id=url_rec.id,
                source_type=source_type,
                discovered_raw_url=seed,
                discovered_at=now,
            )

        # 4d. Reconcile classifications across the entire registry OFFLINE
        reconcile_url_classifications(connection)

        # 4e. Exhaust persistent retryable failures before network activity and queueing
        scheduler.exhaust_retryable()

        # 5. Robots bootstrap (NETWORK)
        robots_decision = bootstrap_robots(fetcher)
        if robots_decision.action not in (
            RobotsAction.PARSE_AND_OBEY,
            RobotsAction.CONTINUE_PUBLIC_ONLY,
        ):
            stop_reason = f"Robots stop condition: {robots_decision.action.value}"
            self._stdout.write(f"Crawl stopped before content: {stop_reason}\n")
            self._stdout.flush()

            # Offline seed inventory survives robots outage; Gate 3 reports are written
            reports_written = None
            if self.config.reports_dir is not None:
                report_gen = DiscoveryReportGenerator(
                    connection,
                    include_gate3=True,
                    recon_review_issues=import_result.review_issues,
                )
                report_gen.write_reports(self.config.reports_dir)
                reports_written = self.config.reports_dir

            summary = self._build_summary(
                connection,
                content_attempts=0,
                successful_snapshots=0,
                reports_written=reports_written,
                stop_reason=stop_reason,
            )
            self._print_summary(summary)
            return summary

        # 6. Queue ready URLs at startup (PENDING + prior FAILED_RETRYABLE)
        scheduler.queue_ready()

        # 9. Bounded claim and fetch loop
        content_fetch_attempts = 0
        successful_snapshots = 0
        stop_reason = ""

        try:
            while content_fetch_attempts < self.config.max_pages_per_invocation:
                claim = scheduler.claim_next()
                if claim is None:
                    # Newly discovered pages may be added during this invocation.
                    # Queue only PENDING rows so retryable failures created
                    # in this invocation are deferred until a subsequent run.
                    scheduler.queue_pending()
                    claim = scheduler.claim_next()
                    if claim is None:
                        stop_reason = "Queue exhausted"
                        break

                content_fetch_attempts += 1
                now = self._clock()

                outcome = process_claimed_url(
                    claim=claim,
                    fetcher=fetcher,
                    robots_decision=robots_decision,
                    registry=registry,
                    scheduler=scheduler,
                    link_graph=link_graph,
                    observations=observations,
                    snapshot_store=snapshot_store,
                    run_id=self.config.run_id,
                    now=now,
                )
                if outcome.snapshot_saved:
                    successful_snapshots += 1
                if outcome.stop_reason:
                    stop_reason = outcome.stop_reason
                    break

            if (
                not stop_reason
                and content_fetch_attempts >= self.config.max_pages_per_invocation
            ):
                stop_reason = (
                    f"Reached max pages limit ({self.config.max_pages_per_invocation})"
                )

        except KeyboardInterrupt:
            self._stdout.write(
                "\nCrawl interrupted. Current durable state will be recovered on "
                "the next invocation using the same --db and --run-id.\n"
            )
            self._stdout.flush()
            raise

        # 10. Generate full Gate 3 discovery reports
        reports_written = None
        if self.config.reports_dir is not None:
            report_gen = DiscoveryReportGenerator(
                connection,
                include_gate3=True,
                recon_review_issues=import_result.review_issues,
            )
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

    def _build_summary(
        self,
        connection: sqlite3.Connection,
        *,
        content_attempts: int,
        successful_snapshots: int,
        reports_written: Path | None,
        stop_reason: str,
    ) -> DiscoveryRunSummary:
        def count_query(sql: str) -> int:
            row = connection.execute(sql).fetchone()
            return int(row[0]) if row else 0

        total_registered_urls = count_query("SELECT COUNT(*) FROM urls")
        fetched = count_query("SELECT COUNT(*) FROM urls WHERE crawl_state = 'fetched'")
        pending = count_query("SELECT COUNT(*) FROM urls WHERE crawl_state = 'pending'")
        queued = count_query("SELECT COUNT(*) FROM urls WHERE crawl_state = 'queued'")
        fetching = count_query(
            "SELECT COUNT(*) FROM urls WHERE crawl_state = 'fetching'"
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

        document_count = count_query(
            "SELECT COUNT(*) FROM urls WHERE classification = 'document'"
        )
        asset_count = count_query(
            "SELECT COUNT(*) FROM urls WHERE classification = 'asset'"
        )
        external_count = count_query(
            "SELECT COUNT(*) FROM urls WHERE classification IN "
            "('external_reference', 'external_service')"
        )
        protected_count = count_query(
            "SELECT COUNT(*) FROM urls WHERE classification = 'protected_service'"
        )
        template_junk_count = count_query(
            "SELECT COUNT(*) FROM urls WHERE classification = "
            "'legacy_template_junk_candidate'"
        )

        provenance_missing_count = count_query(
            "SELECT COUNT(*) FROM urls WHERE id NOT IN "
            "(SELECT DISTINCT url_id FROM discoveries)"
        )

        queue_exhausted = pending + queued + fetching + failed_retryable == 0

        return DiscoveryRunSummary(
            run_id=self.config.run_id,
            content_attempts_this_invocation=content_attempts,
            successful_html_snapshots=successful_snapshots,
            total_registered_urls=total_registered_urls,
            fetched=fetched,
            pending=pending,
            queued=queued,
            fetching=fetching,
            failed_retryable=failed_retryable,
            failed_terminal=failed_terminal,
            review_required=review_required,
            excluded=excluded,
            document_count=document_count,
            asset_count=asset_count,
            external_count=external_count,
            protected_count=protected_count,
            template_junk_count=template_junk_count,
            provenance_missing_count=provenance_missing_count,
            queue_exhausted=queue_exhausted,
            reports_path=reports_written,
            stop_reason=stop_reason,
        )

    def _print_summary(self, summary: DiscoveryRunSummary) -> None:
        reports_line = (
            f"reports path: {summary.reports_path}"
            if summary.reports_path
            else "reports path: none"
        )
        rem = (
            summary.pending
            + summary.queued
            + summary.fetching
            + summary.failed_retryable
        )
        queue_status = (
            "EXHAUSTED (complete)"
            if summary.queue_exhausted
            else f"ACTIVE ({rem} remaining)"
        )
        out = (
            "\n============================================================\n"
            "BIT MESRA CRAWLER — FULL DISCOVERY RUN SUMMARY\n"
            "============================================================\n"
            f"run_id: {summary.run_id}\n"
            f"stop reason: {summary.stop_reason}\n"
            f"content attempts this invocation: "
            f"{summary.content_attempts_this_invocation}\n"
            f"successful HTML snapshots: {summary.successful_html_snapshots}\n"
            f"total registered URLs: {summary.total_registered_urls}\n"
            f"queue status: {queue_status}\n"
            f"fetched: {summary.fetched}\n"
            f"pending: {summary.pending}\n"
            f"queued: {summary.queued}\n"
            f"fetching: {summary.fetching}\n"
            f"failed_retryable: {summary.failed_retryable}\n"
            f"failed_terminal: {summary.failed_terminal}\n"
            f"review_required: {summary.review_required}\n"
            f"excluded: {summary.excluded}\n"
            f"document count: {summary.document_count}\n"
            f"asset count: {summary.asset_count}\n"
            f"external count: {summary.external_count}\n"
            f"protected count: {summary.protected_count}\n"
            f"template junk candidates: {summary.template_junk_count}\n"
            f"provenance missing count: {summary.provenance_missing_count}\n"
            f"{reports_line}\n"
            "============================================================\n"
        )
        if summary.queue_exhausted:
            out += (
                "\nDiscovery complete: Queue exhausted and no further pending "
                "or retryable candidates remain.\n"
            )
        else:
            remaining = (
                summary.pending
                + summary.queued
                + summary.fetching
                + summary.failed_retryable
            )
            out += (
                f"\nNotice: Remaining work exists ({remaining} candidate URLs). "
                f"Run again with the same --db and --run-id to continue discovery.\n"
            )
        self._stdout.write(out)
        self._stdout.flush()


__all__ = ["DiscoveryOrchestrator"]
