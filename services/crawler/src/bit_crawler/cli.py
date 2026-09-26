"""Command-line interface for the BIT Mesra crawler pipeline (CRAWL-016).

Provides the controlled live smoke crawl entrypoint `bit-crawler smoke`
with strict safety gating and boundary validation.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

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

    return 0


if __name__ == "__main__":
    sys.exit(main())
