-- MechPath: Automated Mechanical Engineering Jobs & Internship Portal
-- Compatible with PostgreSQL (Supabase Free Tier) and mirrored in SQLite (local/CI)

CREATE TABLE IF NOT EXISTS companies (
    id              SERIAL PRIMARY KEY,
    slug            TEXT UNIQUE NOT NULL,
    name            TEXT NOT NULL,
    industry        TEXT NOT NULL,
    country_hq      TEXT,
    website_url     TEXT,
    careers_url     TEXT NOT NULL,
    logo_url        TEXT,
    source_type     TEXT NOT NULL,          -- smartrecruiters | greenhouse | lever | workday | arbeitnow | ashby | oracle_hcm | official_page
    source_endpoint TEXT,
    is_target_list  BOOLEAN DEFAULT TRUE,
    is_active       BOOLEAN DEFAULT TRUE,
    last_checked_at TIMESTAMPTZ,
    last_status     TEXT,
    last_job_count  INTEGER DEFAULT 0,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS jobs (
    id                    SERIAL PRIMARY KEY,
    external_id           TEXT,
    dedup_hash            TEXT UNIQUE NOT NULL,
    company_slug          TEXT NOT NULL REFERENCES companies(slug) ON DELETE CASCADE,
    company_name          TEXT NOT NULL,
    company_logo_url      TEXT,
    industry              TEXT NOT NULL,
    title                 TEXT NOT NULL,
    normalized_role       TEXT NOT NULL,       -- Internship | GET | Design & CAD | Manufacturing & Production | Quality | R&D | Automotive & Aerospace | Thermal & HVAC | Maintenance & Project | General Mechanical
    category_tags         JSONB DEFAULT '[]'::jsonb,
    location              TEXT NOT NULL,
    country               TEXT,
    is_india              BOOLEAN DEFAULT FALSE,
    work_mode             TEXT,                -- Onsite | Hybrid | Remote | Not specified
    job_type              TEXT NOT NULL,       -- Internship | Full-Time | Graduate Engineer Trainee | Graduate Apprentice | Co-op
    experience_level      TEXT,
    experience_years_min  NUMERIC,
    experience_years_max  NUMERIC,
    graduation_years      JSONB DEFAULT '[]'::jsonb,
    degree_requirement    TEXT,
    branch_requirement    TEXT,
    min_cgpa_or_pct       TEXT,
    backlog_restriction   TEXT,
    internship_duration   TEXT,
    expected_joining_date TEXT,
    application_deadline  DATE,
    posted_at             TIMESTAMPTZ,
    discovered_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_verified_at      TIMESTAMPTZ,
    eligibility_status    TEXT NOT NULL,       -- Eligible | Potentially eligible | Not eligible | Eligibility not specified
    eligibility_reasons   JSONB DEFAULT '[]'::jsonb,
    relevance_score       INTEGER DEFAULT 0,
    status                TEXT NOT NULL DEFAULT 'active', -- active | expired | unverified | flagged
    is_verified           BOOLEAN DEFAULT FALSE,
    http_status           INTEGER,
    apply_url             TEXT NOT NULL,
    source_url            TEXT NOT NULL,
    source_type           TEXT NOT NULL,
    summary               TEXT,
    raw_description       TEXT,
    is_new                BOOLEAN DEFAULT TRUE,
    created_at            TIMESTAMPTZ DEFAULT NOW(),
    updated_at            TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
CREATE INDEX IF NOT EXISTS idx_jobs_company_slug ON jobs(company_slug);
CREATE INDEX IF NOT EXISTS idx_jobs_eligibility ON jobs(eligibility_status);
CREATE INDEX IF NOT EXISTS idx_jobs_job_type ON jobs(job_type);
CREATE INDEX IF NOT EXISTS idx_jobs_is_india ON jobs(is_india);
CREATE INDEX IF NOT EXISTS idx_jobs_discovered_at ON jobs(discovered_at DESC);
CREATE INDEX IF NOT EXISTS idx_jobs_deadline ON jobs(application_deadline);

CREATE TABLE IF NOT EXISTS discovery_runs (
    id                  SERIAL PRIMARY KEY,
    started_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at         TIMESTAMPTZ,
    status              TEXT NOT NULL,         -- running | success | partial_success | failed
    sources_attempted   INTEGER DEFAULT 0,
    sources_succeeded   INTEGER DEFAULT 0,
    sources_failed      INTEGER DEFAULT 0,
    raw_jobs_fetched    INTEGER DEFAULT 0,
    relevant_jobs_found INTEGER DEFAULT 0,
    new_jobs_added      INTEGER DEFAULT 0,
    duplicates_skipped  INTEGER DEFAULT 0,
    expired_marked      INTEGER DEFAULT 0,
    links_verified      INTEGER DEFAULT 0,
    errors_json         JSONB DEFAULT '[]'::jsonb
);

CREATE TABLE IF NOT EXISTS listing_reports (
    id          SERIAL PRIMARY KEY,
    job_id      INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    reason      TEXT NOT NULL,
    details     TEXT,
    reporter_ip TEXT,
    status      TEXT DEFAULT 'open',
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS email_subscriptions (
    id               SERIAL PRIMARY KEY,
    email            TEXT UNIQUE NOT NULL,
    frequency        TEXT NOT NULL DEFAULT 'daily', -- daily | weekly
    india_only       BOOLEAN DEFAULT FALSE,
    role_preferences JSONB DEFAULT '[]'::jsonb,
    is_active        BOOLEAN DEFAULT TRUE,
    created_at       TIMESTAMPTZ DEFAULT NOW()
);

-- Public read-only Row Level Security for Supabase
ALTER TABLE companies ENABLE ROW LEVEL SECURITY;
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE discovery_runs ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Public read companies" ON companies FOR SELECT USING (true);
CREATE POLICY "Public read jobs" ON jobs FOR SELECT USING (true);
CREATE POLICY "Public read discovery runs" ON discovery_runs FOR SELECT USING (true);
