"""Tests for deterministic offline HTML link extractor (CRAWL-011)."""

from __future__ import annotations

from pathlib import Path

import pytest

from bit_crawler.links import (
    InvalidSourceUrlError,
    extract_links,
    validate_source_url,
)

SOURCE = "https://bitmesra.ac.in/department/cse"


# 1. simple absolute href
def test_absolute_href() -> None:
    html = '<a href="https://example.org/about">About</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == "https://example.org/about"
    assert links[0].resolved_destination == "https://example.org/about"
    assert links[0].anchor_text == "About"


# 2. root-relative href
def test_root_relative_href() -> None:
    html = '<a href="/about">About</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == "/about"
    assert links[0].resolved_destination == "https://bitmesra.ac.in/about"


# 3. path-relative href
def test_path_relative_href() -> None:
    html = '<a href="faculty?id=2">Faculty</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == "faculty?id=2"
    assert (
        links[0].resolved_destination
        == "https://bitmesra.ac.in/department/faculty?id=2"
    )

    # When source has trailing slash
    links_slash = extract_links(
        html, source_url="https://bitmesra.ac.in/department/cse/"
    )
    assert (
        links_slash[0].resolved_destination
        == "https://bitmesra.ac.in/department/cse/faculty?id=2"
    )


# 4. ../ relative href
def test_dot_dot_relative_href() -> None:
    html = '<a href="../admissions">Admissions</a>'
    links = extract_links(html, source_url="https://bitmesra.ac.in/dept/cse/")
    assert len(links) == 1
    assert links[0].raw_href == "../admissions"
    assert links[0].resolved_destination == "https://bitmesra.ac.in/dept/admissions"


# 5. protocol-relative href
def test_protocol_relative_href() -> None:
    html = '<a href="//cdn.bitmesra.ac.in/lib.js">CDN</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == "//cdn.bitmesra.ac.in/lib.js"
    assert links[0].resolved_destination == "https://cdn.bitmesra.ac.in/lib.js"


# 6. query-only href
def test_query_only_href() -> None:
    html = '<a href="?page=2">Next</a>'
    links = extract_links(html, source_url="https://bitmesra.ac.in/news?page=1")
    assert len(links) == 1
    assert links[0].raw_href == "?page=2"
    assert links[0].resolved_destination == "https://bitmesra.ac.in/news?page=2"


# 7. fragment-only href
def test_fragment_only_href() -> None:
    html = '<a href="#section2">Section 2</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == "#section2"
    assert (
        links[0].resolved_destination
        == "https://bitmesra.ac.in/department/cse#section2"
    )


# 8. href containing query + fragment
def test_query_plus_fragment_href() -> None:
    html = '<a href="?tab=info#overview">Overview</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == "?tab=info#overview"
    assert (
        links[0].resolved_destination
        == "https://bitmesra.ac.in/department/cse?tab=info#overview"
    )


# 9. percent-encoded href preserved raw
def test_percent_encoded_preserved_raw() -> None:
    html = '<a href="/docs/guide%202026%2Bv1.pdf">Guide</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == "/docs/guide%202026%2Bv1.pdf"
    assert "%20" in links[0].raw_href
    assert "%2B" in links[0].raw_href


# 10. path case preserved
def test_path_case_preserved() -> None:
    html = '<a href="/Show_Profile?id=ABC">Profile</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == "/Show_Profile?id=ABC"
    assert "Show_Profile" in links[0].raw_href
    assert "ABC" in links[0].raw_href


# 11. raw href not normalized
def test_raw_href_not_normalized() -> None:
    raw = "/Show_Profile?id=ABC%2F123#Bio"
    html = f'<a href="{raw}">Profile</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == raw


# 12. duplicate links preserved
def test_duplicate_links_preserved() -> None:
    html = '<a href="/a">One</a>\n<a href="/a">Two</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 2
    assert links[0].raw_href == "/a"
    assert links[1].raw_href == "/a"
    assert links[0].anchor_text == "One"
    assert links[1].anchor_text == "Two"


# 13. document order preserved
def test_document_order_preserved() -> None:
    html = '<a href="/first">1</a><a href="/second">2</a><a href="/third">3</a>'
    links = extract_links(html, source_url=SOURCE)
    assert [link.raw_href for link in links] == ["/first", "/second", "/third"]


# 14. anchor without href skipped
def test_anchor_without_href_skipped() -> None:
    html = '<a name="top">Top</a><a id="btn">Click</a><a href="/valid">Valid</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == "/valid"


# 15. empty href deterministic
def test_empty_href_deterministic() -> None:
    html = '<a href="">Empty</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == ""
    assert links[0].resolved_destination == SOURCE


# 16. nested anchor markup text
def test_nested_anchor_markup_text() -> None:
    html = '<a href="/faculty">Faculty <strong>Profiles</strong></a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].anchor_text == "Faculty Profiles"


# 17. whitespace-normalized anchor text
def test_whitespace_normalized_anchor_text() -> None:
    html = '<a href="/link">   Line 1 \n\t  Line 2   \n </a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].anchor_text == "Line 1 Line 2"


# 18. empty anchor text
def test_empty_anchor_text() -> None:
    html = '<a href="/empty"></a><a href="/img"><img src="i.png" /></a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 2
    assert links[0].anchor_text == ""
    assert links[1].anchor_text == ""


# 19. rel absent
def test_rel_absent() -> None:
    html = '<a href="/a">Link</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].rel == ()


# 20. one rel token
def test_one_rel_token() -> None:
    html = '<a href="/a" rel="nofollow">Link</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].rel == ("nofollow",)


# 21. multiple rel tokens
def test_multiple_rel_tokens() -> None:
    html = '<a href="/a" rel="nofollow noopener noreferrer">Link</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].rel == ("nofollow", "noopener", "noreferrer")


# 22. target absent
def test_target_absent() -> None:
    html = '<a href="/a">Link</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].target is None


# 23. target="_blank" preserved
def test_target_blank_preserved() -> None:
    html = '<a href="/a" target="_blank">Link</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].target == "_blank"


# 24. absolute <base href>
def test_absolute_base() -> None:
    html = """
    <html>
      <head><base href="https://static.bitmesra.ac.in/assets/"></head>
      <body><a href="style.css">Style</a></body>
    </html>
    """
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == "style.css"
    assert (
        links[0].resolved_destination
        == "https://static.bitmesra.ac.in/assets/style.css"
    )


# 25. relative <base href>
def test_relative_base() -> None:
    html = """
    <html>
      <head><base href="sub/"></head>
      <body><a href="page.html">Page</a></body>
    </html>
    """
    links = extract_links(html, source_url="https://bitmesra.ac.in/dir/")
    assert len(links) == 1
    assert links[0].raw_href == "page.html"
    assert links[0].resolved_destination == "https://bitmesra.ac.in/dir/sub/page.html"


# 26. first base wins
def test_first_base_wins() -> None:
    html = """
    <html>
      <head>
        <base href="/base1/">
        <base href="/base2/">
      </head>
      <body><a href="item">Item</a></body>
    </html>
    """
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].resolved_destination == "https://bitmesra.ac.in/base1/item"


# 27. external base resolution
def test_external_base() -> None:
    html = """
    <html>
      <head><base href="https://external.example.org/api/"></head>
      <body><a href="doc">Doc</a></body>
    </html>
    """
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].resolved_destination == "https://external.example.org/api/doc"


# 28. mailto evidence preserved
def test_mailto_preserved() -> None:
    html = '<a href="mailto:registrar@bitmesra.ac.in">Email</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == "mailto:registrar@bitmesra.ac.in"
    assert links[0].resolved_destination == "mailto:registrar@bitmesra.ac.in"


# 29. tel evidence preserved
def test_tel_preserved() -> None:
    html = '<a href="tel:+916512275444">Phone</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == "tel:+916512275444"
    assert links[0].resolved_destination == "tel:+916512275444"


# 30. javascript evidence preserved without execution
def test_javascript_preserved_without_execution() -> None:
    html = "<a href=\"javascript:alert('pwned')\">Click</a>"
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == "javascript:alert('pwned')"
    assert links[0].resolved_destination == "javascript:alert('pwned')"


# 31. data href preserved without decoding/execution
def test_data_href_preserved_without_execution() -> None:
    raw = "data:text/html,<h1>Hello</h1>"
    html = f'<a href="{raw}">Data</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == raw
    assert links[0].resolved_destination == raw


# 32. malformed HTML
def test_malformed_html() -> None:
    html = "<p><a href=/unclosed>Link 1<p><a href='/second'>Link 2</a>"
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 2
    assert links[0].raw_href == "/unclosed"
    assert links[1].raw_href == "/second"


# 33. mixed-case HTML tags/attributes
def test_mixed_case_html() -> None:
    html = '<A HREF="/Mixed_Case" TARGET="_BLANK" REL="NOFOLLOW">Click</A>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == "/Mixed_Case"
    assert links[0].target == "_BLANK"
    assert links[0].rel == ("NOFOLLOW",)


# 34. unicode href/text
def test_unicode_href_and_text() -> None:
    html = '<a href="/?????/?????">????? ???????????? ???????</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == "/?????/?????"
    assert links[0].anchor_text == "????? ???????????? ???????"


# 35. source URL HTTP accepted
def test_valid_http_source() -> None:
    src = "http://bitmesra.ac.in/page"
    assert validate_source_url(src) == src
    links = extract_links('<a href="/test">T</a>', source_url=src)
    assert links[0].resolved_destination == "http://bitmesra.ac.in/test"


# 36. source URL HTTPS accepted
def test_valid_https_source() -> None:
    src = "https://bitmesra.ac.in/page"
    assert validate_source_url(src) == src
    links = extract_links('<a href="/test">T</a>', source_url=src)
    assert links[0].resolved_destination == "https://bitmesra.ac.in/test"


# 37. source URL without host rejected
def test_source_without_host_rejected() -> None:
    with pytest.raises(InvalidSourceUrlError):
        validate_source_url("https:///path")
    with pytest.raises(InvalidSourceUrlError):
        validate_source_url("http://")


# 38. unsupported source scheme rejected
def test_unsupported_source_scheme_rejected() -> None:
    for invalid in [
        "ftp://bitmesra.ac.in",
        "file:///path/to/file",
        "javascript:void(0)",
        "mailto:test@bitmesra.ac.in",
        "/relative/path",
        "",
    ]:
        with pytest.raises(InvalidSourceUrlError):
            validate_source_url(invalid)


def test_source_url_whitespace_rejected() -> None:
    for invalid in [
        " https://bitmesra.ac.in/page",
        "https://bitmesra.ac.in/page ",
        " https://bitmesra.ac.in/page ",
    ]:
        with pytest.raises(InvalidSourceUrlError):
            validate_source_url(invalid)


def test_source_url_requires_actual_hostname() -> None:
    for invalid in ["https://:443/path", "https://@/path"]:
        with pytest.raises(InvalidSourceUrlError):
            validate_source_url(invalid)


def test_source_url_invalid_port_rejected() -> None:
    for invalid in [
        "https://bitmesra.ac.in:notaport/page",
        "https://bitmesra.ac.in:99999/page",
    ]:
        with pytest.raises(InvalidSourceUrlError):
            validate_source_url(invalid)


def test_valid_source_url_returned_unchanged() -> None:
    for valid in [
        "http://bitmesra.ac.in/Page?Q=One#Frag",
        "https://bitmesra.ac.in/Page?Q=One#Frag",
    ]:
        assert validate_source_url(valid) == valid


def test_rel_token_case_preserved() -> None:
    html = '<a href="/a" rel="NOFOLLOW NoOpener">Link</a>'
    links = extract_links(html, source_url=SOURCE)
    assert links[0].rel == ("NOFOLLOW", "NoOpener")


# 39. bytes input
def test_bytes_input() -> None:
    html_bytes = b'<a href="/bytes_test">Bytes Test</a>'
    links = extract_links(html_bytes, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == "/bytes_test"
    assert links[0].anchor_text == "Bytes Test"


# 40. str input
def test_string_input() -> None:
    html_str = '<a href="/str_test">String Test</a>'
    links = extract_links(html_str, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == "/str_test"
    assert links[0].anchor_text == "String Test"


# 41. repeat extraction identical
def test_repeat_extraction_identical() -> None:
    html = '<a href="/one">1</a><a href="/two">2</a>'
    r1 = extract_links(html, source_url=SOURCE)
    r2 = extract_links(html, source_url=SOURCE)
    assert r1 == r2


# 42. no deduplication
def test_no_deduplication() -> None:
    html = '<a href="/x">A</a><a href="/x">A</a><a href="/x">A</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 3


# 43. no URL normalization
def test_no_url_normalization() -> None:
    # A URL with redundant slashes or mixed case or fragment
    raw = "/Dept/CSE//Faculty?ref=ABC#Section"
    html = f'<a href="{raw}">Faculty</a>'
    links = extract_links(html, source_url=SOURCE)
    assert links[0].raw_href == raw


# 44. no database writes
def test_no_db_use(tmp_path: Path) -> None:
    html = '<a href="/test">Link</a>'
    extract_links(html, source_url=SOURCE)
    db_files = list(tmp_path.rglob("*.db")) + list(tmp_path.rglob("*.sqlite*"))
    assert len(db_files) == 0


# 45. no files written into data/
def test_no_data_writes() -> None:
    data_dir = Path("/home/dev/bit-mesra-web-modernization/data/crawl")
    assert not data_dir.exists() or len(list(data_dir.rglob("*"))) == 0


# 46. no network/socket use
def test_no_network_socket_use(monkeypatch: pytest.MonkeyPatch) -> None:
    import socket

    def guard(*args: object, **kwargs: object) -> None:
        raise AssertionError("Network socket called unexpectedly!")

    monkeypatch.setattr(socket, "socket", guard)
    html = '<a href="/offline">Offline Link</a>'
    links = extract_links(html, source_url=SOURCE)
    assert len(links) == 1
    assert links[0].raw_href == "/offline"


# Realistic legacy BIT route example
def test_realistic_bit_route() -> None:
    html = (
        '<div><a href="/Show_Profile?cid=1&deptid=2#Bio">'
        "Faculty <strong>Profile</strong></a></div>"
    )
    links = extract_links(
        html, source_url="https://bitmesra.ac.in/View_Department?id=CSE"
    )
    assert len(links) == 1
    assert links[0].raw_href == "/Show_Profile?cid=1&deptid=2#Bio"
    assert (
        links[0].resolved_destination
        == "https://bitmesra.ac.in/Show_Profile?cid=1&deptid=2#Bio"
    )
    assert links[0].anchor_text == "Faculty Profile"
