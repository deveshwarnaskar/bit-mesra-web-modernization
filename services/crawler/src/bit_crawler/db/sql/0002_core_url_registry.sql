CREATE TABLE crawl_runs (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    started_at TEXT,
    finished_at TEXT,
    status TEXT NOT NULL,
    config_json TEXT NOT NULL,
    notes TEXT,
    CHECK (id > 0),
    CHECK (
        status IN (
            'created',
            'running',
            'completed',
            'failed',
            'cancelled',
            'review_required'
        )
    )
);

CREATE TABLE urls (
    id INTEGER PRIMARY KEY,
    raw_url TEXT NOT NULL,
    normalized_url TEXT NOT NULL UNIQUE,
    scheme TEXT NOT NULL,
    host TEXT NOT NULL,
    path TEXT NOT NULL,
    query TEXT NOT NULL DEFAULT '',
    classification TEXT NOT NULL DEFAULT 'unknown',
    crawl_state TEXT NOT NULL DEFAULT 'pending',
    http_status INTEGER,
    content_type TEXT,
    final_url TEXT,
    content_hash TEXT,
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    fetched_at TEXT,
    fetch_count INTEGER NOT NULL DEFAULT 0,
    error_code TEXT,
    error_detail TEXT,
    CHECK (id > 0),
    CHECK (
        classification IN (
            'unknown',
            'page',
            'document',
            'asset',
            'external_reference',
            'external_service',
            'protected_service',
            'legacy_template_junk_candidate',
            'malformed',
            'other'
        )
    ),
    CHECK (
        crawl_state IN (
            'pending',
            'queued',
            'fetching',
            'fetched',
            'failed_retryable',
            'failed_terminal',
            'excluded',
            'review_required'
        )
    ),
    CHECK (fetch_count >= 0),
    CHECK (http_status IS NULL OR (http_status >= 100 AND http_status <= 599))
);

CREATE TABLE discoveries (
    id INTEGER PRIMARY KEY,
    url_id INTEGER NOT NULL,
    crawl_run_id INTEGER,
    source_type TEXT NOT NULL,
    source_ref TEXT NOT NULL DEFAULT '',
    parent_url_id INTEGER,
    discovered_raw_url TEXT NOT NULL,
    discovered_at TEXT NOT NULL,
    CHECK (id > 0),
    CHECK (
        source_type IN (
            'official_sitemap',
            'recon_outlink_export',
            'homepage_manual_seed',
            'crawler_internal_link',
            'redirect_destination',
            'manual_review_seed'
        )
    ),
    FOREIGN KEY (url_id) REFERENCES urls(id),
    FOREIGN KEY (crawl_run_id) REFERENCES crawl_runs(id),
    FOREIGN KEY (parent_url_id) REFERENCES urls(id)
);

CREATE UNIQUE INDEX idx_discoveries_unique_event
ON discoveries (
    url_id,
    COALESCE(crawl_run_id, 0),
    source_type,
    source_ref,
    COALESCE(parent_url_id, 0),
    discovered_raw_url
);

CREATE INDEX idx_urls_host ON urls (host);
CREATE INDEX idx_urls_path ON urls (path);
CREATE INDEX idx_urls_classification ON urls (classification);
CREATE INDEX idx_urls_crawl_state ON urls (crawl_state);
CREATE INDEX idx_urls_http_status ON urls (http_status);

CREATE INDEX idx_discoveries_url_id ON discoveries (url_id);
CREATE INDEX idx_discoveries_parent_url_id ON discoveries (parent_url_id);
CREATE INDEX idx_discoveries_crawl_run_id ON discoveries (crawl_run_id);
CREATE INDEX idx_discoveries_source_type ON discoveries (source_type);