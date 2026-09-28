"""Deterministic route-specific dispatch and extractor orchestration (CRAWL-025)."""

from __future__ import annotations

import re
from typing import NamedTuple
from urllib.parse import urlsplit

from bit_crawler.extractors import (
    AchievementExtractor,
    BatchExtractorRegistry,
    DepartmentExtractor,
    DocumentWrapperExtractor,
    EventListingExtractor,
    ExtractorRegistry,
    GenericPageExtractor,
    NewsExtractor,
    NoticeListingExtractor,
    ProfileExtractor,
    ProgramExtractor,
    PublicationListingExtractor,
)

_DOC_WRAPPER_VIEW_RE = re.compile(r"^/view/files/[0-9A-Fa-f]+/?$")
_DOC_WRAPPER_TENDER_RE = re.compile(r"^/tender/files/[1-9][0-9]*/?$")
_DEPARTMENT_RE = re.compile(r"^/edudepartment/[1-9][0-9]*/[1-9][0-9]*/?$")
_PROFILE_RE = re.compile(r"^/Show_profile/[0-9A-Fa-f]+$")
_PROGRAM_RE = re.compile(r"^/course/details/[1-9][0-9]*/(UG|PG)/[1-9][0-9]*/?$")
_NOTICE_RE = re.compile(r"^/updates/current/[1-9][0-9]*/?$")


def extract_route_family(path: str) -> str | None:
    """Extract the first path segment exactly as stored; None for root."""
    trimmed = path.lstrip("/")
    if not trimmed:
        return None
    segments = trimmed.split("/")
    first = segments[0]
    return first if first else None


class DispatchTarget(NamedTuple):
    """Result of dispatch resolution for a URL."""

    extractor_id: str
    is_batch: bool
    is_route_specific: bool
    route_family: str | None


class ExtractorDispatcher:
    """Extractor dispatcher using route ownership before GenericPage fallback."""

    def __init__(self) -> None:
        self.single_registry = ExtractorRegistry()
        self.batch_registry = BatchExtractorRegistry()

        # Single extractors
        self.single_registry.register(DocumentWrapperExtractor())
        self.single_registry.register(DepartmentExtractor())
        self.single_registry.register(ProfileExtractor())
        self.single_registry.register(ProgramExtractor())
        self.single_registry.register(NewsExtractor())
        self.single_registry.register(AchievementExtractor())
        self.single_registry.register(GenericPageExtractor())

        # Batch extractors
        self.batch_registry.register(NoticeListingExtractor())
        self.batch_registry.register(EventListingExtractor())
        self.batch_registry.register(PublicationListingExtractor())

    def resolve(self, url: str) -> DispatchTarget:
        """Resolve a URL to its authoritative extractor target."""
        parsed = urlsplit(url)
        path = parsed.path
        query = parsed.query
        has_query = bool(query)
        route_family = extract_route_family(path)

        # Single route-specific extractors:
        # 1. document-wrapper
        if _DOC_WRAPPER_VIEW_RE.fullmatch(path) or _DOC_WRAPPER_TENDER_RE.fullmatch(
            path
        ):
            return DispatchTarget(
                extractor_id="document-wrapper",
                is_batch=False,
                is_route_specific=True,
                route_family=route_family,
            )

        # 2. department
        if _DEPARTMENT_RE.fullmatch(path):
            return DispatchTarget(
                extractor_id="department",
                is_batch=False,
                is_route_specific=True,
                route_family=route_family,
            )

        # 3. profile (path fullmatch /Show_profile/[0-9A-Fa-f]+ with no query)
        if _PROFILE_RE.fullmatch(path) and not has_query:
            return DispatchTarget(
                extractor_id="profile",
                is_batch=False,
                is_route_specific=True,
                route_family=route_family,
            )

        # 4. program (/course/details/[1-9][0-9]*/(UG|PG)/[1-9][0-9]*/? without query)
        if _PROGRAM_RE.fullmatch(path) and not has_query:
            return DispatchTarget(
                extractor_id="program",
                is_batch=False,
                is_route_specific=True,
                route_family=route_family,
            )

        # 5. news (exact route family Show_edu_news)
        if route_family == "Show_edu_news":
            return DispatchTarget(
                extractor_id="news",
                is_batch=False,
                is_route_specific=True,
                route_family=route_family,
            )

        # 6. achievement (exact route family achievement)
        if route_family == "achievement":
            return DispatchTarget(
                extractor_id="achievement",
                is_batch=False,
                is_route_specific=True,
                route_family=route_family,
            )

        # Batch route-specific extractors:
        # 7. notice (path fullmatch /updates/current/[1-9][0-9]*/? with no query)
        if _NOTICE_RE.fullmatch(path) and not has_query:
            return DispatchTarget(
                extractor_id="notice",
                is_batch=True,
                is_route_specific=True,
                route_family=route_family,
            )

        # 8. event (exact route family Show_Events)
        if route_family == "Show_Events":
            return DispatchTarget(
                extractor_id="event",
                is_batch=True,
                is_route_specific=True,
                route_family=route_family,
            )

        # 9. publication (exact route family publication)
        if route_family == "publication":
            return DispatchTarget(
                extractor_id="publication",
                is_batch=True,
                is_route_specific=True,
                route_family=route_family,
            )

        # Fallback: everything else -> generic-page
        return DispatchTarget(
            extractor_id="generic-page",
            is_batch=False,
            is_route_specific=False,
            route_family=route_family,
        )
