# Gate 3 — Final Owner Review Packet (2026-09-26)

**Run ID**: `gate3-2026-09-26`
**State**: `MECHANICAL PASS / READY FOR OWNER REVIEW / GATE 3 NOT YET CLOSED`
**Author Identity**: deveshwarnaskar <deveshwarnaskar3@gmail.com>

---

## 1. Scope and authority

This document constitutes the durable human-owner review packet for Gate 3 (Full Discovery Inventory) of the BIT Mesra web modernization project.

### Authoritative runtime and repository references
- **Run ID**: `gate3-2026-09-26`
- **Runtime root**: `/home/dev/bit-mesra-runtime/gate3-2026-09-26`
- **Final SQLite database**: `/home/dev/bit-mesra-runtime/gate3-2026-09-26/crawler.db`
- **Final reports directory**: `/home/dev/bit-mesra-runtime/gate3-2026-09-26/reports`
- **Frozen operator outputs**:
  - `/home/dev/bit-mesra-runtime/gate3-2026-09-26/FINAL_STATUS_OUTPUT.txt`
  - `/home/dev/bit-mesra-runtime/gate3-2026-09-26/FINAL_VALIDATE_GATE3_OUTPUT.txt`
- **Base commit**: Merged `origin/main` at `816df4a1cfd84c847e3b1ff19738b72351b4ed82` (PR #55).

### Hierarchy of authority
In accordance with project governance:
1. Git commit history, GitHub pull requests, CI check results, and on-disk runtime files are authoritative.
2. AI chat transcripts, agent logs, and volatile UI states are non-authoritative supporting context only.
3. This packet is derived directly from the final exhausted reports (`summary.json`, `failures.csv`, `malformed_review.csv`, `documents.csv`, `assets.csv`, `route_families.csv`, `template_junk_candidates.csv`, `provenance_completeness.csv`, `unfetched_candidates.csv`) and the frozen operator outputs.

---

## 2. Mechanical result

The automated Gate-3 live discovery pipeline has reached full exhaustion and passed all mechanical validation checks:

- **Queue exhausted**: Yes (`remaining_work = 0`, `pending = 0`, `queued = 0`, `fetching = 0`)
- **Readiness status**: `READY_FOR_GATE3_REVIEW`
- **Remaining active work**: 0
- **Retryable failures**: 0 (`failed_retryable = 0`)
- **Provenance gaps**: 0 (`provenance_missing_count = 0`)
- **Reports present**: 13 of 13 required report artifacts present; missing reports: none
- **Validator execution**: `bit-crawler validate-gate3` result is **PASS**
  - Checks passed: 9/9
  - Checks failed: 0
  - Failure codes: none
  - Exact validator output:
    > "Mechanical Gate-3 evidence checks passed. Human evidence review is still required before Gate 3 may be closed or Gate 4 started."

> [!IMPORTANT]
> **Mechanical Pass Only**: This is a mechanical verification result. Gate 3 is **NOT** marked complete or closed. Project governance strictly requires final evidence reports to be reviewed, verified, and accepted by the human owner before Gate 3 can be marked complete/closed or Gate 4 activated.

---

## 3. Final estate summary

Authoritative metrics extracted from `summary.json` and `crawler.db`:

| Metric | Count | Description |
| :--- | :--- | :--- |
| **Total registered URLs** | **22,091** | Total URLs discovered and cataloged in the SQLite database |
| **Excluded URLs** | 17,987 | Out-of-scope, register-only documents/assets, external, protected, or template junk |
| **Fetched HTML pages** | 2,475 | HTML pages successfully fetched and snapshotted with immutable sidecars |
| **Failed terminal (404)** | 1,000 | Dead legacy links returning HTTP 404 client error |
| **Review required** | 629 | URLs quarantined for review (500 retries, redirects, unexpected content types) |
| **Failed retryable** | 0 | Active retries remaining (exhausted to 0 under CRAWL-017E budget) |
| **Pending / Queued / Fetching** | 0 | Queue work remaining |
| **Remaining work** | **0** | Active crawl work remaining (`pending + queued + fetching + failed_retryable`) |
| **Broken HTTP responses** | 1,340 | Combined HTTP 404 (1,000) and HTTP 500 (340) error responses |
| **External hosts** | 762 | Distinct external hostnames referenced by discovered URLs |
| **Route families** | 113 | 25 known families + 88 unknown legacy family clusters covering 530 URLs |
| **Provenance missing** | 0 | Discovered URLs lacking parent discovery provenance |
| **Unfetched candidates** | 0 | In-scope candidate pages registered but not fetched |

### Breakdown by URL classification (`classification_counts`)

| Classification | Count | Description |
| :--- | :--- | :--- |
| `document` | 6,195 | Downloadable documents (PDF, DOCX, DOC, XLSX, PPTX, XLS) |
| `legacy_template_junk_candidate` | 5,402 | URLs identified as legacy navigation/calendar template duplication |
| `external_reference` | 4,559 | External web links referenced by BIT pages (academic, scholarly, citation) |
| `page` | 4,104 | Internal HTML page URLs |
| `asset` | 1,439 | Static media/design assets (JPG, PNG, JPEG, JS, CSS, GIF) |
| `external_service` | 322 | External service links (social media, Google Forms/Docs, third-party portals) |
| `other` | 65 | Internal non-page/miscellaneous endpoints |
| `protected_service` | 5 | Authentication/admin/protected resources (all excluded, 0 fetched) |
| `malformed` | 0 | Malformed internal URLs in database |
| `unknown` | 0 | URLs with unknown classification |
| **Total** | **22,091** | Sum of all classification categories |

### Breakdown by crawl state (`crawl_state_counts`)

| Crawl State | Count |
| :--- | :--- |
| `excluded` | 17,987 |
| `fetched` | 2,475 |
| `failed_terminal` | 1,000 |
| `review_required` | 629 |
| `failed_retryable` | 0 |
| `pending` | 0 |
| `queued` | 0 |
| `fetching` | 0 |
| **Total** | **22,091** |

---

## 4. Review-required inventory

The 629 `review_required` rows in `crawler.db` and `failures.csv` decompose exactly into three deterministic categories:
$$\text{Review Required } (629) = 340 \text{ (retry\_exhausted)} + 278 \text{ (redirects)} + 11 \text{ (unexpected\_content\_type)}$$

| Category & Error Code | HTTP Status | Count | Evidence Meaning & Path Concentrations | Safe Current State | Recommended Owner Disposition (Advisory) | Owner Approval |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `retry_exhausted` | HTTP 500 | 340 | Persistent internal server errors on legacy server after 3 scheduler claims (initial + 2 retries).<br>**Top paths**: `edudepartment` (93), `Show` (42), `Visit_Other_Department_9910` (35), `Notice_Details-98826688` (28), `search` (24), `Visit_Department_Page` (24), `Show_Content_Section` (22), `Show_Other_Department` (13), `BIT_News` (9), `Show_Department_Section` (7), `Other-Department` (6), `Show_Content` (6), `Display_My_Profile_00983KKj893L` (5), `Show_Admission_Page` (3), `Show_Brochure_Details` (3), `Visit_Faculty_Page99856_997` (3), `cms.aspx` (2), plus small tail. | Quarantined in `REVIEW_REQUIRED`; no further network requests; state frozen in `failures.csv`. | `SERVER_ERROR_LEGACY` / Quarantine for Gate 5 migration mapping (treat as legacy application failure, do not resurrect dead server faults). | [ ] |
| `http_redirect` | HTTP 307 | 259 | Temporary redirects encountered. The crawler intentionally did not follow redirects to preserve crawl safety and scope boundaries.<br>**Top paths**: `edudepartment` (119), `course` (39), `Other-Department-Pages` (24), `content` (13), `Show` (12), `show` (9), `publication` (5), `Show_Events` (5), `Visit_Other_Department_9910` (4), `Display_My_Profile_00983KKj893L` (4), `search` (3), plus small tail. | Quarantined in `REVIEW_REQUIRED`; redirects preserved as migration ledger inputs. | `REDIRECT` / Defer destination resolution to Gate 5 URL mapping without blind spidering. | [ ] |
| `http_redirect` | HTTP 301 | 19 | Permanent redirects encountered.<br>**Top paths**: `Other-Department-Pages` (3), plus small tail across various departmental paths. | Quarantined in `REVIEW_REQUIRED`; preserved in failure ledger. | `REDIRECT` / Defer mapping to Gate 5 URL migration table. | [ ] |
| `unexpected_content_type` | HTTP 200 | 11 | HTTP 200 responses returning binary payloads (8 ZIP, 2 MP4, 1 RAR) instead of expected HTML at page URLs.<br>Discovered under `UploadedDocuments` paths. | Quarantined in `REVIEW_REQUIRED`; binary payloads isolated and not corrupted by HTML parsers. | `MEDIA_BINARY_ASSET` / Reclassify for asset archival during Gate 5 migration. | [ ] |

> [!NOTE]
> All recommended disposition categories above are **advisory evidence dispositions** prepared for the human owner. They are not autonomous institutional decisions.

---

## 5. Terminal 404 inventory

- **Count**: 1,000 URLs in `failed_terminal` state.
- **HTTP status**: HTTP 404 (Client Error / Not Found).
- **Evidence interpretation**: These URLs represent discovered references (hyperlinks in legacy pages, outdated menus, or legacy relative links) pointing to endpoints that no longer exist on the BIT Mesra web server.
- **Recommended disposition**: `BROKEN_LEGACY` / Quarantine for Gate 5 migration mapping.
- **Boundary rule**: These rows remain explicit evidence of dead legacy links. They must be preserved in the migration ledger rather than silently deleted, allowing Gate 5 to configure appropriate 404 handling or redirects.
- **Owner decision**:
  - [ ] Accept 1,000 terminal 404 URLs as explicit broken legacy evidence quarantined for Gate 5 migration mapping.
  - *(Note: URL-by-URL migration decisions will be performed during Gate 5; no claim is made that the individual URL migration ledger is already finished).*

---

## 6. Final protected-service inventory (All five)

In accordance with strict crawl safety rules, all protected services were excluded from crawling and fetching. Exactly 5 protected services exist in the database, all in state `EXCLUDED`:

| # | URL | Crawl State | Exclusion Reasons | Fetch Count |
| :-: | :--- | :--- | :--- | :-: |
| 1 | `https://erpportal.bitmesra.ac.in/login.htm` | `excluded` | `disallowed_subdomain`, `protected_service` | 0 |
| 2 | `https://bitmesra.ac.in/UploadedDocuments/admictcell/files/sophos_client_win/client_auth_agent.rar` | `excluded` | `protected_service` | 0 |
| 3 | `http://erpportal.bitmesra.ac.in/login.htm` | `excluded` | `disallowed_subdomain`, `protected_service` | 0 |
| 4 | `https://erpportal.bitmesra.ac.in/login.htm;jsessionid=CA2DC8BA1FF38008CCE421A0043865EC` | `excluded` | `disallowed_subdomain`, `protected_service` | 0 |
| 5 | `https://archive.bitmesra.ac.in/Login_To_Apply_Online_8939KKjy8390kl-0o009K?advno=GO/RECTT/2025/DOC-MO` | `excluded` | `disallowed_subdomain`, `protected_service` | 0 |

### Verification notes
- **Zero fetched**: No protected-service URL was fetched (`fetch_count = 0`). No authentication barriers were probed, no credentials submitted, and no private data accessed.
- **CRAWL-017D resolution**: The earlier false positive classification of `https://bitmesra.ac.in/UploadedDocuments/admince/files/ERP.pdf` was successfully corrected by CRAWL-017D; it is properly cataloged as a public document and is NOT present in this protected inventory.
- **Owner decision**:
  - [ ] Confirm all five protected services remain excluded from public crawling and from migration content.

---

## 7. External references and services

Discovered external estate:
- **Total external URLs**: 4,881
  - `external_reference`: 4,559
  - `external_service`: 322
- **External hostnames**: 762 distinct external hosts

### Key external domains
- **Scholarly & Citation references** (`external_reference`): `doi.org`, `link.springer.com`, `scholar.google.com`, `sciencedirect.com`, `ieeexplore.ieee.org`, `nature.com`, `ncbi.nlm.nih.gov`, `researchgate.net`.
- **External services & platforms** (`external_service`): `youtube.com`, `instagram.com`, `linkedin.com`, `facebook.com`, `twitter.com`, `forms.gle`, `docs.google.com`.

### Scope boundary
External references and services were identified via outbound links on BIT Mesra pages. In accordance with crawl safety rules, they were cataloged as register-only evidence and excluded from recursive crawling (`crawl_state = excluded`). None were fetched or cloned. They will not be ingested as BIT-owned content.

- **Owner decision**:
  - [ ] Confirm 4,881 external links across 762 hosts are accepted as external dependency evidence and excluded from internal migration content.

---

## 8. Documents, assets, and media inventory

### Documents (6,195 rows in `documents.csv`)
All 6,195 document URLs were registered with metadata and excluded from automatic body download (`crawl_state = excluded`).

| Extension | Count | Description |
| :--- | :--- | :--- |
| `.pdf` | 5,926 | Adobe Portable Document Format |
| `.docx` | 145 | Microsoft Word (OpenXML) |
| `.doc` | 72 | Legacy Microsoft Word |
| `.xlsx` | 31 | Microsoft Excel (OpenXML) |
| `.pptx` | 15 | Microsoft PowerPoint (OpenXML) |
| `.xls` | 6 | Legacy Microsoft Excel |
| **Total** | **6,195** | |

### Static assets (1,439 rows in `assets.csv`)
Static web design and media assets registered and excluded from bulk fetching:

| Extension | Count | Description |
| :--- | :--- | :--- |
| `.jpg` | 1,031 | JPEG Image |
| `.png` | 203 | PNG Image |
| `.jpeg` | 185 | JPEG Image |
| `.js` | 12 | Legacy JavaScript script file |
| `.css` | 6 | Legacy CSS stylesheet |
| `.gif` | 2 | GIF Image |
| **Total** | **1,439** | |

### Unexpected content-type review items (11 rows)
Eleven URLs registered as candidate pages returned HTTP 200 with binary/archive or video MIME types instead of HTML. The crawler safely intercepted them and moved them to `REVIEW_REQUIRED`:

| Format | URL | Current State | Reason |
| :--- | :--- | :--- | :--- |
| `ZIP` | `https://bitmesra.ac.in/UploadedDocuments/admictcell/files/sophos_client_android/ClientAuth_CA.zip` | `review_required` | `unexpected_content_type` |
| `ZIP` | `https://bitmesra.ac.in/UploadedDocuments/pratyush_869/files/CIF/CIF.zip` | `review_required` | `unexpected_content_type` |
| `ZIP` | `https://bitmesra.ac.in/UploadedDocuments/pratyush_869/files/Transport/Transport.zip` | `review_required` | `unexpected_content_type` |
| `ZIP` | `https://bitmesra.ac.in/UploadedDocuments/pratyush_869/files/Classroom.zip` | `review_required` | `unexpected_content_type` |
| `ZIP` | `https://bitmesra.ac.in//UploadedDocuments/pratyush_869/files/ISRE2019/Reports.zip` | `review_required` | `unexpected_content_type` |
| `ZIP` | `https://bitmesra.ac.in/UploadedDocuments/pratyush_869/files/Library/Library.zip` | `review_required` | `unexpected_content_type` |
| `ZIP` | `https://bitmesra.ac.in/UploadedDocuments/admincivil/files/CEE_Teachers'%20Feedback.zip` | `review_required` | `unexpected_content_type` |
| `ZIP` | `https://bitmesra.ac.in/UploadedDocuments/adminlib/files/E-Books%20Pearson%20elibrary.zip` | `review_required` | `unexpected_content_type` |
| `MP4` | `https://bitmesra.ac.in/UploadedDocuments/user_adminunivpoly/Videos/Videosd740000404164b7a9c688f269f088fc3_Unifesto_25_01.mp4` | `review_required` | `unexpected_content_type` |
| `MP4` | `https://bitmesra.ac.in/UploadedDocuments/adminjaipur/files/A%20Quick%20Pictorial%20View%20of%20the%20BIT%20Jaipur%20Campus.mp4` | `review_required` | `unexpected_content_type` |
| `RAR` | `https://bitmesra.ac.in/UploadedDocuments/deanugpg/files/Location%20Plan.rar` | `review_required` | `unexpected_content_type` |

- Prior read-only verification confirmed zero crawler defects: these items are legitimate binary media files linked from public pages, safely protected from HTML parsing.
- **Owner decision**:
  - [ ] Accept document (6,195) and asset (1,439) inventories, and confirm treatment of the 11 binary/media unexpected-content items as media assets for Gate 5 disposition.

---

## 9. Route-family review

### Taxonomy summary
- **Total route families**: 113 rows in `route_families.csv`.
- **Known route families**: 25.
- **Unknown route-family labels**: 88 rows, covering a total of 530 URLs.

> [!NOTE]
> **Taxonomy vs. Classification Clarification**: "Unknown" route family is strictly a route pattern clustering label in `route_families.csv`. It does **NOT** mean URL classification is unknown. In `summary.json`, `classification_counts.unknown == 0`. Every one of the 530 URLs has a defined classification (`page`, `document`, `asset`, or `excluded`). Unknown route-family labels are an inventory taxonomy concern for Gate 5 migration mapping, not a crawl completeness failure.

### Largest unknown route families (>= 22 URLs)
- `Visit_Other_Department_9910`: 39 URLs
- `Notice_Details-98826688`: 29 URLs
- `Visit_Department_Page`: 28 URLs
- `ShowOth_Pages`: 24 URLs
- `Show_Content_Section`: 24 URLs
- `announcement`: 23 URLs
- `mega`: 23 URLs
- `MainSite_Pages`: 22 URLs
- `Other-Department-pages`: 22 URLs
- `Tender`: 22 URLs
- `UserControl`: 22 URLs
- `department`: 22 URLs
- `naps`: 22 URLs
- `other-department-pages`: 22 URLs
- `visit-Other-Department`: 22 URLs

### Offline AI-prepared route-family review suggestions
Prior offline evidence analysis produced the following advisory recommendations:

| Route Family | Suggested Disposition | Rationale | Status |
| :--- | :--- | :--- | :---: |
| `Email_Application` | `PUBLIC_CONTENT_ROUTE` | Departmental email request / application form content. | **ADVISORY / NOT OWNER-APPROVED** |
| `MainSite_Pages` | `TEMPLATE_OR_JUNK` | Repetitive navigation wrapper templates. | **ADVISORY / NOT OWNER-APPROVED** |
| `mega` | `PUBLIC_CONTENT_ROUTE` | Mega-menu content containers with public links. | **ADVISORY / NOT OWNER-APPROVED** |
| `naps` | `TEMPLATE_OR_JUNK` | National Apprenticeship Scheme placeholder templates. | **ADVISORY / NOT OWNER-APPROVED** |
| `ppadmin` | `BROKEN_OR_MALFORMED_ROUTE` | Malformed departmental admin paths. | **ADVISORY / NOT OWNER-APPROVED** |
| `cms.aspx` | `STILL_REQUIRES_HUMAN_PAGE_CONTENT_REVIEW` | Legacy ASP.NET CMS shell; requires direct human inspection of rendered content. | **ADVISORY / NOT OWNER-APPROVED** |

- **cms.aspx note**: `cms.aspx` (2 instances in HTTP 500) requires manual page-content inspection by the owner to decide whether the underlying content is obsolete or migratable. This is an editorial review requirement, not a crawler defect.
- **Owner decision**:
  - [ ] Confirm route-family inventory (113 families, 25 known, 88 unknown covering 530 URLs) is accepted as sufficient Gate-3 discovery evidence, deferring detailed route-by-route migration mapping to Gate 5.

---

## 10. Template junk candidates

- **Candidate count**: 5,402 URLs cataloged in `template_junk_candidates.csv`.
- **Classification**: `legacy_template_junk_candidate` (`crawl_state = excluded`).
- **Nature**: URLs generated by legacy CMS template repetition, empty query parameters, calendar navigation loops, and redundant ASP.NET view controls.
- **Evidence preservation**: These URLs are quarantined in the SQLite database and evidence reports rather than deleted. This ensures full auditability so that no legitimate content page is inadvertently lost during migration.
- **Owner decision**:
  - [ ] Accept quarantine evidence treatment of 5,402 template junk candidates, preserving them in audit ledgers while excluding them from new content migration.

---

## 11. Recon and malformed review

- **Total rows in `malformed_review.csv`**: 665 rows
  - `db_url`: 629 rows (matches the 629 database `review_required` rows)
  - `recon_import_issue`: 36 rows (import/syntax anomalies identified during initial pre-crawl reconnaissance)
- **Database classification**: Internal database `classification_counts.malformed == 0`. All 36 reconnaissance import issues are explicitly preserved in `malformed_review.csv` for audit traceability.
- **Owner decision**:
  - [ ] Acknowledge explicit visibility of 36 reconnaissance import anomalies preserved in `malformed_review.csv`.

---

## 12. Provenance and completeness

- **Provenance missing count**: **0**
  - `provenance_completeness.csv` contains zero data rows. Every single registered URL in `crawler.db` has recorded discovery depth, parent URL, and discovery timestamp.
- **Unfetched candidate count**: **0**
  - `unfetched_candidates.csv` contains zero data rows. Every in-scope registered URL was evaluated, filtered, fetched, or quarantined.
- **Report completeness**: All 13 Gate-3 reports are fully generated and consistent with SQLite database tables.
- **Validator result**: All 9 automated checks in `validate-gate3` passed with zero failures.

---

## 13. OWNER DECISION MATRIX

This decision matrix must be reviewed and confirmed by the human project owner. All items are currently **PENDING**:

- [ ] **A. Terminal 404 Evidence**: Accept 1,000 terminal 404 URLs as explicit broken legacy evidence quarantined for Gate 5 migration mapping.
- [ ] **B. Retry-Exhausted 500 Evidence**: Accept 340 retry-exhausted HTTP 500 URLs as legacy server-side error evidence quarantined for Gate 5 migration mapping.
- [ ] **C. Redirect Evidence**: Accept 278 redirect URLs (259 x 307, 19 x 301) as Gate 5 URL-mapping evidence without recursive following.
- [ ] **D. Binary / Media Review**: Accept 11 unexpected content-type URLs (8 ZIP, 2 MP4, 1 RAR) as binary/media assets rather than HTML crawler failures.
- [ ] **E. Protected Services Excluded**: Confirm all 5 protected services remain excluded from public content crawling and migration content.
- [ ] **F. External Dependencies**: Confirm 4,881 external links across 762 hosts are accepted as external dependency evidence and excluded from internal migration content.
- [ ] **G. Route-Family Inventory**: Accept the 113 route-family inventory (25 known, 88 unknown covering 530 URLs; 0 unknown classification) as sufficient Gate-3 evidence, deferring detailed route-by-route migration mapping to Gate 5.
- [ ] **H. Template Junk Quarantine**: Accept 5,402 template junk candidates as quarantine evidence, preserving them in audit ledgers rather than deleting them.
- [ ] **I. Reconnaissance Import Issues**: Acknowledge explicit visibility of 36 reconnaissance import issues preserved in `malformed_review.csv`.
- [ ] **J. CMS.aspx Page Follow-up**: Acknowledge `cms.aspx` requires manual page-content inspection and does not imply a crawler defect.
- [ ] **K. Gate 3 Final Acceptance**: Accept the overall Gate-3 evidence package as complete and accurate.

> [!CAUTION]
> **Owner Review Pending**: None of the above boxes are pre-checked. Gate 3 is NOT complete and Gate 3 is NOT closed until the human owner executes the formal review sign-off.

---

## 14. Gate-close rule

**Strict Governance Requirement**:
Only after the human owner explicitly reviews and signs off on the decision matrix above may a **SEPARATE state-update ticket** mark Gate 3 closed/PASS, freeze final evidence, and activate Gate 4.

No automated script, AI agent, or pull request may unilaterally mark Gate 3 closed or complete.

---

## 15. What happens after approval

Following human owner approval and the merging of the dedicated Gate-3 closure ticket:
1. Gate 3 evidence will be permanently frozen.
2. Planned next gates will be activated:
   - **CONTRACT-002**: Evidence-backed core entity schemas (Department, Program, Faculty, News, Notice).
   - **CONTRACT-003**: Normalized snapshot envelope and versioning contracts.
   - **CRAWL-018+**: Route-specific extractor implementation.
3. Until that closure ticket is merged:
   - `CONTRACT-002`, `CONTRACT-003`, and `CRAWL-018+` remain **STRICTLY BLOCKED**.
   - Frontend and mobile lanes remain strictly fixture-driven; no live/real content ingestion is permitted.
