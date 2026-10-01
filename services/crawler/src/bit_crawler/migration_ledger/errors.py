"""Typed errors for Gate-5 migration ledger generation."""

from __future__ import annotations


class MigrationLedgerError(Exception):
    """Base error for migration ledger generation."""


class MigrationLedgerConfigurationError(MigrationLedgerError):
    """Invalid caller configuration or input path."""


class MigrationLedgerDataError(MigrationLedgerError):
    """Source evidence is internally inconsistent or unsupported."""


__all__ = [
    "MigrationLedgerConfigurationError",
    "MigrationLedgerDataError",
    "MigrationLedgerError",
]
