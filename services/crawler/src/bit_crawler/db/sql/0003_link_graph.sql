CREATE TABLE links (
    id INTEGER PRIMARY KEY,
    source_url_id INTEGER NOT NULL,
    destination_raw TEXT NOT NULL,
    destination_url_id INTEGER,
    anchor_text TEXT,
    rel TEXT,
    target TEXT,
    is_internal INTEGER NOT NULL,
    discovered_at TEXT NOT NULL,
    CHECK (id > 0),
    CHECK (is_internal IN (0, 1)),
    FOREIGN KEY (source_url_id) REFERENCES urls(id),
    FOREIGN KEY (destination_url_id) REFERENCES urls(id)
);

CREATE INDEX idx_links_source_url_id ON links (source_url_id);
CREATE INDEX idx_links_destination_url_id ON links (destination_url_id);
CREATE INDEX idx_links_is_internal ON links (is_internal);
