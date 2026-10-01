"""Typed errors for deterministic migration parity reporting."""


class ParityReportError(Exception):
    """Base error for parity report generation."""


class ParityConfigurationError(ParityReportError):
    """Invalid paths, timestamps, or overwrite configuration."""


class ParityDataError(ParityReportError):
    """Input evidence is malformed or internally inconsistent."""


__all__ = [
    "ParityConfigurationError",
    "ParityDataError",
    "ParityReportError",
]
