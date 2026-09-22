"""Deterministic tests for the sitemap parser (CRAWL-005).

The parser is offline: every document here is an inline string, and none of the
tests exercise the network. Tests verify that source evidence is preserved
verbatim (raw loc, raw lastmod, source order, duplicates), that CRAWL-004 URL
normalization is attached only as a derived result, and that malformed or
unsupported documents become clearly review-required rather than being silently
discarded.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET

from bit_crawler.normalization import normalize_url
from bit_crawler.sitemap import (
    SitemapDocumentType,
    parse_sitemap,
)

URLSET_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"

STANDARD_HEADER = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="{URLSET_NS}">'
STANDARD_FOOTER = "</urlset>"

SITEMAPINDEX_HEADER = (
    f'<?xml version="1.0" encoding="UTF-8"?><sitemapindex xmlns="{URLSET_NS}">'
)
SITEMAPINDEX_FOOTER = "</sitemapindex>"


def test_ordinary_namespaced_sitemap() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/</loc></url>"
        + STANDARD_FOOTER
    )
    result = parse_sitemap(content)
    assert result.document_type == SitemapDocumentType.URLSET
    assert result.document_warnings == ()
    assert len(result.url_records) == 1


def test_urlset_without_explicit_namespace() -> None:
    content = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<urlset>"
        "<url><loc>https://bitmesra.ac.in/</loc></url>"
        "</urlset>"
    )
    result = parse_sitemap(content)
    assert result.document_type == SitemapDocumentType.URLSET
    assert len(result.url_records) == 1


def test_accepts_bytes_input() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/</loc></url>"
        + STANDARD_FOOTER
    ).encode("utf-8")
    result = parse_sitemap(content)
    assert result.document_type == SitemapDocumentType.URLSET
    record = result.url_records[0]
    assert record.raw_loc == "https://bitmesra.ac.in/"
    assert record.raw_lastmod is None


def test_invalid_utf8_bytes_rejected_deterministically() -> None:
    content = STANDARD_HEADER.encode("utf-8")[:-5] + b"\xff\xfe" + b"<url></url>"
    result = parse_sitemap(content)
    assert result.document_type == SitemapDocumentType.UNSUPPORTED
    assert result.document_warnings == ("invalid_utf8",)
    assert result.url_records == ()
    assert result.index_records == ()


def test_invalid_utf8_bytes_do_not_escape_as_exception() -> None:
    """Invalid UTF-8 input is a first-class result, never an exception body."""
    result = parse_sitemap(b"\xff\xff\xff")
    assert result.document_type == SitemapDocumentType.UNSUPPORTED
    assert result.document_warnings == ("invalid_utf8",)
    assert result.url_records == ()
    assert result.index_records == ()


def test_invalid_utf8_mid_document() -> None:
    raw_bytes = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/</loc></url>"
        + STANDARD_FOOTER
    ).encode("utf-8")
    corrupted = raw_bytes[:40] + b"\xc3" + raw_bytes[40:]
    result = parse_sitemap(corrupted)
    assert result.document_warnings == ("invalid_utf8",)
    assert result.url_records == ()


def test_multiple_url_records_and_deterministic_order() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/a</loc></url>"
        + "<url><loc>https://bitmesra.ac.in/b</loc></url>"
        + "<url><loc>https://bitmesra.ac.in/c</loc></url>"
        + STANDARD_FOOTER
    )
    result = parse_sitemap(content)
    assert [r.raw_loc for r in result.url_records] == [
        "https://bitmesra.ac.in/a",
        "https://bitmesra.ac.in/b",
        "https://bitmesra.ac.in/c",
    ]
    assert [r.record_index for r in result.url_records] == [0, 1, 2]


def test_raw_loc_preserved_verbatim() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>HTTPS://WWW.BITMESRA.AC.IN:443/Show_profile/2041?cid=1#frag</loc></url>"
        + STANDARD_FOOTER
    )
    result = parse_sitemap(content)
    record = result.url_records[0]
    assert (
        record.raw_loc == "HTTPS://WWW.BITMESRA.AC.IN:443/Show_profile/2041?cid=1#frag"
    )
    assert record.raw_loc != record.normalization.normalized_url


def test_lastmod_present_preserved_raw() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/a</loc><lastmod>2026-09-22</lastmod></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert record.raw_lastmod == "2026-09-22"
    assert record.review_required is False
    assert not record.warnings


def test_lastmod_absent() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/a</loc></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert record.raw_lastmod is None
    assert record.review_required is False
    assert not record.warnings


def test_lastmod_iso_datetime_with_zone() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/a</loc><lastmod>2026-09-22T10:30:00Z</lastmod></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert record.raw_lastmod == "2026-09-22T10:30:00Z"
    assert record.review_required is False


def test_lastmod_malformed_flagged_not_rewritten() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/a</loc><lastmod>not-a-date</lastmod></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert record.raw_lastmod == "not-a-date"
    assert "invalid_lastmod" in record.warnings
    assert record.review_required is True


def test_lastmod_basic_format_rejected() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/a</loc><lastmod>20260922</lastmod></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert record.raw_lastmod == "20260922"
    assert "invalid_lastmod" in record.warnings
    assert record.review_required is True


def test_lastmod_week_date_rejected() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/a</loc><lastmod>2026-W39-2</lastmod></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert record.raw_lastmod == "2026-W39-2"
    assert "invalid_lastmod" in record.warnings
    assert record.review_required is True


def test_lastmod_datetime_without_seconds_rejected() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/a</loc><lastmod>2026-09-22T10:30</lastmod></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert record.raw_lastmod == "2026-09-22T10:30"
    assert "invalid_lastmod" in record.warnings
    assert record.review_required is True


def test_lastmod_datetime_without_timezone_rejected() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/a</loc><lastmod>2026-09-22T10:30:00</lastmod></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert record.raw_lastmod == "2026-09-22T10:30:00"
    assert "invalid_lastmod" in record.warnings
    assert record.review_required is True


def test_lastmod_offset_timezone_accepted() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/a</loc><lastmod>2026-09-22T10:30:00+05:30</lastmod></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert record.raw_lastmod == "2026-09-22T10:30:00+05:30"
    assert record.review_required is False
    assert not record.warnings


def test_lastmod_negative_offset_timezone_accepted() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/a</loc><lastmod>2026-09-22T10:30:00-05:30</lastmod></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert record.raw_lastmod == "2026-09-22T10:30:00-05:30"
    assert record.review_required is False


def test_lastmod_fractional_seconds_with_zone_accepted() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/a</loc><lastmod>2026-09-22T10:30:00.123Z</lastmod></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert record.raw_lastmod == "2026-09-22T10:30:00.123Z"
    assert record.review_required is False


def test_lastmod_fractional_seconds_with_offset_accepted() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/a</loc>"
        + "<lastmod>2026-09-22T10:30:00.5+05:30</lastmod></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert record.raw_lastmod == "2026-09-22T10:30:00.5+05:30"
    assert record.review_required is False


def test_lastmod_impossible_calendar_date_rejected() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/a</loc><lastmod>2026-13-40</lastmod></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert record.raw_lastmod == "2026-13-40"
    assert "invalid_lastmod" in record.warnings
    assert record.review_required is True


def test_lastmod_impossible_clock_time_rejected() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/a</loc>"
        + "<lastmod>2026-09-22T24:00:00Z</lastmod></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert "invalid_lastmod" in record.warnings
    assert record.review_required is True


def test_lastmod_impossible_offset_rejected() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/a</loc>"
        + "<lastmod>2026-09-22T10:30:00+30:75</lastmod></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert "invalid_lastmod" in record.warnings
    assert record.review_required is True


def test_duplicate_records_preserved() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/dup</loc></url>"
        + "<url><loc>https://bitmesra.ac.in/dup</loc></url>"
        + "<url><loc>https://bitmesra.ac.in/dup</loc></url>"
        + STANDARD_FOOTER
    )
    result = parse_sitemap(content)
    assert len(result.url_records) == 3
    assert [r.raw_loc for r in result.url_records] == [
        "https://bitmesra.ac.in/dup",
        "https://bitmesra.ac.in/dup",
        "https://bitmesra.ac.in/dup",
    ]


def test_parser_does_not_deduplicate() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/dup</loc></url>"
        + "<url><loc>https://bitmesra.ac.in/dup</loc></url>"
        + STANDARD_FOOTER
    )
    result = parse_sitemap(content)
    assert len(result.url_records) == 2
    assert len({r.raw_loc for r in result.url_records}) == 1


def test_normalization_attached_as_derived_result() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>HTTPS://WWW.BITMESRA.AC.IN:443/Show_profile/2041?cid=1#top</loc></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert record.normalization.normalized_url == (
        "https://bitmesra.ac.in/Show_profile/2041?cid=1"
    )
    assert (
        record.raw_loc == "HTTPS://WWW.BITMESRA.AC.IN:443/Show_profile/2041?cid=1#top"
    )


def test_malformed_concatenated_url_review_required() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/ahttps://bitmesra.ac.in/b</loc></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert record.review_required is True
    assert "embedded_absolute_url" in record.normalization.warnings
    assert record.normalization.normalized_url is None
    assert record.raw_loc == "https://bitmesra.ac.in/ahttps://bitmesra.ac.in/b"


def test_missing_loc_review_required() -> None:
    content = STANDARD_HEADER + "<url></url>" + STANDARD_FOOTER
    result = parse_sitemap(content)
    assert len(result.url_records) == 1
    record = result.url_records[0]
    assert record.raw_loc == ""
    assert record.review_required is True
    assert "missing_loc" in record.warnings


def test_blank_loc_review_required() -> None:
    content = STANDARD_HEADER + "<url><loc></loc></url>" + STANDARD_FOOTER
    record = parse_sitemap(content).url_records[0]
    assert record.raw_loc == ""
    assert record.review_required is True
    assert "blank_loc" in record.warnings


def test_unrelated_child_elements_ignored() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/a</loc><changefreq>daily</changefreq></url>"
        + STANDARD_FOOTER
    )
    records = parse_sitemap(content).url_records
    assert len(records) == 1
    assert records[0].raw_loc == "https://bitmesra.ac.in/a"
    assert records[0].review_required is False


def test_unsupported_root_document() -> None:
    content = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<rss><channel><title>x</title></channel></rss>"
    )
    result = parse_sitemap(content)
    assert result.document_type == SitemapDocumentType.UNSUPPORTED
    assert result.document_warnings == ("unsupported_root",)
    assert result.url_records == ()
    assert result.index_records == ()


def test_malformed_xml() -> None:
    result = parse_sitemap("<urlset><url><loc>")
    assert result.document_type == SitemapDocumentType.UNSUPPORTED
    assert result.document_warnings == ("malformed_xml",)
    assert result.url_records == ()


def test_doctype_declared_rejected() -> None:
    content = (
        '<?xml version="1.0"?>'
        '<!DOCTYPE urlset [<!ENTITY foo "https://bitmesra.ac.in/evil">]>'
        "<urlset><url><loc>&foo;</loc></url></urlset>"
    )
    result = parse_sitemap(content)
    assert result.document_type == SitemapDocumentType.UNSUPPORTED
    assert result.document_warnings == ("doctype_declared",)
    assert result.url_records == ()


def test_standard_namespaced_sitemapindex() -> None:
    content = (
        SITEMAPINDEX_HEADER
        + "<sitemap><loc>https://bitmesra.ac.in/sitemap-news.xml</loc></sitemap>"
        + SITEMAPINDEX_FOOTER
    )
    result = parse_sitemap(content)
    assert result.document_type == SitemapDocumentType.SITEMAPINDEX
    assert len(result.index_records) == 1
    assert result.index_records[0].raw_loc == "https://bitmesra.ac.in/sitemap-news.xml"
    assert result.index_records[0].record_index == 0


def test_sitemapindex_without_explicit_namespace() -> None:
    content = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<sitemapindex>"
        "<sitemap><loc>https://bitmesra.ac.in/sitemap-a.xml</loc></sitemap>"
        "</sitemapindex>"
    )
    result = parse_sitemap(content)
    assert result.document_type == SitemapDocumentType.SITEMAPINDEX
    assert len(result.index_records) == 1


def test_sitemapindex_multiple_entries_in_order() -> None:
    content = (
        SITEMAPINDEX_HEADER
        + "<sitemap><loc>https://bitmesra.ac.in/a.xml</loc></sitemap>"
        + "<sitemap><loc>https://bitmesra.ac.in/b.xml</loc></sitemap>"
        + "<sitemap><loc>https://bitmesra.ac.in/c.xml</loc></sitemap>"
        + SITEMAPINDEX_FOOTER
    )
    result = parse_sitemap(content)
    assert [r.raw_loc for r in result.index_records] == [
        "https://bitmesra.ac.in/a.xml",
        "https://bitmesra.ac.in/b.xml",
        "https://bitmesra.ac.in/c.xml",
    ]
    assert [r.record_index for r in result.index_records] == [0, 1, 2]


def test_sitemapindex_lastmod_present_and_absent() -> None:
    content = (
        SITEMAPINDEX_HEADER
        + "<sitemap><loc>https://bitmesra.ac.in/a.xml</loc><lastmod>2026-09-22</lastmod></sitemap>"
        + "<sitemap><loc>https://bitmesra.ac.in/b.xml</loc></sitemap>"
        + SITEMAPINDEX_FOOTER
    )
    records = parse_sitemap(content).index_records
    assert records[0].raw_lastmod == "2026-09-22"
    assert records[0].review_required is False
    assert records[1].raw_lastmod is None
    assert records[1].review_required is False


def test_sitemapindex_duplicate_entries_preserved() -> None:
    content = (
        SITEMAPINDEX_HEADER
        + "<sitemap><loc>https://bitmesra.ac.in/a.xml</loc></sitemap>"
        + "<sitemap><loc>https://bitmesra.ac.in/a.xml</loc></sitemap>"
        + SITEMAPINDEX_FOOTER
    )
    result = parse_sitemap(content)
    assert len(result.index_records) == 2


def test_sitemapindex_malformed_loc_review_required() -> None:
    content = (
        SITEMAPINDEX_HEADER
        + "<sitemap><loc>https://bitmesra.ac.in/ahttps://bitmesra.ac.in/b</loc></sitemap>"
        + SITEMAPINDEX_FOOTER
    )
    record = parse_sitemap(content).index_records[0]
    assert record.review_required is True
    assert "embedded_absolute_url" in record.normalization.warnings
    assert record.raw_loc == "https://bitmesra.ac.in/ahttps://bitmesra.ac.in/b"


def test_fragment_normalization_inherited() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/path#fragment</loc></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert record.raw_loc == "https://bitmesra.ac.in/path#fragment"
    assert record.normalization.normalized_url == "https://bitmesra.ac.in/path"


def test_default_port_normalization_inherited() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in:443/path</loc></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert record.normalization.normalized_url == "https://bitmesra.ac.in/path"


def test_no_network_dependency_via_elementtree() -> None:
    """The serious external-entity case must never reach a network fetch.

    The parser rejects any DOCTYPE before ElementTree can process it, and
    ElementTree does not resolve external entities. This test documents that
    guarantee at the behavior level.
    """
    content = (
        '<?xml version="1.0"?>'
        '<!DOCTYPE urlset [<!ENTITY xxe SYSTEM "http://127.0.0.1:9/boom">]>'
        f'<urlset xmlns="{URLSET_NS}"><url><loc>&xxe;</loc></url></urlset>'
    )
    result = parse_sitemap(content)
    assert result.document_type == SitemapDocumentType.UNSUPPORTED
    assert result.document_warnings == ("doctype_declared",)


def test_local_names_with_arbitrary_prefix() -> None:
    content = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<s:urlset xmlns:s="http://example.test/custom">'
        "<s:url><s:loc>https://bitmesra.ac.in/custom-prefix</s:loc></s:url>"
        "</s:urlset>"
    )
    result = parse_sitemap(content)
    assert result.document_type == SitemapDocumentType.URLSET
    record = result.url_records[0]
    assert record.raw_loc == "https://bitmesra.ac.in/custom-prefix"
    assert record.review_required is False


def test_whitespace_itertext_equivalent() -> None:
    """ElementTree text extraction matches the raw source for simple elements."""
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/ws</loc></url>"
        + STANDARD_FOOTER
    )
    result = parse_sitemap(content)
    record = result.url_records[0]
    root = ET.fromstring(content)
    expected = root.find(f"{{{URLSET_NS}}}url/{{{URLSET_NS}}}loc").text
    assert record.raw_loc == expected
    assert isinstance(record.raw_loc, str)


def test_evidence_counts_not_encoded_in_parser() -> None:
    """Duplicate/malformed counts from recon are evidence context, not logic.

    The parser reports any number of records deterministically and marks
    malformed loc entries review-required without hard-coding recon counts.
    """
    content = (
        STANDARD_HEADER
        + "<url><loc>https://bitmesra.ac.in/r1</loc><lastmod>2026-09-01</lastmod></url>"
        + "<url><loc>https://bitmesra.ac.in/r2</loc></url>"
        + "<url><loc>https://bitmesra.ac.in/r1</loc></url>"
        + "<url><loc>https://bitmesra.ac.in/broken1https://bitmesra.ac.in/broken2</loc></url>"
        + STANDARD_FOOTER
    )
    result = parse_sitemap(content)
    assert len(result.url_records) == 4
    populated = [r for r in result.url_records if r.raw_lastmod is not None]
    assert len(populated) == 1
    review_required = [r for r in result.url_records if r.review_required]
    assert len(review_required) == 1
    assert "embedded_absolute_url" in review_required[0].normalization.warnings
    assert len({r.raw_loc for r in result.url_records}) == 3


def test_outer_whitespace_loc_needs_review_no_silent_repair() -> None:
    content = (
        STANDARD_HEADER
        + "<url><loc>  https://bitmesra.ac.in/padded  </loc></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    assert "  https://bitmesra.ac.in/padded  " == record.raw_loc
    assert record.review_required is True
    assert "outer_whitespace" in record.normalization.warnings
    assert record.normalization.suggested_repair == "https://bitmesra.ac.in/padded"


def test_normalize_url_matches_parser_record() -> None:
    """Parser records agree with calling normalize_url directly (integration)."""
    content = (
        STANDARD_HEADER
        + "<url><loc>HTTPS://WWW.BITMESRA.AC.IN:443/A?cid=7#top</loc></url>"
        + STANDARD_FOOTER
    )
    record = parse_sitemap(content).url_records[0]
    direct = normalize_url(record.raw_loc)
    assert record.normalization == direct
