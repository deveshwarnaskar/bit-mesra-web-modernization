"""Typed models for discovery report bundles and write results (CRAWL-015)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from bit_crawler.reports.errors import ReportValidationError


@dataclass(frozen=True)
class ReportWriteResult:
    """Outcome of writing a report bundle to disk."""

    output_dir: Path
    files_written: tuple[Path, ...]


@dataclass(frozen=True)
class DiscoveryReportBundle:
    """In-memory bundle of the seven deterministic discovery report artifacts."""

    summary_json: str
    statuses_csv: str
    route_families_csv: str
    failures_csv: str
    documents_csv: str
    external_hosts_csv: str
    template_junk_candidates_csv: str

    def write_to(self, output_dir: Path | str) -> ReportWriteResult:
        """Write all seven report artifacts to the specified directory.

        Creates output_dir if absent. Refuses if output_dir resolves to an file.
        Overwrites report files deterministically without deleting unrelated files.
        """
        dest = Path(output_dir)
        if dest.is_file():
            raise ReportValidationError(
                f"output_dir resolves to an existing regular file: {dest}"
            )
        dest.mkdir(parents=True, exist_ok=True)

        file_payloads: dict[str, str] = {
            "summary.json": self.summary_json,
            "statuses.csv": self.statuses_csv,
            "route_families.csv": self.route_families_csv,
            "failures.csv": self.failures_csv,
            "documents.csv": self.documents_csv,
            "external_hosts.csv": self.external_hosts_csv,
            "template_junk_candidates.csv": self.template_junk_candidates_csv,
        }

        written: list[Path] = []
        for filename in sorted(file_payloads):
            filepath = dest / filename
            filepath.write_text(file_payloads[filename], encoding="utf-8")
            written.append(filepath)

        return ReportWriteResult(
            output_dir=dest,
            files_written=tuple(sorted(written)),
        )


__all__ = [
    "DiscoveryReportBundle",
    "ReportWriteResult",
]
