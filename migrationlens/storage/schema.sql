CREATE SCHEMA IF NOT EXISTS migrationlens_meta;

CREATE TABLE IF NOT EXISTS migrationlens_meta.scans (
    id uuid PRIMARY KEY,
    generated_at timestamptz NOT NULL,
    code_path text NOT NULL,
    files_scanned integer NOT NULL,
    findings_count integer NOT NULL,
    readiness_score numeric(10,2),
    readiness_status text,
    schema_summary jsonb NOT NULL DEFAULT '{}'::jsonb,
    schema_impact_summary jsonb NOT NULL DEFAULT '{}'::jsonb,
    validation_summary jsonb NOT NULL DEFAULT '{}'::jsonb,
    security_summary jsonb NOT NULL DEFAULT '{}'::jsonb,
    storage_summary jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS migrationlens_meta.files (
    id bigserial PRIMARY KEY,
    scan_id uuid NOT NULL REFERENCES migrationlens_meta.scans(id) ON DELETE CASCADE,
    file_path text NOT NULL,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    UNIQUE (scan_id, file_path)
);

CREATE TABLE IF NOT EXISTS migrationlens_meta.functions (
    id bigserial PRIMARY KEY,
    scan_id uuid NOT NULL REFERENCES migrationlens_meta.scans(id) ON DELETE CASCADE,
    file_id bigint REFERENCES migrationlens_meta.files(id) ON DELETE CASCADE,
    function_name text NOT NULL,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    UNIQUE (scan_id, file_id, function_name)
);

CREATE TABLE IF NOT EXISTS migrationlens_meta.touchpoints (
    id bigserial PRIMARY KEY,
    scan_id uuid NOT NULL REFERENCES migrationlens_meta.scans(id) ON DELETE CASCADE,
    file_id bigint REFERENCES migrationlens_meta.files(id) ON DELETE CASCADE,
    function_id bigint REFERENCES migrationlens_meta.functions(id) ON DELETE SET NULL,
    line_number integer NOT NULL,
    touchpoint_type text NOT NULL,
    source_text text NOT NULL,
    context text NOT NULL DEFAULT '',
    confidence numeric(5,4) NOT NULL,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS migrationlens_meta.schema_objects (
    id bigserial PRIMARY KEY,
    scan_id uuid NOT NULL REFERENCES migrationlens_meta.scans(id) ON DELETE CASCADE,
    object_type text NOT NULL,
    object_name text NOT NULL,
    parent_name text,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS migrationlens_meta.rules (
    rule_id text PRIMARY KEY,
    category text NOT NULL,
    severity text NOT NULL,
    risk_level text NOT NULL,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS migrationlens_meta.findings (
    id bigserial PRIMARY KEY,
    scan_id uuid NOT NULL REFERENCES migrationlens_meta.scans(id) ON DELETE CASCADE,
    rule_id text NOT NULL REFERENCES migrationlens_meta.rules(rule_id),
    file_id bigint REFERENCES migrationlens_meta.files(id) ON DELETE CASCADE,
    function_id bigint REFERENCES migrationlens_meta.functions(id) ON DELETE SET NULL,
    line_number integer NOT NULL,
    category text NOT NULL,
    severity text NOT NULL,
    risk_level text NOT NULL,
    risk_score integer NOT NULL,
    confidence numeric(5,4) NOT NULL,
    pattern_text text NOT NULL,
    message text NOT NULL,
    explanation text NOT NULL,
    suggested_fix text NOT NULL,
    validation_status text NOT NULL,
    schema_mapping_confidence numeric(5,4) NOT NULL DEFAULT 0,
    touched_tables jsonb NOT NULL DEFAULT '[]'::jsonb,
    touched_columns jsonb NOT NULL DEFAULT '[]'::jsonb,
    touched_routines jsonb NOT NULL DEFAULT '[]'::jsonb,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS migrationlens_meta.fix_suggestions (
    id bigserial PRIMARY KEY,
    finding_id bigint NOT NULL REFERENCES migrationlens_meta.findings(id) ON DELETE CASCADE,
    rule_id text NOT NULL,
    original_text text NOT NULL,
    suggested_fix text NOT NULL,
    explanation text NOT NULL,
    confidence numeric(5,4) NOT NULL
);

CREATE TABLE IF NOT EXISTS migrationlens_meta.fix_validations (
    id bigserial PRIMARY KEY,
    finding_id bigint NOT NULL REFERENCES migrationlens_meta.findings(id) ON DELETE CASCADE,
    validation_status text NOT NULL,
    validation_mode text,
    validation_message text,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS migrationlens_meta.blast_radius_edges (
    id bigserial PRIMARY KEY,
    scan_id uuid NOT NULL REFERENCES migrationlens_meta.scans(id) ON DELETE CASCADE,
    source_node text NOT NULL,
    target_node text NOT NULL,
    relationship text NOT NULL
);

-- PGVECTOR_OPTIONAL_START
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS migrationlens_meta.embeddings (
    embedding_id uuid PRIMARY KEY,
    scan_id uuid REFERENCES migrationlens_meta.scans(id) ON DELETE CASCADE,
    entity_type text NOT NULL,
    entity_id text NOT NULL,
    content_hash text NOT NULL,
    embedding vector(384),
    model text,
    created_at timestamptz NOT NULL DEFAULT now(),
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb
);
-- PGVECTOR_OPTIONAL_END
