-- ============================================================
-- YOUTUBE KNOWLEDGE BASE SCHEMA
-- Supabase (PostgreSQL + pgvector)
-- ============================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- ============================================================
-- CORE TABLES
-- ============================================================

-- Niches/Topics
CREATE TABLE niches (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL UNIQUE,           -- 'ai', 'business', 'marketing'
  description TEXT,
  created_at TIMESTAMPTZ DEFAULT now()
);

-- YouTube Channels
CREATE TABLE channels (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  niche_id UUID REFERENCES niches(id),
  name TEXT NOT NULL,
  youtube_id TEXT UNIQUE NOT NULL,     -- UCxxxxxxx
  youtube_url TEXT,
  active BOOLEAN DEFAULT true,
  keyword_filter TEXT[],               -- Optional: only process videos matching these
  created_at TIMESTAMPTZ DEFAULT now()
);

-- Videos & Transcripts
CREATE TABLE videos (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  channel_id UUID REFERENCES channels(id),
  video_id TEXT NOT NULL,              -- YouTube video ID (11 chars)
  title TEXT,
  description TEXT,
  published_at TIMESTAMPTZ,
  duration_seconds INT,
  transcript TEXT,
  transcript_status TEXT DEFAULT 'pending'
    CHECK (transcript_status IN ('pending', 'ok', 'missing', 'disabled', 'error', 'non_english', 'too_short')),
  last_scraped TIMESTAMPTZ,
  processed BOOLEAN DEFAULT false,
  created_at TIMESTAMPTZ DEFAULT now(),

  UNIQUE(channel_id, video_id)
);

-- ============================================================
-- NUGGETS (Extracted Insights)
-- ============================================================

CREATE TABLE nuggets (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  video_id UUID REFERENCES videos(id),
  niche_id UUID REFERENCES niches(id),

  -- Core insight
  insight TEXT NOT NULL,
  category TEXT CHECK (category IN ('workflow', 'production', 'funnel', 'tool', 'strategy')),

  -- Evidence span (for "prove it")
  evidence_text TEXT,                  -- Exact excerpt from transcript
  evidence_start_char INT,
  evidence_end_char INT,
  source_timestamp TEXT,               -- "12:34" format if available

  -- Business context (Hormozi-style)
  applies_to TEXT CHECK (applies_to IN (
    'thumbnail', 'offer', 'landing_page', 'script', 'email',
    'ad', 'pricing', 'hiring', 'workflow', 'studio'
  )),
  metric TEXT CHECK (metric IN (
    'CTR', 'CVR', 'AOV', 'CAC', 'RPM', 'retention',
    'time_saved', 'revenue', 'engagement'
  )),
  change_type TEXT CHECK (change_type IN ('test', 'tweak', 'overhaul', 'discovery')),
  expected_impact TEXT,

  -- Scoring (split for precision)
  actionability_score INT CHECK (actionability_score BETWEEN 1 AND 10),
    -- "Can I do this tomorrow?"
  credibility_score INT CHECK (credibility_score BETWEEN 1 AND 10),
    -- "Direct experience + evidence quality"

  -- Source tracking
  creator TEXT,
  is_first_hand BOOLEAN DEFAULT false,

  -- Search vectors
  embedding vector(1536),              -- OpenAI text-embedding-3-small
  fts tsvector GENERATED ALWAYS AS (to_tsvector('english', insight)) STORED,

  -- Dedupe
  dedupe_hash TEXT UNIQUE,             -- hash(normalized_insight + creator + video_id + evidence_span)

  created_at TIMESTAMPTZ DEFAULT now()
);

-- ============================================================
-- CLAIMS LAYER (Validation + Contradiction Detection)
-- ============================================================

-- Canonical assertions tracked over time
CREATE TABLE claims (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  statement TEXT NOT NULL,             -- Normalized assertion
  category TEXT,
  claim_type TEXT DEFAULT 'descriptive'
    CHECK (claim_type IN ('descriptive', 'causal')),
    -- descriptive: "Hormozi uses 3-point lighting"
    -- causal: "3-point lighting increases CTR by 20%"
  first_seen_at TIMESTAMPTZ DEFAULT now(),
  status TEXT DEFAULT 'active'
    CHECK (status IN ('active', 'superseded', 'disputed')),
  created_at TIMESTAMPTZ DEFAULT now()
);

-- Evidence linking claims to nuggets
CREATE TABLE claim_evidence (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  claim_id UUID REFERENCES claims(id),
  nugget_id UUID REFERENCES nuggets(id),
  video_id UUID REFERENCES videos(id),
  confidence_score INT CHECK (confidence_score BETWEEN 1 AND 10),
  is_first_hand BOOLEAN DEFAULT false,
  supports BOOLEAN DEFAULT true,       -- true = supports, false = contradicts
  created_at TIMESTAMPTZ DEFAULT now()
);

-- ============================================================
-- DIGESTS (Weekly Newsletters)
-- ============================================================

CREATE TABLE digests (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  niche_id UUID REFERENCES niches(id),
  week_of DATE NOT NULL,
  title TEXT,
  content TEXT,                        -- Markdown formatted
  nugget_ids UUID[],                   -- References to included nuggets
  sent_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ DEFAULT now(),

  UNIQUE(niche_id, week_of)
);

-- ============================================================
-- PIPELINE RUNS (Reproducibility + Debugging)
-- ============================================================

CREATE TABLE pipeline_runs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  started_at TIMESTAMPTZ DEFAULT now(),
  finished_at TIMESTAMPTZ,
  command TEXT NOT NULL,               -- 'ingest', 'extract', 'digest'
  params JSONB,                        -- {channel_id, days, niche, etc.}
  counts JSONB,                        -- {videos_found, transcripts_ok, nuggets_created}
  errors JSONB,                        -- [{error, video_id, message}]
  status TEXT DEFAULT 'running'
    CHECK (status IN ('running', 'completed', 'failed', 'partial'))
);

-- ============================================================
-- INDEXES
-- ============================================================

-- Vector search (IVFFlat for cost-effective similarity)
CREATE INDEX nuggets_embedding_idx ON nuggets
  USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- Full-text search
CREATE INDEX nuggets_fts_idx ON nuggets USING gin(fts);

-- Common queries
CREATE INDEX videos_channel_id_idx ON videos(channel_id);
CREATE INDEX videos_processed_idx ON videos(processed) WHERE processed = false;
CREATE INDEX nuggets_video_id_idx ON nuggets(video_id);
CREATE INDEX nuggets_niche_id_idx ON nuggets(niche_id);
CREATE INDEX nuggets_category_idx ON nuggets(category);
CREATE INDEX claim_evidence_claim_id_idx ON claim_evidence(claim_id);

-- ============================================================
-- HYBRID SEARCH FUNCTION (RRF)
-- ============================================================

CREATE OR REPLACE FUNCTION hybrid_search(
  query_text TEXT,
  query_embedding vector(1536),
  match_count INT DEFAULT 10,
  niche_filter UUID DEFAULT NULL,
  rrf_k INT DEFAULT 60
)
RETURNS TABLE (
  id UUID,
  insight TEXT,
  category TEXT,
  creator TEXT,
  evidence_text TEXT,
  actionability_score INT,
  credibility_score INT,
  score FLOAT
) AS $$
WITH semantic AS (
  SELECT n.id, ROW_NUMBER() OVER (ORDER BY n.embedding <=> query_embedding) AS rank
  FROM nuggets n
  WHERE (niche_filter IS NULL OR n.niche_id = niche_filter)
  ORDER BY n.embedding <=> query_embedding
  LIMIT match_count * 2
),
keyword AS (
  SELECT n.id, ROW_NUMBER() OVER (ORDER BY ts_rank(n.fts, websearch_to_tsquery(query_text)) DESC) AS rank
  FROM nuggets n
  WHERE n.fts @@ websearch_to_tsquery(query_text)
    AND (niche_filter IS NULL OR n.niche_id = niche_filter)
  LIMIT match_count * 2
),
rrf AS (
  SELECT
    COALESCE(s.id, k.id) AS id,
    COALESCE(1.0 / (rrf_k + s.rank), 0) + COALESCE(1.0 / (rrf_k + k.rank), 0) AS score
  FROM semantic s
  FULL OUTER JOIN keyword k ON s.id = k.id
)
SELECT
  n.id,
  n.insight,
  n.category,
  n.creator,
  n.evidence_text,
  n.actionability_score,
  n.credibility_score,
  r.score
FROM rrf r
JOIN nuggets n ON n.id = r.id
ORDER BY r.score DESC
LIMIT match_count;
$$ LANGUAGE SQL;

-- ============================================================
-- HELPER FUNCTIONS
-- ============================================================

-- Get recent nuggets for digest
CREATE OR REPLACE FUNCTION get_weekly_nuggets(
  p_niche_id UUID,
  p_week_start DATE,
  p_limit INT DEFAULT 20
)
RETURNS TABLE (
  id UUID,
  insight TEXT,
  category TEXT,
  creator TEXT,
  video_title TEXT,
  actionability_score INT,
  credibility_score INT
) AS $$
SELECT
  n.id,
  n.insight,
  n.category,
  n.creator,
  v.title as video_title,
  n.actionability_score,
  n.credibility_score
FROM nuggets n
JOIN videos v ON n.video_id = v.id
WHERE n.niche_id = p_niche_id
  AND n.created_at >= p_week_start
  AND n.created_at < p_week_start + INTERVAL '7 days'
ORDER BY (n.actionability_score + n.credibility_score) DESC
LIMIT p_limit;
$$ LANGUAGE SQL;
