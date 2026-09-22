# BIT Mesra Reconnaissance Evidence - 2026-09-22

This document records observations from the uploaded sitemap and Screaming Frog exports. It is evidence for architecture decisions, not a final judgement on BIT's internal systems.

## Input integrity

| File | SHA-256 |
|---|---|
| `sitemap.xml` | `e59520c9cf24809f70f9d18197c6e38e0cdff42909710cf2004ea07f9a9cbadb` |
| `list_mode_export.csv` | `d94df5bf730159efa0cf8f5b9bcbdf0e3139eb497a1b72f1730e696f8f849851` |
| `internal_all.csv` | `36bb5a1d19334c903d6ea946f607bdb8483451c7817a4a5eb6a3c4fb3a98931e` |
| `external_all.csv` | `4f93e5c9d018a941ba46b761424029443b842a5c46835300a0679894b688e18e` |
| `all_outlinks.csv` | `98bd0fe495549a69614382c2df63fc893ff02e39263846bca623e553f22da056` |


## Sitemap

- Records: 190
- Unique raw locations: 187
- Populated lastmod: 34
- Empty lastmod: 156
- Clearly malformed concatenated URL records: 7
- Exact duplicated locations: 3

## Sitemap list-mode audit

- HTTP 200: 175
- HTTP 500: 8
- No response/DNS-style failure: 7
- Successful pages canonicalized to `https://www.bitmesra.ac.in/`: 153
- Pages reported indexable: 22

## Recursive sample

- Internal URLs processed: 456
- HTML: 298
- PDF: 61
- Images: 82
- JavaScript: 8
- CSS: 3
- HTTP 200: 335
- HTTP 404: 84
- HTTP 500: 12
- HTTP 502: 12
- HTTP 301: 10
- no-response/timeout: 3

Among 180 successful HTML pages in the sample, 110 were reported canonicalized to the homepage and 70 were reported indexable.

## Link graph

- Outlink rows: 32,028
- Unique destinations: 4,389
- Unique normalized main-domain destinations: 3,658
- Main-domain destinations not fetched by the limited sample: 3,206
- Main-domain destinations overlapping normalized sitemap set: 59
- Unique external destinations: 708
- Unique external hostnames: 147

## Conservative discovery classification

- Page-like candidates: 1,532
- Documents: 498
- Assets: 881
- Explicit generic-template filename candidates: 747
- Link instances pointing to that generic-template set: 2,869

## Largest route families among page-like candidates

- `edudepartment`: 494
- `show`: 187
- `Other-Department-Pages`: 172
- `content`: 149
- `course`: 85
- `view`: 55
- `achievement`: 33
- `Show_profile`: 32
- `Visit-Other-Department`: 31
- `campus`: 31
- `admission`: 24
- `publication`: 22
- `tender`: 22
- `Show_Events`: 22
- `Show`: 19
- `Show_edu_news`: 15
- `search`: 15
- `edudept`: 11
- `updates`: 10
- `downloads`: 10
- `events`: 10
- `Show_Brochure_Details`: 6
- `display`: 6
- `Content`: 5
- `Other_Department_Pages`: 5


## Interpretation constraints

- The crawler sample hit a free-tool limit and is not a complete crawl.
- Route counts represent unique discovered destination URLs after conservative normalization, not verified unique content entities.
- Template-junk matching is a candidate classification; it is evidence for review, not authority to delete pages.
- 5xx results require browser/server validation before calling the underlying content permanently broken.
- No conclusion is made here about BIT's private ERP architecture.
