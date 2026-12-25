CREATE TABLE IF NOT EXISTS generation_by_source (
    year            INTEGER NOT NULL,
    source          TEXT    NOT NULL,
    generation_twh  REAL    NOT NULL CHECK (generation_twh >= 0),
    capacity_gw     REAL,
    source_name     TEXT,
    PRIMARY KEY (year, source)
);

CREATE TABLE IF NOT EXISTS policy_targets (
    target_year        INTEGER PRIMARY KEY,
    renewables_share   REAL NOT NULL,  -- 0.25 = 25%
    note               TEXT
);

INSERT OR REPLACE INTO policy_targets VALUES
    (2030, 0.25, 'Uzbekistan renewables target; see docs/methodology.md on definitions');

CREATE TABLE IF NOT EXISTS comparison_by_country (
    country         TEXT    NOT NULL,  -- Uzbekistan/Kazakhstan/Germany/World
    year            INTEGER NOT NULL,
    source          TEXT    NOT NULL,
    generation_twh  REAL    NOT NULL CHECK (generation_twh >= 0),
    source_name     TEXT,
    PRIMARY KEY (country, year, source)
);
