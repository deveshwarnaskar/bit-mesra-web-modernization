# Gate 3 — Formal Closure and Final Evidence Freeze (2026-09-26)

**Closure Decision**: `GATE 3 CLOSED / PASS`
**Date**: 2026-09-26
**Closure Ticket**: ARCH-012
**Base Commit**: `fe121e9249cf0eb02146b684a9b67acfbdfaab55` (origin/main, PR #56)
**Author Identity**: deveshwarnaskar <deveshwarnaskar3@gmail.com>

---

## 1. Closure decision

Gate 3 (Full Discovery Inventory) of the BIT Mesra web modernization project is formally declared **CLOSED / PASS** on 2026-09-26.

This milestone is achieved following:
1. Complete mechanical exhaustion of the discovery crawl queue (`remaining_work = 0`).
2. Complete passage of all automated evidence consistency checks (`bit-crawler validate-gate3`: **9/9 checks passed, 0 failed, 0 error codes**).
3. Comprehensive presentation of discovery evidence in the durable owner packet (`docs/history/GATE3_OWNER_REVIEW_2026-09-26.md`).
4. Explicit, high-level review and sign-off by the human project owner accepting all items (A–K) of the decision matrix.
5. Establishment of the frozen evidence SHA-256 hash manifest.

Closure ticket ARCH-012 records this durable governance decision and formally activates Gate 4 planning.

---

## 2. Mechanical evidence

The automated Gate-3 discovery run (`gate3-2026-09-26`) executed under strict crawl safety constraints (0.5 req/sec, concurrency 1, GET/HEAD only, robots-compliant, no private authentication, no recursive external crawling, no bulk media download) and produced complete, verified discovery metrics:

| Metric | Final Count | Status / Verification Note |
| :--- | :--- | :--- |
| **Total registered URLs** | **22,091** | Comprehensive legacy estate inventory in SQLite DB |
| **Remaining active work** | **0** | `pending (0) + queued (0) + fetching (0) + failed_retryable (0)` |
| **Fetched HTML pages** | 2,475 | Stored as immutable HTML snapshots with metadata sidecars |
| **Pending** | 0 | Queue fully exhausted |
| **Queued** | 0 | Queue fully exhausted |
| **Fetching** | 0 | Zero in-flight requests |
| **Failed retryable** | 0 | Fully exhausted under CRAWL-017E retry budget |
| **Failed terminal (404)** | 1,000 | Dead legacy links returning HTTP 404; quarantined for Gate 5 mapping |
| **Review required** | 629 | Decomposed: 340 HTTP 500 + 278 redirects + 11 unexpected binary MIME |
| **Excluded URLs** | 17,987 | Register-only documents/assets, external, protected, or template junk |
| **Documents registered** | 6,195 | 5,926 PDF, 145 DOCX, 72 DOC, 31 XLSX, 15 PPTX, 6 XLS (all excluded from auto-download) |
| **Static assets registered** | 1,439 | 1,031 JPG, 203 PNG, 185 JPEG, 12 JS, 6 CSS, 2 GIF (excluded from bulk fetch) |
| **External references/services** | 4,881 | 4,559 external_reference + 322 external_service across 762 hosts |
| **Protected services** | 5 | All 5 excluded from crawling; zero fetched (`fetch_count = 0`) |
| **Template junk candidates** | 5,402 | Quarantined in database and reports; zero fetched |
| **Provenance missing** | 0 | `provenance_completeness.csv` has 0 data rows; 100% provenance |
| **Unfetched candidates** | 0 | `unfetched_candidates.csv` has 0 data rows |
| **Reports present** | 13 / 13 | All 13 required CSV/JSON evidence reports generated and validated |
| **Queue exhausted** | Yes | Fully verified by status and validator commands |

### Validator Result
- Command: `bit-crawler validate-gate3 --db ... --reports-dir ...`
- Result: **PASS** (9/9 automated checks passed, 0 failed, failure codes: none).

---

## 3. Human owner acceptance

On 2026-09-26, the human project owner explicitly reviewed the Gate 3 owner packet (`docs/history/GATE3_OWNER_REVIEW_2026-09-26.md`) and approved closing Gate 3.

### Acceptance of Decision Matrix (A–K)
The human owner accepted all 11 points of the review matrix:
- **A. Terminal 404 Evidence**: 1,000 broken links accepted as legacy evidence quarantined for Gate 5 mapping.
- **B. Retry-Exhausted 500 Evidence**: 340 persistent server errors accepted as legacy application failure evidence.
- **C. Redirect Evidence**: 278 HTTP 307/301 redirects accepted as Gate 5 URL-mapping inputs without spidering.
- **D. Binary/Media Review**: 11 unexpected MIME types (ZIP, MP4, RAR) accepted as media assets.
- **E. Protected Services Excluded**: All 5 protected services confirmed excluded from crawl and migration content.
- **F. External Dependencies**: 4,881 external links across 762 hosts confirmed as external references/services.
- **G. Route-Family Inventory**: 113 route families (25 known, 88 unknown covering 530 URLs; 0 unknown classification) accepted as sufficient discovery evidence.
- **H. Template Junk Quarantine**: 5,402 template junk candidates accepted as quarantine evidence.
- **I. Reconnaissance Import Issues**: 36 reconnaissance anomalies in `malformed_review.csv` acknowledged.
- **J. CMS.aspx Page Follow-up**: Manual content review requirement acknowledged as editorial task, not crawler defect.
- **K. Gate 3 Final Acceptance**: Overall Gate-3 discovery evidence package accepted as complete and accurate.

> [!NOTE]
> Owner approval accepts this matrix as sufficient to close Gate 3, while preserving later Gate-5 URL-by-URL migration decisions. It does not waive later migration review and does not imply detailed URL migration mapping is already finished.

### Mandatory Product Constraints Restated by Owner
Simultaneously with Gate 3 approval, the human owner restated three mandatory product constraints governing Gate 4 and beyond:
1. **No Public-Content Loss or Shortening**:
   - The new website and mobile app must not omit public information or silently shorten official BIT Mesra text.
   - Modernization may reorganize layout, visual hierarchy, navigation, accessibility, motion/animation, and responsive presentation.
   - Official public information must remain complete and traceable to source evidence.
   - Later migration or editing may only remove or quarantine content when evidence proves it is broken, template junk, protected, external, or when an authorized, reviewed migration decision explicitly directs it.
2. **Mobile App is a First-Class Deliverable**:
   - The Expo/React Native mobile application is a core deliverable and a major part of the modernization pitch, not an optional afterthought.
   - It must consume the exact same normalized public-content source of truth as the web application.
   - No independent mobile crawling or duplicated institutional facts are permitted.
3. **Official ERP is the Primary Authenticated Student Destination**:
   - Official destination URL: `https://erpportal.bitmesra.ac.in/`
   - Future web and mobile interfaces will feature prominent entry points / deep links for Student Login / ERP.
   - The modernization must **NOT** collect ERP credentials, imitate the ERP login form, scrape authenticated ERP pages, or proxy private ERP sessions.
   - ERP remains an external/protected system; prominent deep-linking is allowed and desired, while public website/app sections remain fully visible alongside it.

---

## 4. Evidence freeze

All Gate-3 discovery runtime artifacts are permanently frozen on disk outside the git repository.

### Runtime paths
- **Runtime root**: `/home/dev/bit-mesra-runtime/gate3-2026-09-26`
- **Final SQLite database**: `/home/dev/bit-mesra-runtime/gate3-2026-09-26/crawler.db`
- **Final reports directory**: `/home/dev/bit-mesra-runtime/gate3-2026-09-26/reports`
- **Frozen operator status output**: `/home/dev/bit-mesra-runtime/gate3-2026-09-26/FINAL_STATUS_OUTPUT.txt`
- **Frozen operator validator output**: `/home/dev/bit-mesra-runtime/gate3-2026-09-26/FINAL_VALIDATE_GATE3_OUTPUT.txt`

### SHA-256 Hash Manifest
A cryptographic SHA-256 manifest of the final evidence was generated outside the git repository:
- **Manifest path**: `/home/dev/bit-mesra-runtime/gate3-2026-09-26/FINAL_EVIDENCE_SHA256SUMS.txt`
- **Manifest SHA-256 checksum**: `6d685a1595ab4492d9312cde52db3f838156458a98df4671aba24312d33c2edc`

### Key Artifact Hashes
| File | SHA-256 Checksum |
| :--- | :--- |
| `crawler.db` | `ae5113ce9b218995f8e4b7edb2a1937dfba0a2fc9f7694508a09e827d21a0f21` |
| `FINAL_STATUS_OUTPUT.txt` | `3539b7ef218d4282b1c56933a78728fdcfef07506406c7c40070afc5360212e1` |
| `FINAL_VALIDATE_GATE3_OUTPUT.txt` | `f49893b13ffacf50faaee930b4fc7317e0ce2e93e1ee72c7ff9b2eaf4bea44d4` |
| `reports/summary.json` | `b46555a5e1cb3c28fa52e214f97ffda7e0a2b214ec7bd616309684eb26971bc5` |
| `reports/failures.csv` | `4be1f48c37fcaf6d6675196e4f2f660c4e30afc6005c67c70b716e3eb348f263` |
| `reports/malformed_review.csv` | `d868d093f3b655d64e2d3a754b06986a4503e3e61ed2397f30e224705b03a565` |
| `reports/documents.csv` | `8b5b704207588f70b8a9a151779e6e2d13ae0f40734bde9ea829ae96c3fa7b56` |
| `reports/assets.csv` | `5780fb2d4a792e724cecb1e1e8fc623520fb3f833ca78d674ea4b82635511259` |
| `reports/external_hosts.csv` | `b3d153a196ef693465bc07bcb91d0fce03c5140176acfe527f3c465f1e3cc869` |
| `reports/protected_services.csv` | `49ef44b740393c8b57a28a5f0fd9c96ec1ef6195f3d94340bc26e363879d27b1` |
| `reports/provenance_completeness.csv` | `1c00ba9c07b02005b242e8df48ccc724a98011e66a76992e323d36fa70157e0a` |
| `reports/route_families.csv` | `9f2b2e147cde6e991909a771cdb04a0d4c1e802fce7d6a4593a4fc08e6529860` |
| `reports/statuses.csv` | `d2157731941ff7ea094cf7c1ff20defd37971ce2b132131c2108ff7600e82776` |
| `reports/template_junk_candidates.csv` | `d59f4251d98a27c1e173763d47bd849f296583f14edeaae84677561b1bbd8571` |
| `reports/unfetched_candidates.csv` | `fcd7930a3f7fa4717fbb9969cedcb36d0c686205d846a0ebb5f314089a22c7ee` |
| `reports/discovered_urls.csv` | `4236f0a26ae159fdf768e1ba80f3ad3d982e90e784487a20f0f982606caf7f5c` |

> [!IMPORTANT]
> In accordance with repository data policy, the 107 MB SQLite database, raw snapshot payloads, and runtime reports are **NOT** committed into Git. The frozen hash manifest anchors all evidence permanently and deterministically.

---

## 5. Frozen Gate-3 outputs allowed to inform Gate 4

Per the project `EXECUTION_BIBLE.md`, the frozen Gate-3 discovery outputs may inform Gate 4 design strictly within the following boundaries:
1. **Route-family taxonomy**: The 113 route families in `route_families.csv` define the target surface for extractor specialization.
2. **Representative raw HTML fixtures**: Frozen snapshots in `/home/dev/bit-mesra-runtime/gate3-2026-09-26/snapshots` serve as offline test fixtures for parser and extractor unit tests.
3. **Selector evidence**: Discovered HTML patterns inform selector definitions for structured content extraction.
4. **Known document and link patterns**: Downloadable document patterns (.pdf, .docx, etc.) and asset links inform normalized media references.
5. **High-frequency malformed patterns**: Quarantined patterns inform extraction sanitization and error handling.
6. **Route-specific extraction priorities**: Extraction development proceeds in priority order based on institutional importance and URL volume (Department, Program, Faculty, News, Notice).

---

## 6. What remains unresolved by design

The following items are preserved as unresolved discovery evidence by design and do not block Gate-3 closure:
- **1,000 terminal 404s**: Preserved in `failures.csv` for Gate 5 URL-by-URL migration mapping.
- **340 retry-exhausted 500s**: Preserved in `failures.csv` as legacy server faults for Gate 5 disposition.
- **278 redirects (259 x 307, 19 x 301)**: Preserved as migration ledger inputs without blind recursive crawl.
- **11 binary/media items**: Preserved in `review_required` for reclassification during Gate 5 migration.
- **5 protected services**: Confirmed excluded from crawling and kept separate from public migration data.
- **4,881 external references/services**: Preserved as external dependencies and excluded from internal content.
- **88 unknown route-family labels (530 URLs)**: Preserved as taxonomy mapping backlog for Gate 5; URL classification is 100% complete (`unknown = 0`).
- **cms.aspx follow-up**: Preserved for manual human content review during editorial migration.

None of these items reopen Gate 3 unless post-closure evidence demonstrates underlying inventory corruption.

---

## 7. Gate 4 activation

With the approval of the human owner and the recording of this closure document, **Gate 4 is AUTHORIZED TO BEGIN** once pull request ARCH-012 merges into `main`.

### Next execution sequence
1. **CONTRACT-002**: Evidence-backed core entity schemas (Department, Program, Faculty, News, Notice).
2. **CONTRACT-003**: Normalized snapshot envelope and versioning contracts.
3. **CRAWL-018**: Extractor framework and base extraction contracts.
4. **Route-specific extractors**: As DAG dependencies permit (Department, Faculty, etc.).
5. **Frontend/Mobile alignment**: Web and mobile fixture adapters (`MOB-003`) aligned to reviewed shared contracts. Mobile work must not race shared contract edits.

> [!NOTE]
> None of the Gate-4 tickets listed above are implemented within ARCH-012. Gate 4 is authorized to begin, but execution remains strictly sequential under individual, reviewed tickets.

---

## 8. Product invariants entering Gate 4

All future architecture, contract, extraction, web, and mobile tickets must strictly adhere to the following product invariants:
1. **Lossless / Full Public-Content Preservation**: No public text, official announcements, faculty credentials, or program details may be silently omitted or abbreviated.
2. **Source and Provenance Fidelity**: Every normalized entity and rendered page must maintain complete provenance tracing back to its raw snapshot and source URL.
3. **Single Normalized Source for Web and Mobile**: Web and mobile platforms must consume the identical normalized contract and content payload.
4. **Mobile App is First-Class**: The mobile application is a primary deliverable with feature and content parity, not a secondary wrapper.
5. **Official ERP as Prominent External Destination**:
   - Primary destination: `https://erpportal.bitmesra.ac.in/`
   - Prominently accessible via web and mobile navigation shells.
   - Strictly no credential handling, no scraping behind login, and no proxying of private sessions.
6. **No Fake Authentication / Security Preservation**: Protected services remain external; no unauthorized login emulation.
7. **Accessibility and Quality Standards**: Modern visual, motion, and layout enhancements must preserve accessibility (WCAG 2.1 AA) and never compromise content completeness.

---

## 9. Recovery rule

In case of session interruption, stream disconnect, or context loss:
- Git commit history on GitHub, this closure document, and the frozen SHA-256 hash manifest (`FINAL_EVIDENCE_SHA256SUMS.txt`) are the sole durable authorities for project state.
- Conversational chat history is volatile and non-authoritative.
