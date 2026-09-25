"""Tests for immutable content-addressed snapshot store (CRAWL-010)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from bit_crawler.http.models import CaseInsensitiveMapping, FetchResult
from bit_crawler.snapshots import (
    InvalidRunIdError,
    InvalidSnapshotHashError,
    SnapshotIntegrityError,
    SnapshotStore,
    SnapshotStoreError,
    UnsupportedSnapshotError,
    canonicalize_fetched_at,
    validate_run_id,
    validate_sha256,
)

DEFAULT_BODY = (
    b"<!DOCTYPE html><html><head><title>BIT</title></head><body>Content</body></html>"
)


def make_fetch_result(
    requested_url: str = "https://bitmesra.ac.in/page",
    normalized_url: str = "https://bitmesra.ac.in/page",
    method: str = "GET",
    status_code: int = 200,
    response_url: str = "https://bitmesra.ac.in/page",
    headers: dict[str, str] | None = None,
    body: bytes = DEFAULT_BODY,
    attempt_count: int = 1,
) -> FetchResult:
    h = headers if headers is not None else {"content-type": "text/html; charset=utf-8"}
    return FetchResult(
        requested_url=requested_url,
        normalized_url=normalized_url,
        method=method,
        status_code=status_code,
        response_url=response_url,
        headers=CaseInsensitiveMapping(h),
        body=body,
        attempt_count=attempt_count,
    )


# 1. exact body bytes determine SHA-256
def test_exact_body_bytes_determine_sha256(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    raw_body = b"<html><body>Determinism Test</body></html>"
    expected_sha = hashlib.sha256(raw_body).hexdigest()
    res = make_fetch_result(body=raw_body)
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)

    record = store.store(res, fetched_at=dt)
    assert record.sha256 == expected_sha


# 2. correct html/<aa>/<sha>.html layout
def test_correct_html_layout(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    raw_body = b"<html>layout test</html>"
    sha = hashlib.sha256(raw_body).hexdigest()
    shard = sha[:2]
    res = make_fetch_result(body=raw_body)
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)

    record = store.store(res, fetched_at=dt)
    expected_path = tmp_path.resolve() / "run-001" / "html" / shard / f"{sha}.html"
    assert record.body_path == expected_path
    assert record.storage_path == f"html/{shard}/{sha}.html"
    assert record.body_path.is_file()


# 3. raw URL never used as filename
def test_raw_url_never_used_as_filename(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    url = "https://bitmesra.ac.in/departments/cse/faculty?name=john&id=123"
    res = make_fetch_result(requested_url=url, normalized_url=url)
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)

    store.store(res, fetched_at=dt)
    for p in tmp_path.rglob("*"):
        assert "bitmesra" not in p.name
        assert "faculty" not in p.name
        assert "john" not in p.name
        assert "123" not in p.name


# 4. exact bytes preserved
def test_exact_bytes_preserved(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    raw_bytes = b"\x00\x01\x02\r\n\t<html><body>\xff\xfeRaw bytes</body></html>"
    res = make_fetch_result(body=raw_bytes)
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)

    record = store.store(res, fetched_at=dt)
    assert record.body_path.read_bytes() == raw_bytes
    assert store.get_body(record.sha256) == raw_bytes


# 5. whitespace preserved
def test_whitespace_preserved(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    body = b"  \t  \n  <div>   Hello    World   </div>  \n\n "
    res = make_fetch_result(body=body)
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)

    record = store.store(res, fetched_at=dt)
    assert record.body_path.read_bytes() == body


# 6. CRLF/LF preserved
def test_crlf_lf_preserved(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    body = b"Line1\r\nLine2\nLine3\r\n\r\nEnd"
    res = make_fetch_result(body=body)
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)

    record = store.store(res, fetched_at=dt)
    stored = record.body_path.read_bytes()
    assert b"\r\nLine2\nLine3" in stored
    assert stored == body


# 7. different bytes produce different hashes
def test_different_bytes_produce_different_hashes(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res1 = make_fetch_result(body=b"<html>A</html>")
    res2 = make_fetch_result(body=b"<html>B</html>")

    rec1 = store.store(res1, fetched_at=dt)
    rec2 = store.store(res2, fetched_at=dt)
    assert rec1.sha256 != rec2.sha256
    assert rec1.body_path != rec2.body_path


# 8. metadata path correct
def test_metadata_path_correct(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    body = b"<html>metadata path</html>"
    sha = hashlib.sha256(body).hexdigest()
    shard = sha[:2]
    res = make_fetch_result(body=body)

    rec = store.store(res, fetched_at=dt)
    expected_meta = tmp_path.resolve() / "run-001" / "metadata" / shard / f"{sha}.json"
    assert rec.metadata_path == expected_meta
    assert rec.metadata_path.is_file()


# 9. metadata deterministic
def test_metadata_deterministic(tmp_path: Path) -> None:
    store1 = SnapshotStore(tmp_path / "root1", run_id="run-001")
    store2 = SnapshotStore(tmp_path / "root2", run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result(body=b"<html>deterministic metadata</html>")

    rec1 = store1.store(res, fetched_at=dt)
    rec2 = store2.store(res, fetched_at=dt)
    text1 = rec1.metadata_path.read_text(encoding="utf-8")
    text2 = rec2.metadata_path.read_text(encoding="utf-8")
    assert text1 == text2


# 10. metadata newline at EOF
def test_metadata_newline_at_eof(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result()

    rec = store.store(res, fetched_at=dt)
    content = rec.metadata_path.read_text(encoding="utf-8")
    assert content.endswith("\n")


# 11. manifest created
def test_manifest_created(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result()

    rec = store.store(res, fetched_at=dt)
    expected_manifest = tmp_path.resolve() / "run-001" / "manifests" / "urls.jsonl"
    assert rec.manifest_path.is_file()
    assert rec.manifest_path == expected_manifest


# 12. manifest valid JSONL
def test_manifest_valid_jsonl(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    store.store(make_fetch_result(body=b"<html>page 1</html>"), fetched_at=dt)
    store.store(make_fetch_result(body=b"<html>page 2</html>"), fetched_at=dt)

    entries = store.read_manifest()
    assert len(entries) == 2
    for entry in entries:
        assert isinstance(entry, dict)
        assert "runId" in entry
        assert "sha256" in entry


# 13. requestedUrl preserved
def test_manifest_requested_url_preserved(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    raw_url = "https://bitmesra.ac.in/path?p=1#frag"
    res = make_fetch_result(requested_url=raw_url)

    store.store(res, fetched_at=dt)
    entry = store.read_manifest()[0]
    assert entry["requestedUrl"] == raw_url


# 14. normalizedUrl preserved
def test_manifest_normalized_url_preserved(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    norm_url = "https://bitmesra.ac.in/path?p=1"
    res = make_fetch_result(normalized_url=norm_url)

    store.store(res, fetched_at=dt)
    entry = store.read_manifest()[0]
    assert entry["normalizedUrl"] == norm_url


# 15. responseUrl preserved
def test_manifest_response_url_preserved(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    resp_url = "https://bitmesra.ac.in/final-target"
    res = make_fetch_result(response_url=resp_url)

    store.store(res, fetched_at=dt)
    entry = store.read_manifest()[0]
    assert entry["responseUrl"] == resp_url


# 16. statusCode preserved
def test_manifest_status_code_preserved(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res_404 = make_fetch_result(status_code=404, body=b"<html>404 Not Found</html>")

    store.store(res_404, fetched_at=dt)
    entry = store.read_manifest()[0]
    assert entry["statusCode"] == 404


# 17. attemptCount preserved
def test_manifest_attempt_count_preserved(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result(attempt_count=3)

    store.store(res, fetched_at=dt)
    entry = store.read_manifest()[0]
    assert entry["attemptCount"] == 3


# 18. contentType preserved
def test_manifest_content_type_preserved(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    ct = "text/html; charset=ISO-8859-1"
    res = make_fetch_result(headers={"content-type": ct})

    store.store(res, fetched_at=dt)
    entry = store.read_manifest()[0]
    assert entry["contentType"] == ct


# 19. fetchedAt converted to UTC
def test_fetched_at_converted_to_utc(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    # 5:30 ahead of UTC
    ist_tz = ZoneInfo("Asia/Kolkata")
    dt = datetime(2026, 9, 23, 17, 30, 0, tzinfo=ist_tz)
    res = make_fetch_result()

    rec = store.store(res, fetched_at=dt)
    assert rec.fetched_at == "2026-09-23T12:00:00Z"
    entry = store.read_manifest()[0]
    assert entry["fetchedAt"] == "2026-09-23T12:00:00Z"


# 20. naive fetchedAt rejected
def test_naive_fetched_at_rejected(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0)
    res = make_fetch_result()

    with pytest.raises(SnapshotStoreError, match="timezone-aware"):
        store.store(res, fetched_at=dt)


# 21. empty run_id rejected
def test_empty_run_id_rejected(tmp_path: Path) -> None:
    with pytest.raises(InvalidRunIdError):
        validate_run_id("", tmp_path)


# 22. "." rejected
def test_dot_run_id_rejected(tmp_path: Path) -> None:
    with pytest.raises(InvalidRunIdError):
        validate_run_id(".", tmp_path)


# 23. ".." rejected
def test_dot_dot_run_id_rejected(tmp_path: Path) -> None:
    with pytest.raises(InvalidRunIdError):
        validate_run_id("..", tmp_path)


# 24. ../ traversal rejected
def test_dot_dot_traversal_rejected(tmp_path: Path) -> None:
    with pytest.raises(InvalidRunIdError):
        validate_run_id("../escape", tmp_path)


# 25. slash rejected
def test_slash_run_id_rejected(tmp_path: Path) -> None:
    with pytest.raises(InvalidRunIdError):
        validate_run_id("run/child", tmp_path)


# 26. backslash rejected
def test_backslash_run_id_rejected(tmp_path: Path) -> None:
    with pytest.raises(InvalidRunIdError):
        validate_run_id("run\\child", tmp_path)


# 27. absolute/path-like run id rejected
def test_absolute_run_id_rejected(tmp_path: Path) -> None:
    with pytest.raises(InvalidRunIdError):
        validate_run_id("/etc/shadow", tmp_path)


# 28. identical body deduplicates body file
def test_identical_body_deduplicates_body_file(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    body = b"<html>Identical Body Content</html>"
    res1 = make_fetch_result(requested_url="https://bitmesra.ac.in/a", body=body)
    res2 = make_fetch_result(requested_url="https://bitmesra.ac.in/b", body=body)

    rec1 = store.store(res1, fetched_at=dt)
    rec2 = store.store(res2, fetched_at=dt)

    assert rec1.deduplicated_body is False
    assert rec2.deduplicated_body is True
    assert rec1.body_path == rec2.body_path

    # Exactly one .html file under run directory
    html_files = list((tmp_path / "run-001" / "html").rglob("*.html"))
    assert len(html_files) == 1


# 29. identical body deduplicates metadata
def test_identical_body_deduplicates_metadata(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    body = b"<html>Identical Metadata Test</html>"
    res1 = make_fetch_result(requested_url="https://bitmesra.ac.in/a", body=body)
    res2 = make_fetch_result(requested_url="https://bitmesra.ac.in/b", body=body)

    rec1 = store.store(res1, fetched_at=dt)
    rec2 = store.store(res2, fetched_at=dt)

    assert rec1.metadata_path == rec2.metadata_path
    meta_files = list((tmp_path / "run-001" / "metadata").rglob("*.json"))
    assert len(meta_files) == 1


# 30. two URLs same body both retain manifest provenance
def test_two_urls_same_body_both_retain_manifest_provenance(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    body = b"<html>Shared Page Body</html>"
    res1 = make_fetch_result(
        requested_url="https://bitmesra.ac.in/page1",
        normalized_url="https://bitmesra.ac.in/page1",
        body=body,
    )
    res2 = make_fetch_result(
        requested_url="https://bitmesra.ac.in/page2",
        normalized_url="https://bitmesra.ac.in/page2",
        body=body,
    )

    store.store(res1, fetched_at=dt)
    store.store(res2, fetched_at=dt)

    entries = store.read_manifest()
    assert len(entries) == 2
    assert entries[0]["requestedUrl"] == "https://bitmesra.ac.in/page1"
    assert entries[1]["requestedUrl"] == "https://bitmesra.ac.in/page2"
    assert entries[0]["sha256"] == entries[1]["sha256"]
    assert entries[0]["storagePath"] == entries[1]["storagePath"]


# 31. existing correct body is not rewritten
def test_existing_correct_body_not_rewritten(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result(body=b"<html>No rewrite test</html>")

    rec1 = store.store(res, fetched_at=dt)
    mtime1 = rec1.body_path.stat().st_mtime_ns

    rec2 = store.store(res, fetched_at=dt)
    mtime2 = rec2.body_path.stat().st_mtime_ns

    assert mtime1 == mtime2
    assert rec2.deduplicated_body is True


# 32. corrupted existing body raises integrity error
def test_corrupted_existing_body_raises_integrity_error(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    body = b"<html>Integrity Test</html>"
    res = make_fetch_result(body=body)

    rec = store.store(res, fetched_at=dt)
    # Tamper with the body file on disk
    rec.body_path.write_bytes(b"<html>Tampered content</html>")

    with pytest.raises(SnapshotIntegrityError, match="mismatched"):
        store.store(res, fetched_at=dt)


# 33. inconsistent metadata raises integrity error
def test_inconsistent_metadata_raises_integrity_error(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result(body=b"<html>Metadata Integrity Test</html>")

    rec = store.store(res, fetched_at=dt)
    # Corrupt metadata file
    bad_meta = '{"byteLength": 999, "mediaType": "corrupt", "sha256": "wrong"}'
    rec.metadata_path.write_text(bad_meta, encoding="utf-8")

    with pytest.raises(SnapshotIntegrityError, match="Mismatched metadata"):
        store.store(res, fetched_at=dt)


# 34. GET HTML accepted
def test_get_html_accepted(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result(method="GET", headers={"content-type": "text/html"})
    rec = store.store(res, fetched_at=dt)
    assert rec.content_metadata.media_type == "text/html"


# 35. HTML charset accepted
def test_html_charset_accepted(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result(headers={"content-type": "text/html; charset=ISO-8859-1"})
    rec = store.store(res, fetched_at=dt)
    assert rec.content_metadata.media_type == "text/html"


# 36. application/xhtml+xml accepted
def test_application_xhtml_xml_accepted(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result(
        headers={"content-type": "application/xhtml+xml; charset=utf-8"}
    )
    rec = store.store(res, fetched_at=dt)
    assert rec.content_metadata.media_type == "application/xhtml+xml"


# 37. HEAD rejected
def test_head_rejected(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result(method="HEAD")
    with pytest.raises(
        UnsupportedSnapshotError, match="Unsupported HTTP method 'HEAD'"
    ):
        store.store(res, fetched_at=dt)


# 38. empty body rejected
def test_empty_body_rejected(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result(body=b"")
    with pytest.raises(UnsupportedSnapshotError, match="Empty body"):
        store.store(res, fetched_at=dt)


# 39. PDF rejected
def test_pdf_rejected(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result(
        headers={"content-type": "application/pdf"}, body=b"%PDF-1.4..."
    )
    with pytest.raises(
        UnsupportedSnapshotError,
        match="Unsupported Content-Type 'application/pdf'",
    ):
        store.store(res, fetched_at=dt)


# 40. image rejected
def test_image_rejected(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result(
        headers={"content-type": "image/png"}, body=b"\x89PNG\r\n\x1a\n..."
    )
    with pytest.raises(
        UnsupportedSnapshotError,
        match="Unsupported Content-Type 'image/png'",
    ):
        store.store(res, fetched_at=dt)


# 41. JS/CSS rejected
def test_js_css_rejected(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res_css = make_fetch_result(
        headers={"content-type": "text/css"}, body=b"body { color: red; }"
    )
    with pytest.raises(
        UnsupportedSnapshotError,
        match="Unsupported Content-Type 'text/css'",
    ):
        store.store(res_css, fetched_at=dt)

    res_js = make_fetch_result(
        headers={"content-type": "application/javascript"},
        body=b"console.log('hi');",
    )
    with pytest.raises(
        UnsupportedSnapshotError,
        match="Unsupported Content-Type 'application/javascript'",
    ):
        store.store(res_js, fetched_at=dt)


# 42. missing Content-Type handled conservatively
def test_missing_content_type_handled_conservatively(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res_no_ct = make_fetch_result(headers={})
    with pytest.raises(UnsupportedSnapshotError, match="Missing or empty Content-Type"):
        store.store(res_no_ct, fetched_at=dt)

    res_empty_ct = make_fetch_result(headers={"content-type": "   "})
    with pytest.raises(UnsupportedSnapshotError, match="Missing or empty Content-Type"):
        store.store(res_empty_ct, fetched_at=dt)


# 43. no arbitrary response headers stored
def test_no_arbitrary_response_headers_stored(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result(
        headers={
            "content-type": "text/html",
            "etag": "12345",
            "server": "Apache",
            "x-powered-by": "PHP",
        }
    )
    rec = store.store(res, fetched_at=dt)

    meta_json = json.loads(rec.metadata_path.read_text(encoding="utf-8"))
    assert set(meta_json.keys()) == {"byteLength", "mediaType", "sha256"}

    manifest_entry = store.read_manifest()[0]
    assert "etag" not in manifest_entry
    assert "server" not in manifest_entry
    assert "x-powered-by" not in manifest_entry


# 44. Set-Cookie never stored
def test_set_cookie_never_stored(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result(
        headers={
            "content-type": "text/html",
            "set-cookie": "sessionid=SECRET123; Secure; HttpOnly",
        }
    )
    rec = store.store(res, fetched_at=dt)

    meta_text = rec.metadata_path.read_text(encoding="utf-8")
    assert "SECRET123" not in meta_text
    assert "set-cookie" not in meta_text.lower()

    manifest_text = rec.manifest_path.read_text(encoding="utf-8")
    assert "SECRET123" not in manifest_text
    assert "set-cookie" not in manifest_text.lower()


# 45. no machine absolute path in manifest
def test_no_machine_absolute_path_in_manifest(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result()
    store.store(res, fetched_at=dt)

    entry = store.read_manifest()[0]
    storage_path = entry["storagePath"]
    assert not storage_path.startswith("/")
    assert not storage_path.startswith("C:")
    assert not storage_path.startswith("\\")
    assert storage_path.startswith("html/")


# 46. immutable result models
def test_immutable_result_models(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    rec = store.store(make_fetch_result(), fetched_at=dt)

    with pytest.raises(FrozenInstanceError):
        rec.sha256 = "mutate"  # type: ignore[misc]

    with pytest.raises(FrozenInstanceError):
        rec.content_metadata.sha256 = "mutate"  # type: ignore[misc]


# 47. no DB use
def test_no_db_use(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    store.store(make_fetch_result(), fetched_at=dt)

    # Ensure no sqlite databases were created anywhere in storage_root
    db_files = list(tmp_path.rglob("*.db")) + list(tmp_path.rglob("*.sqlite*"))
    assert len(db_files) == 0


# 48. no network use
def test_no_network_use(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    import socket

    def guard(*args: object, **kwargs: object) -> None:
        raise AssertionError("Network socket called unexpectedly!")

    monkeypatch.setattr(socket, "socket", guard)

    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    rec = store.store(make_fetch_result(), fetched_at=dt)
    assert rec.sha256 is not None


# 49. tests use tmp_path
def test_tests_use_tmp_path(tmp_path: Path) -> None:
    assert tmp_path.exists()
    assert tmp_path.is_dir()
    repo_data = Path("/home/dev/bit-mesra-web-modernization/data/crawl")
    assert not repo_data.exists() or len(list(repo_data.rglob("*"))) == 0


# Extra: helper methods and edge cases
def test_has_body_and_get_body(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    raw = b"<html>helper test</html>"
    rec = store.store(make_fetch_result(body=raw), fetched_at=dt)

    assert store.has_body(rec.sha256) is True
    dummy_sha = "0" * 64
    assert store.has_body(dummy_sha) is False
    assert store.get_body(rec.sha256) == raw

    meta = store.get_metadata(rec.sha256)
    assert meta.byte_length == len(raw)
    assert meta.media_type == "text/html"
    assert meta.sha256 == rec.sha256


def test_get_body_not_found(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dummy_sha = "a" * 64
    with pytest.raises(FileNotFoundError):
        store.get_body(dummy_sha)


def test_canonicalize_fetched_at_fraction() -> None:
    dt = datetime(2026, 9, 23, 12, 0, 0, 123456, tzinfo=UTC)
    assert canonicalize_fetched_at(dt) == "2026-09-23T12:00:00.123456Z"


def test_canonicalize_fetched_at_non_datetime() -> None:
    with pytest.raises(SnapshotStoreError, match="must be a datetime"):
        canonicalize_fetched_at("not-a-datetime")  # type: ignore[arg-type]


# --- CRAWL-010A Integrity Hardening Tests ---


def test_valid_sha256_accepted() -> None:
    assert validate_sha256("a" * 64) == "a" * 64
    assert validate_sha256("0" * 64) == "0" * 64
    canonical = "0123456789abcdef" * 4
    assert validate_sha256(canonical) == canonical


def test_empty_sha_rejected() -> None:
    with pytest.raises(InvalidSnapshotHashError):
        validate_sha256("")


def test_63_char_sha_rejected() -> None:
    with pytest.raises(InvalidSnapshotHashError):
        validate_sha256("0" * 63)


def test_65_char_sha_rejected() -> None:
    with pytest.raises(InvalidSnapshotHashError):
        validate_sha256("0" * 65)


def test_uppercase_sha_rejected() -> None:
    with pytest.raises(InvalidSnapshotHashError):
        validate_sha256("A" * 64)
    with pytest.raises(InvalidSnapshotHashError):
        validate_sha256("0123456789ABCDEF" * 4)


def test_non_hex_sha_rejected() -> None:
    with pytest.raises(InvalidSnapshotHashError):
        validate_sha256("g" * 64)
    with pytest.raises(InvalidSnapshotHashError):
        validate_sha256("z" * 64)


def test_slash_path_like_sha_rejected() -> None:
    with pytest.raises(InvalidSnapshotHashError):
        validate_sha256("a/b")
    with pytest.raises(InvalidSnapshotHashError):
        validate_sha256("a" * 30 + "/" + "b" * 33)


def test_backslash_sha_rejected() -> None:
    with pytest.raises(InvalidSnapshotHashError):
        validate_sha256(r"a\b")
    with pytest.raises(InvalidSnapshotHashError):
        validate_sha256("a" * 30 + "\\" + "b" * 33)


def test_dot_dot_traversal_sha_rejected() -> None:
    with pytest.raises(InvalidSnapshotHashError):
        validate_sha256("../etc/passwd")
    with pytest.raises(InvalidSnapshotHashError):
        validate_sha256("../../escape")


def test_whitespace_sha_rejected() -> None:
    with pytest.raises(InvalidSnapshotHashError):
        validate_sha256(" " + "a" * 63)
    with pytest.raises(InvalidSnapshotHashError):
        validate_sha256("a" * 63 + " ")
    with pytest.raises(InvalidSnapshotHashError):
        validate_sha256("a" * 32 + " " + "a" * 31)


def test_invalid_hash_blocked_in_has_body(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    with pytest.raises(InvalidSnapshotHashError):
        store.has_body("../etc/passwd")
    with pytest.raises(InvalidSnapshotHashError):
        store.has_body("not-a-hash")
    with pytest.raises(InvalidSnapshotHashError):
        store.has_body("A" * 64)


def test_invalid_hash_blocked_in_get_body(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    with pytest.raises(InvalidSnapshotHashError):
        store.get_body("../../escape")
    with pytest.raises(InvalidSnapshotHashError):
        store.get_body("A" * 64)
    with pytest.raises(InvalidSnapshotHashError):
        store.get_body("")


def test_invalid_hash_blocked_in_get_metadata(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    with pytest.raises(InvalidSnapshotHashError):
        store.get_metadata("not-a-hash")
    with pytest.raises(InvalidSnapshotHashError):
        store.get_metadata("g" * 64)
    with pytest.raises(InvalidSnapshotHashError):
        store.get_metadata("../escape")


def test_canonical_existing_metadata_accepted(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result(body=b"<html>Canonical Metadata OK</html>")

    rec1 = store.store(res, fetched_at=dt)
    rec2 = store.store(res, fetched_at=dt)
    assert rec1.sha256 == rec2.sha256
    assert rec2.deduplicated_body is True


def test_same_json_with_changed_whitespace_rejected(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result(body=b"<html>Whitespace Mutate Test</html>")

    rec = store.store(res, fetched_at=dt)
    # Reformat JSON with 4-space indent instead of canonical 2-space
    parsed = json.loads(rec.metadata_path.read_text(encoding="utf-8"))
    bad_ws_json = json.dumps(parsed, indent=4) + "\n"
    rec.metadata_path.write_text(bad_ws_json, encoding="utf-8")

    with pytest.raises(SnapshotIntegrityError, match="exact canonical"):
        store.store(res, fetched_at=dt)


def test_same_json_with_changed_key_ordering_rejected(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result(body=b"<html>Order Mutate Test</html>")

    rec = store.store(res, fetched_at=dt)
    # Unsorted keys: sha256 first, then byteLength, then mediaType
    bad_order_json = (
        '{\n  "sha256": "'
        + rec.sha256
        + '",\n  "byteLength": '
        + str(len(res.body))
        + ',\n  "mediaType": "text/html"\n}\n'
    )
    rec.metadata_path.write_text(bad_order_json, encoding="utf-8")

    with pytest.raises(SnapshotIntegrityError, match="exact canonical"):
        store.store(res, fetched_at=dt)


def test_metadata_missing_eof_newline_rejected(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path, run_id="run-001")
    dt = datetime(2026, 9, 23, 12, 0, 0, tzinfo=UTC)
    res = make_fetch_result(body=b"<html>EOF Newline Test</html>")

    rec = store.store(res, fetched_at=dt)
    # Strip the trailing newline
    no_newline = rec.metadata_path.read_text(encoding="utf-8").rstrip("\n")
    rec.metadata_path.write_text(no_newline, encoding="utf-8")

    with pytest.raises(SnapshotIntegrityError, match="exact canonical"):
        store.store(res, fetched_at=dt)
