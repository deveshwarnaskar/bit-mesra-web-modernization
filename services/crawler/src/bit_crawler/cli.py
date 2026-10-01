"""Command-line interface for the BIT Mesra crawler pipeline (CRAWL-016, CRAWL-017).

Provides the controlled live smoke crawl entrypoint `bit-crawler smoke`
and the Gate 3 full discovery entrypoint `bit-crawler discover` with strict
safety gating and boundary validation.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from bit_crawler.discovery.models import (
    DiscoveryConfig,
    validate_discovery_run_id,
)
from bit_crawler.discovery.orchestrator import DiscoveryOrchestrator
from bit_crawler.discovery.status import (
    STATUS_DB_BUSY,
    STATUS_READY_FOR_GATE3_REVIEW,
    format_gate3_status,
    get_gate3_status,
)
from bit_crawler.discovery.validation import (
    RESULT_DB_BUSY,
    RESULT_PASS,
    format_gate3_validation,
    validate_gate3_evidence,
)
from bit_crawler.http.models import LiveNetworkDisabledError
from bit_crawler.smoke.banner import format_safety_banner
from bit_crawler.smoke.models import SmokeConfig, validate_smoke_run_id
from bit_crawler.smoke.orchestrator import SmokeOrchestrator


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level argument parser for the bit-crawler CLI."""
    parser = argparse.ArgumentParser(
        prog="bit-crawler",
        description="Public web discovery and extraction pipeline for BIT Mesra.",
    )
    subparsers = parser.add_subparsers(
        dest="subcommand",
        required=True,
        help="Subcommand to execute",
    )

    # 1. smoke subcommand (CRAWL-016)
    smoke_parser = subparsers.add_parser(
        "smoke",
        help="Run a bounded, controlled live smoke crawl.",
    )
    smoke_parser.add_argument(
        "--live",
        action="store_true",
        default=False,
        help="Explicitly enable live network fetching. Required for live crawl.",
    )
    smoke_parser.add_argument(
        "--db",
        type=Path,
        required=True,
        help="Path to the SQLite database file.",
    )
    smoke_parser.add_argument(
        "--storage-root",
        type=Path,
        required=True,
        help="Directory root for immutable content-addressed snapshots.",
    )
    smoke_parser.add_argument(
        "--run-id",
        type=str,
        required=True,
        help="Safe alphanumeric run identifier (e.g. smoke-001).",
    )
    smoke_parser.add_argument(
        "--seed",
        action="append",
        dest="seeds",
        required=True,
        help="Seed URL to begin discovery (may be specified multiple times).",
    )
    smoke_parser.add_argument(
        "--max-urls",
        type=int,
        default=50,
        help="Maximum content pages to fetch in this invocation (default: 50).",
    )
    smoke_parser.add_argument(
        "--allow-over-50",
        action="store_true",
        default=False,
        help="Explicit opt-in flag required if --max-urls exceeds 50.",
    )
    smoke_parser.add_argument(
        "--reports-dir",
        type=Path,
        default=None,
        help="Optional directory to write offline discovery reports.",
    )

    # 2. discover subcommand (CRAWL-017)
    discover_parser = subparsers.add_parser(
        "discover",
        help="Run a bounded, controlled Gate 3 full discovery crawl.",
    )
    discover_parser.add_argument(
        "--live",
        action="store_true",
        default=False,
        help="Explicitly enable live network fetching. Required for live crawl.",
    )
    discover_parser.add_argument(
        "--db",
        type=Path,
        required=True,
        help="Path to the SQLite database file.",
    )
    discover_parser.add_argument(
        "--storage-root",
        type=Path,
        required=True,
        help="Directory root for immutable content-addressed snapshots.",
    )
    discover_parser.add_argument(
        "--run-id",
        type=str,
        required=True,
        help="Safe alphanumeric run identifier (e.g. discover-001).",
    )
    discover_parser.add_argument(
        "--evidence-dir",
        type=Path,
        required=True,
        help="Directory containing locked reconnaissance evidence files.",
    )
    discover_parser.add_argument(
        "--reports-dir",
        type=Path,
        required=True,
        help="Directory to write Gate 3 discovery report inventories.",
    )
    discover_parser.add_argument(
        "--seed",
        action="append",
        dest="seeds",
        default=[],
        help="Additional seed URL to include in discovery (may be repeated).",
    )
    discover_parser.add_argument(
        "--max-pages-per-invocation",
        type=int,
        default=500,
        help="Maximum content pages to fetch in this invocation (default: 500).",
    )

    # 3. status subcommand (CRAWL-017B)
    status_parser = subparsers.add_parser(
        "status",
        help="Check offline Gate 3 discovery status and readiness without mutation.",
    )
    status_parser.add_argument(
        "--db",
        type=Path,
        required=True,
        help="Path to the SQLite database file.",
    )
    status_parser.add_argument(
        "--reports-dir",
        type=Path,
        default=None,
        help="Optional directory containing Gate 3 discovery reports to inspect.",
    )

    # 4. validate-gate3 subcommand (CRAWL-017C)
    validate_parser = subparsers.add_parser(
        "validate-gate3",
        help="Validate Gate 3 mechanical evidence consistency without mutation.",
    )
    validate_parser.add_argument(
        "--db",
        type=Path,
        required=True,
        help="Path to the SQLite database file.",
    )
    validate_parser.add_argument(
        "--reports-dir",
        type=Path,
        required=True,
        help="Directory containing Gate 3 discovery reports to validate.",
    )

    # 5. export-normalized subcommand (CRAWL-025)
    export_parser = subparsers.add_parser(
        "export-normalized",
        help="Export deterministic v2 normalized snapshot and review sidecars.",
    )
    export_parser.add_argument(
        "--db",
        type=Path,
        required=True,
        help="Path to the SQLite database file.",
    )
    export_parser.add_argument(
        "--storage-root",
        type=Path,
        required=True,
        help="Directory root containing immutable content-addressed snapshots.",
    )
    export_parser.add_argument(
        "--run-id",
        type=str,
        required=True,
        help="Safe alphanumeric run identifier (e.g. gate3-2026-09-26).",
    )
    export_parser.add_argument(
        "--output-dir",
        type=Path,
        required=True,
        help="Target output directory for normalized snapshot and sidecar files.",
    )
    export_parser.add_argument(
        "--generated-at",
        type=str,
        required=True,
        help=(
            "Explicit timezone-aware ISO-8601 generation timestamp "
            "(e.g. 2026-09-28T18:00:00Z)."
        ),
    )

    export_parser.add_argument(
        "--evidence-manifest-sha256",
        type=str,
        required=True,
        help="Exactly 64-hex SHA-256 digest of source evidence manifest.",
    )
    export_parser.add_argument(
        "--snapshot-version",
        type=int,
        default=1,
        help="Sequential snapshot publication version integer >= 1 (default: 1).",
    )
    export_parser.add_argument(
        "--evidence-label",
        type=str,
        default=None,
        help="Optional human-readable label for the evidence run.",
    )
    export_parser.add_argument(
        "--overwrite",
        action="store_true",
        default=False,
        help="Allow overwriting existing output files in output-dir.",
    )
    export_parser.add_argument(
        "--source-integrity-policy",
        choices=["strict", "review"],
        default="strict",
        help=(
            "Source integrity policy for immutable snapshot bodies (default: strict). "
            "strict = missing/corrupt snapshot body is fatal, current behavior; "
            "review = only FileNotFoundError / SnapshotIntegrityError from immutable "
            "body retrieval are quarantined into normalization review sidecar; "
            "no entity is emitted for that source."
        ),
    )

    # 6. generate-migration-ledger subcommand (CRAWL-025B)
    ledger_parser = subparsers.add_parser(
        "generate-migration-ledger",
        help="Generate deterministic Gate-5 migration ledger from frozen evidence.",
    )
    ledger_parser.add_argument(
        "--db",
        type=Path,
        required=True,
        help="Path to the frozen/read-only crawler SQLite database.",
    )
    ledger_parser.add_argument(
        "--snapshot",
        type=Path,
        required=True,
        help="Path to normalized-snapshot-v2.json.",
    )
    ledger_parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Target migration-ledger JSON path.",
    )
    ledger_parser.add_argument(
        "--generated-at",
        type=str,
        required=True,
        help="Explicit timezone-aware ISO-8601 ledger generation timestamp.",
    )
    ledger_parser.add_argument(
        "--overwrite",
        action="store_true",
        default=False,
        help="Allow replacing the generated ledger output file.",
    )

    # 7. migration-parity subcommand (CRAWL-026)
    parity_parser = subparsers.add_parser(
        "migration-parity",
        help="Compare crawler inventory, normalized snapshot, and migration ledger.",
    )
    parity_parser.add_argument(
        "--db",
        type=Path,
        required=True,
        help="Path to the frozen/read-only crawler SQLite database.",
    )
    parity_parser.add_argument(
        "--snapshot",
        type=Path,
        required=True,
        help="Path to normalized-snapshot-v2.json.",
    )
    parity_parser.add_argument(
        "--ledger",
        type=Path,
        required=True,
        help="Path to CONTRACT-004 migration-ledger JSON.",
    )
    parity_parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Target migration-parity-report JSON path.",
    )
    parity_parser.add_argument(
        "--generated-at",
        type=str,
        required=True,
        help="Explicit timezone-aware ISO-8601 report generation timestamp.",
    )
    parity_parser.add_argument(
        "--overwrite",
        action="store_true",
        default=False,
        help="Allow replacing the parity report output file.",
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint for bit-crawler."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.subcommand == "smoke":
        # Validate max-urls safety constraints
        if args.max_urls <= 0:
            sys.stderr.write(
                f"Error: --max-urls must be a positive integer, got {args.max_urls}.\n"
            )
            return 2

        if args.max_urls > 50 and not args.allow_over_50:
            sys.stderr.write(
                f"Error: --max-urls ({args.max_urls}) exceeds safety default of 50. "
                "Pass --allow-over-50 to explicitly acknowledge exceeding 50.\n"
            )
            return 2

        # Validate run-id
        try:
            validate_smoke_run_id(args.run_id)
        except ValueError as exc:
            sys.stderr.write(f"Error: {exc}\n")
            return 2

        # When --live is missing, print safety banner and exit nonzero immediately
        if not args.live:
            banner = format_safety_banner(live_enabled=False, max_urls=args.max_urls)
            sys.stdout.write(banner)
            sys.stdout.flush()
            sys.stderr.write(
                "Error: Live network activity is disabled by default. "
                "Explicit --live flag is required to perform smoke crawl.\n"
            )
            sys.stderr.flush()
            return 1

        try:
            config = SmokeConfig(
                live=args.live,
                db_path=args.db,
                storage_root=args.storage_root,
                run_id=args.run_id,
                seeds=tuple(args.seeds),
                max_urls=args.max_urls,
                allow_over_50=args.allow_over_50,
                reports_dir=args.reports_dir,
            )
            orchestrator = SmokeOrchestrator(config)
            orchestrator.run()
            return 0
        except LiveNetworkDisabledError as exc:
            sys.stderr.write(f"Error: {exc}\n")
            return 1
        except KeyboardInterrupt:
            sys.stderr.write("\nInterrupted by user.\n")
            return 130
        except Exception as exc:
            sys.stderr.write(f"Error: {exc}\n")
            return 1

    elif args.subcommand == "discover":
        # Validate max-pages-per-invocation
        if args.max_pages_per_invocation <= 0:
            sys.stderr.write(
                f"Error: --max-pages-per-invocation must be a positive integer, "
                f"got {args.max_pages_per_invocation}.\n"
            )
            return 2

        # Validate run-id
        try:
            validate_discovery_run_id(args.run_id)
        except ValueError as exc:
            sys.stderr.write(f"Error: {exc}\n")
            return 2

        # Validate evidence-dir existence
        if not args.evidence_dir.is_dir():
            sys.stderr.write(
                f"Error: --evidence-dir does not exist or is not a directory: "
                f"{args.evidence_dir}\n"
            )
            return 2

        # When --live is missing, print safety banner and exit nonzero immediately
        if not args.live:
            banner = format_safety_banner(
                live_enabled=False,
                max_urls=args.max_pages_per_invocation,
            )
            sys.stdout.write(banner)
            sys.stdout.flush()
            sys.stderr.write(
                "Error: Live network activity is disabled by default. "
                "Explicit --live flag is required to perform discovery crawl.\n"
            )
            sys.stderr.flush()
            return 1

        try:
            config = DiscoveryConfig(
                live=args.live,
                db_path=args.db,
                storage_root=args.storage_root,
                run_id=args.run_id,
                evidence_dir=args.evidence_dir,
                reports_dir=args.reports_dir,
                seeds=tuple(args.seeds),
                max_pages_per_invocation=args.max_pages_per_invocation,
            )
            orchestrator = DiscoveryOrchestrator(config)
            orchestrator.run()
            return 0
        except LiveNetworkDisabledError as exc:
            sys.stderr.write(f"Error: {exc}\n")
            return 1
        except KeyboardInterrupt:
            sys.stderr.write("\nInterrupted by user.\n")
            return 130
        except Exception as exc:
            sys.stderr.write(f"Error: {exc}\n")
            return 1

    elif args.subcommand == "status":
        # Validate db path
        if not args.db.exists():
            sys.stderr.write(f"Error: --db path does not exist: {args.db}\n")
            return 2
        if not args.db.is_file():
            sys.stderr.write(f"Error: --db path is not a file: {args.db}\n")
            return 2

        # Validate reports-dir if supplied
        if args.reports_dir is not None:
            if not args.reports_dir.exists() or not args.reports_dir.is_dir():
                sys.stderr.write(
                    f"Error: --reports-dir does not exist or is not a directory: "
                    f"{args.reports_dir}\n"
                )
                return 2

        try:
            result = get_gate3_status(db_path=args.db, reports_dir=args.reports_dir)
        except Exception as exc:
            sys.stderr.write(f"Error: {exc}\n")
            return 1

        output = format_gate3_status(result)
        sys.stdout.write(output)
        sys.stdout.flush()

        if result.status == STATUS_READY_FOR_GATE3_REVIEW:
            return 0
        elif result.status == STATUS_DB_BUSY:
            return 4
        else:
            return 3

    elif args.subcommand == "validate-gate3":
        # Validate db path
        if not args.db.exists():
            sys.stderr.write(f"Error: --db path does not exist: {args.db}\n")
            return 2
        if not args.db.is_file():
            sys.stderr.write(f"Error: --db path is not a file: {args.db}\n")
            return 2

        # Validate reports-dir
        if not args.reports_dir.exists():
            sys.stderr.write(
                f"Error: --reports-dir does not exist: {args.reports_dir}\n"
            )
            return 2
        if not args.reports_dir.is_dir():
            sys.stderr.write(
                f"Error: --reports-dir is not a directory: {args.reports_dir}\n"
            )
            return 2

        try:
            val_result = validate_gate3_evidence(
                db_path=args.db,
                reports_dir=args.reports_dir,
            )
        except Exception as exc:
            sys.stderr.write(f"Error: {exc}\n")
            return 1

        val_output = format_gate3_validation(val_result)
        sys.stdout.write(val_output)
        sys.stdout.flush()

        if val_result.result == RESULT_PASS:
            return 0
        elif val_result.result == RESULT_DB_BUSY:
            return 4
        else:
            return 3

    elif args.subcommand == "generate-migration-ledger":
        from bit_crawler.migration_ledger import (
            MigrationLedgerConfig,
            MigrationLedgerError,
            MigrationLedgerGenerator,
        )

        config = MigrationLedgerConfig(
            db_path=args.db,
            normalized_snapshot_path=args.snapshot,
            output_path=args.output,
            generated_at=args.generated_at,
            overwrite=args.overwrite,
        )
        try:
            output = MigrationLedgerGenerator(config).write()
            sys.stdout.write(f"Migration ledger written to {output}\n")
            sys.stdout.flush()
            return 0
        except MigrationLedgerError as exc:
            sys.stderr.write(f"Migration ledger error: {exc}\n")
            return 1

    elif args.subcommand == "migration-parity":
        from bit_crawler.parity import (
            MigrationParityReporter,
            ParityReportConfig,
            ParityReportError,
        )
        from bit_crawler.parity.generator import RESULT_PASS as PARITY_RESULT_PASS

        config = ParityReportConfig(
            db_path=args.db,
            normalized_snapshot_path=args.snapshot,
            migration_ledger_path=args.ledger,
            output_path=args.output,
            generated_at=args.generated_at,
            overwrite=args.overwrite,
        )
        try:
            reporter = MigrationParityReporter(config)
            report = reporter.generate()
            output = reporter.write(report)
            sys.stdout.write(
                f"Migration parity report written to {output}\n"
                f"Result: {report['result']}\n"
                f"Coverage: {report['coverageStatus']}\n"
                f"Unresolved REVIEW records: "
                f"{report['counts']['unresolvedReviewRecords']}\n"
            )
            sys.stdout.flush()
            return 0 if report["result"] == PARITY_RESULT_PASS else 3
        except ParityReportError as exc:
            sys.stderr.write(f"Migration parity error: {exc}\n")
            return 1

    elif args.subcommand == "export-normalized":
        import re

        from bit_crawler.normalized_export import (
            NormalizedExportConfig,
            NormalizedExporter,
            NormalizedExportError,
            parse_and_canonicalize_generated_at,
        )
        from bit_crawler.snapshots.store import RUN_ID_PATTERN

        # 1. DB must exist and be file
        if not args.db.exists():
            sys.stderr.write(f"Error: --db path does not exist: {args.db}\n")
            return 2
        if not args.db.is_file():
            sys.stderr.write(f"Error: --db path is not a file: {args.db}\n")
            return 2

        # 2. Storage root must exist and be directory
        if not args.storage_root.exists():
            sys.stderr.write(
                f"Error: --storage-root does not exist: {args.storage_root}\n"
            )
            return 2
        if not args.storage_root.is_dir():
            sys.stderr.write(
                f"Error: --storage-root is not a directory: {args.storage_root}\n"
            )
            return 2

        # 3. run-id must satisfy snapshot-store safety
        if not RUN_ID_PATTERN.match(args.run_id):
            sys.stderr.write(f"Error: Invalid --run-id format: {args.run_id!r}\n")
            return 2

        run_dir = args.storage_root / args.run_id
        if not run_dir.exists() or not run_dir.is_dir():
            sys.stderr.write(
                f"Error: Storage root does not contain requested run: {run_dir}\n"
            )
            return 2

        # 4. generated-at must be explicit timezone-aware ISO-8601
        try:
            parse_and_canonicalize_generated_at(args.generated_at)
        except Exception as exc:
            sys.stderr.write(f"Error: Invalid --generated-at: {exc}\n")
            return 2

        # 5. evidence-manifest-sha256 exactly 64 hex
        if not re.fullmatch(r"^[0-9a-fA-F]{64}$", args.evidence_manifest_sha256):
            sys.stderr.write(
                f"Error: --evidence-manifest-sha256 must be exactly 64 hex characters: "
                f"{args.evidence_manifest_sha256!r}\n"
            )
            return 2

        # 6. snapshot-version positive integer
        if args.snapshot_version < 1:
            sys.stderr.write(
                f"Error: --snapshot-version must be a positive integer >= 1; "
                f"got {args.snapshot_version}\n"
            )
            return 2

        # 7. output-dir existing target files check
        target_files = [
            args.output_dir / "normalized-snapshot-v2.json",
            args.output_dir / "normalization-review.json",
            args.output_dir / "normalization-summary.json",
        ]
        if not args.overwrite:
            existing = [f for f in target_files if f.exists()]
            if existing:
                names = ", ".join(f.name for f in existing)
                sys.stderr.write(
                    f"Error: Output file(s) already exist in {args.output_dir}: "
                    f"{names}. Pass --overwrite to overwrite existing files.\n"
                )
                return 2

        config = NormalizedExportConfig(
            db_path=str(args.db),
            storage_root=str(args.storage_root),
            run_id=args.run_id,
            output_dir=str(args.output_dir),
            generated_at=args.generated_at,
            evidence_manifest_sha256=args.evidence_manifest_sha256,
            snapshot_version=args.snapshot_version,
            evidence_label=args.evidence_label,
            overwrite=args.overwrite,
            source_integrity_policy=args.source_integrity_policy,
        )

        try:
            exporter = NormalizedExporter(config)
            exported = exporter.export()
            sys.stdout.write(
                f"Normalized snapshot v2 exported successfully to {args.output_dir}\n"
                f"Emitted {len(exported)} files.\n"
            )
            sys.stdout.flush()
            return 0
        except NormalizedExportError as exc:
            sys.stderr.write(f"Export error: {exc}\n")
            return 1
        except Exception as exc:
            sys.stderr.write(f"Unexpected export error: {exc}\n")
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
