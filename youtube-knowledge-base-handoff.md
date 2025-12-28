# YouTube Knowledge Base Builder — Complete Hand-Off Document

> **Purpose:** This document contains everything needed to build a YouTube transcript ingestion and insight extraction system. Use it to start a fresh Claude Code session and build the complete system.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Architecture](#2-architecture)
3. [Database Schema (Supabase)](#3-database-schema-supabase)
4. [Claude Code Skills](#4-claude-code-skills)
5. [CLI Structure](#5-cli-structure)
6. [File Structure](#6-file-structure)
7. [Nugget Extraction Prompt](#7-nugget-extraction-prompt)
8. [Tech Stack](#8-tech-stack)
9. [Build Phases](#9-build-phases)
10. [Key Decisions Log](#10-key-decisions-log)
11. [Open Items](#11-open-items)

---

## 1. Project Overview

### What We're Building

A CLI-driven pipeline that:
1. **Scrapes** YouTube transcripts from curated creator channels (5-10 channels per niche)
2. **Extracts** high-value insights ("nuggets") using LLM-powered analysis
3. **Stores** them in a searchable vector database with hybrid search (semantic + keyword)
4. **Generates** weekly newsletters in Morning Brew style
5. **Compounds** knowledge over time into a queryable intelligence system

### Core Value Proposition

Top creators (Hormozi, Mr. Beast, Cole Medin) spend millions on research. This system distills their public insights into a searchable, growing knowledge base that compounds over time.

### Initial Niches

| Niche | Focus Areas | Example Creators |
|-------|-------------|------------------|
| **AI** | Workflows, tool drops, agent builds, Claude/GPT usage | Cole Medin, Matthew Berman, David Ondrej, All About AI |
| **Business** | Funnels, thumbnails, offers, studio setups, tax strategies | Alex Hormozi, Codie Sanchez, My First Million |

### What Makes a "Nugget" Valuable

- Workflow changes from creators who actually USE the tools
- Specific techniques (e.g., "3-light setup for thumbnails")
- Strategies that cost millions to discover
- Tools, tips, breaking news, tax strategies
- Must pass the **"friend test"** — would you text this to a friend?

### Source Provenance Rule

**Every nugget must trace to a specific video + transcript span.**

No external news mixed in. If you want RSS/Twitter/arXiv later, that's a separate pipeline with a different `source_type`.

---

## 2. Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      CLAUDE CODE SKILLS                         │
│            (orchestration — tells Claude WHAT to do)            │
├─────────────────────────────────────────────────────────────────┤
│  youtube-ingest     │  Scrape channels, get transcripts        │
│  nugget-extractor   │  Extract insights from transcripts       │
│  knowledge-query    │  Search the database                     │
│  digest-generator   │  Compile weekly newsletter               │
└──────────────────────────────┬──────────────────────────────────┘
                               │ calls
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                         PYTHON CLI                              │
│           (execution — does the actual work)                    │
├─────────────────────────────────────────────────────────────────┤
│  yt-kb ingest --channel X --days 10                            │
│  yt-kb extract --niche ai                                       │
│  yt-kb search "Claude skills"                                   │
│  yt-kb digest --week 2024-12-23                                 │
└──────────────────────────────┬──────────────────────────────────┘
                               │ reads/writes
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                         SUPABASE                                │
│       pgvector (semantic) + tsvector (keyword) + RRF           │
├─────────────────────────────────────────────────────────────────┤
│  channels  │  videos  │  nuggets  │  claims  │  digests        │
└─────────────────────────────────────────────────────────────────┘
```

### Skill vs. Script Boundaries

| Layer | Responsibility |
|-------|----------------|
| **Claude (Skills)** | Extraction, normalization, summarization, claim matching |
| **Python (CLI)** | Fetching, chunking, DB writes, dedupe, retries, logging, validation |

**Rule:** Claude outputs structured JSON → Python validates → DB writes.

---

## 3. Database Schema (Supabase)

```sql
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
```

---

## 4. Claude Code Skills

### Skill 1: youtube-ingest

```markdown
---
name: youtube-ingest
description: Scrape YouTube channel videos and extract transcripts. Use when Claude needs to: add new channels to track, ingest recent videos, or refresh transcript data from YouTube creators.
---

# YouTube Ingest

## Overview

Fetches video metadata and transcripts from YouTube channels using scrapetube and youtube-transcript-api.

## Commands

### Add a channel
```bash
python -m src.cli channel add <youtube_channel_id> --name "Creator Name" --niche ai
```

### Ingest recent videos
```bash
python -m src.cli ingest --days 10 --niche ai
```

### Ingest specific channel
```bash
python -m src.cli ingest --channel "Creator Name" --days 14
```

### Full channel history
```bash
python -m src.cli ingest --channel "Creator Name" --full
```

## Output

Stores in Supabase:
- `videos` table: video_id, title, published_at, transcript, transcript_status
- Updates `last_scraped` timestamp
- Logs to `pipeline_runs` table

## Transcript Status Codes

| Status | Meaning |
|--------|---------|
| ok | Transcript successfully retrieved |
| missing | No transcript available |
| disabled | Transcripts disabled by creator |
| error | API error during fetch |
| non_english | Non-English transcript detected |
| too_short | Video under 60 seconds |

## Error Handling

- Retries 3x with exponential backoff
- Logs errors to pipeline_runs.errors
- Continues processing other videos on individual failures
```

### Skill 2: nugget-extractor

```markdown
---
name: nugget-extractor
description: Extract high-value insights (nuggets) from YouTube transcripts using LLM analysis. Use when Claude needs to: process new transcripts, extract actionable insights, or populate the knowledge base.
---

# Nugget Extractor

## Overview

LLM-powered extraction of actionable insights from raw transcripts. Outputs structured JSON with evidence spans.

## Commands

### Extract from unprocessed videos
```bash
python -m src.cli extract --niche ai
```

### Extract from specific video
```bash
python -m src.cli extract --video-id <uuid>
```

### Dry run (preview without saving)
```bash
python -m src.cli extract --niche ai --dry-run
```

## Extraction Rules

### What makes a valid nugget:

1. **Traceable**: Must link to specific transcript span (evidence_text)
2. **Actionable**: Score 7+ means "I can do this tomorrow"
3. **Credible**: First-hand experience scores higher than theory
4. **Specific**: Names, numbers, tools — not generic advice
5. **Friend test**: Would you text this to a friend?

### First-hand detection signals:
- "I", "we", "our team", "when I tried", "last week I"
- Specific results: "increased CTR by 23%"
- Tool names + personal experience

### Skip these:
- Generic advice ("work hard", "be consistent")
- Clickbait without substance
- Repeated points (dedupe via hash)

## Output Schema

```json
{
  "nuggets": [
    {
      "insight": "Use 3-point lighting with key light above eye level for thumbnail shoots",
      "category": "production",
      "evidence_text": "I switched to this 3-point setup last month and our thumbnail CTR went from 4.2 to 6.1 percent",
      "evidence_start_char": 12453,
      "evidence_end_char": 12571,
      "source_timestamp": "14:23",
      "applies_to": "thumbnail",
      "metric": "CTR",
      "change_type": "tweak",
      "expected_impact": "increase thumbnail click-through rate",
      "actionability_score": 9,
      "credibility_score": 8,
      "is_first_hand": true
    }
  ],
  "claims": [
    {
      "statement": "3-point lighting with elevated key light improves thumbnail CTR",
      "claim_type": "causal",
      "supporting_nugget_index": 0
    }
  ]
}
```

## Validation Rules

- If `claim_type = 'causal'` AND `credibility_score < 7` → flag for review
- Dedupe hash = hash(normalized_insight + creator + video_id + evidence_span)
- Skip if duplicate hash exists
```

### Skill 3: knowledge-query

```markdown
---
name: knowledge-query
description: Search the YouTube knowledge base using hybrid search (semantic + keyword). Use when Claude needs to: find insights on a topic, answer questions from the knowledge base, or research what creators have said.
---

# Knowledge Query

## Overview

Hybrid search combining semantic (vector) and keyword (full-text) search with Reciprocal Rank Fusion.

## Commands

### Search all niches
```bash
python -m src.cli search "Claude Code workflows"
```

### Search specific niche
```bash
python -m src.cli search "thumbnail optimization" --niche business
```

### Filter by category
```bash
python -m src.cli search "lighting setup" --category production
```

### Filter by creator
```bash
python -m src.cli search "offers" --creator "Alex Hormozi"
```

## Output Format

```
╭─────────────────────────────────────────────────────────────╮
│ SEARCH: "Claude Code workflows"                              │
│ Found: 7 nuggets                                             │
├─────────────────────────────────────────────────────────────┤
│ [9/8] workflow | Cole Medin                                  │
│ "I now use Claude Code with skills for all my automations.  │
│  Replaced my entire n8n setup for document processing."      │
│ Source: "Claude Code Changed Everything" @ 8:45              │
│ Evidence: "switched completely last week and haven't..."     │
├─────────────────────────────────────────────────────────────┤
│ [8/7] tool | David Ondrej                                    │
│ "The .claude/commands folder is underrated. I have 12       │
│  custom commands that save me 2 hours daily."                │
│ Source: "Hidden Claude Features" @ 15:22                     │
╰─────────────────────────────────────────────────────────────╯

[actionability/credibility] category | creator
```

## Hybrid Search Details

Uses Supabase RPC function `hybrid_search()`:
1. Semantic search via pgvector (conceptual similarity)
2. Keyword search via tsvector (exact term matching)
3. Reciprocal Rank Fusion to combine results
4. Returns top N by combined score
```

### Skill 4: digest-generator

```markdown
---
name: digest-generator
description: Generate weekly newsletter digests from extracted nuggets in Morning Brew style. Use when Claude needs to: compile weekly insights, create shareable summaries, or prepare newsletter content.
---

# Digest Generator

## Overview

Compiles weekly nuggets into a clean, scannable newsletter format inspired by Morning Brew.

## Commands

### Generate current week's digest
```bash
python -m src.cli digest --niche ai
```

### Generate specific week
```bash
python -m src.cli digest --niche ai --week 2024-12-23
```

### Preview without saving
```bash
python -m src.cli digest --niche ai --preview
```

## Newsletter Structure

```markdown
# 🧠 AI Creator Insights | Week of Dec 23, 2024

## 🔥 Top 3 This Week

### 1. [Insight headline]
**Creator** shared that [insight summary].

> "[Evidence quote]"

**Try this:** [Actionable takeaway]

---

## 💡 Quick Hits

- **Workflow**: [Creator] now uses [tool] for [task]
- **Tool**: [New tool] launched with [key feature]  
- **Strategy**: [Creator] recommends [approach] for [outcome]

---

## 📊 By Category

### Production
- [Nugget 1]
- [Nugget 2]

### Tools
- [Nugget 1]

---

## 🔗 Source Videos

| Creator | Video | Published |
|---------|-------|-----------|
| Cole Medin | [Title](url) | Dec 24 |
| Hormozi | [Title](url) | Dec 22 |

---

*Reply with what you'd like more of. See you next week.*
```

## Formatting Rules

1. **Top 3**: Highest combined (actionability + credibility) scores
2. **Quick Hits**: One-liner format, scannable
3. **By Category**: Group remaining nuggets
4. **Source Videos**: Link back for deep dives
5. **Mobile-friendly**: Short paragraphs, clear headers

## Output

- Saves to `digests` table (markdown content)
- Optionally triggers email via Resend/SendGrid (Phase 5)
```

---

## 5. CLI Structure

```bash
# Main entry point
yt-kb <command> [options]

# Channel management
yt-kb channel add <youtube_id> --name "Name" --niche ai
yt-kb channel list [--niche ai]
yt-kb channel disable <name>

# Ingestion
yt-kb ingest --days 10 [--niche ai] [--channel "Name"]
yt-kb ingest --channel "Name" --full

# Extraction
yt-kb extract [--niche ai] [--video-id uuid] [--dry-run]

# Search
yt-kb search "query" [--niche ai] [--category workflow] [--creator "Name"] [--limit 10]

# Digest
yt-kb digest [--niche ai] [--week 2024-12-23] [--preview]

# Pipeline
yt-kb run --niche ai --days 7  # Full pipeline: ingest → extract → (optional digest)

# Utilities
yt-kb status                    # Show DB stats, recent runs
yt-kb validate --video-id uuid  # Check extraction quality
```

---

## 6. File Structure

```
youtube-knowledge-base/
├── pyproject.toml
├── .env.example
├── README.md
│
├── src/
│   ├── __init__.py
│   ├── cli.py                     # Typer CLI entry point
│   ├── config.py                  # Settings, env vars, Supabase client
│   │
│   ├── db/
│   │   ├── __init__.py
│   │   ├── supabase.py            # Supabase client wrapper
│   │   ├── schema.sql             # Full schema (copy from above)
│   │   └── migrations/            # Future schema changes
│   │
│   ├── ingest/
│   │   ├── __init__.py
│   │   ├── scraper.py             # scrapetube wrapper
│   │   ├── transcripts.py         # youtube-transcript-api wrapper
│   │   └── pipeline.py            # Orchestrates ingest flow
│   │
│   ├── extract/
│   │   ├── __init__.py
│   │   ├── prompts.py             # LLM extraction prompts
│   │   ├── extractor.py           # Main extraction logic
│   │   ├── chunker.py             # Transcript chunking (simple, not Docling)
│   │   └── embeddings.py          # OpenAI embedding generation
│   │
│   ├── search/
│   │   ├── __init__.py
│   │   └── hybrid.py              # Hybrid search interface
│   │
│   ├── digest/
│   │   ├── __init__.py
│   │   ├── templates.py           # Newsletter templates
│   │   └── generator.py           # Compile weekly digest
│   │
│   └── utils/
│       ├── __init__.py
│       ├── hashing.py             # Dedupe hash generation
│       └── logging.py             # Pipeline run logging
│
├── skills/                        # Claude Code Skills
│   ├── youtube-ingest/
│   │   └── SKILL.md
│   ├── nugget-extractor/
│   │   └── SKILL.md
│   ├── knowledge-query/
│   │   └── SKILL.md
│   └── digest-generator/
│       └── SKILL.md
│
└── tests/
    ├── test_ingest.py
    ├── test_extract.py
    └── test_search.py
```

---

## 7. Nugget Extraction Prompt

```
You are an expert insight extractor. Your job is to find high-value, actionable nuggets from YouTube transcripts.

## Input
- Transcript text from a YouTube video
- Creator name
- Video metadata (title, published date)

## Your Task
Extract discrete insights ("nuggets") that meet these criteria:

### Inclusion Criteria
1. **Specific**: Contains names, numbers, tools, or concrete techniques
2. **Actionable**: Reader could implement this tomorrow (score 7+ on actionability)
3. **Credible**: Based on direct experience OR specific analysis of someone's method
4. **Novel**: Not generic advice like "be consistent" or "work hard"

### First-Hand Signals (higher credibility)
- Pronouns: "I", "we", "our team", "when I tried"
- Results: "increased by X%", "saved Y hours"
- Specifics: tool names + personal workflow

### Second-Hand Signals (medium credibility)
- "Hormozi does X because..."
- "If you look at MrBeast's thumbnails, you'll notice..."
- Analysis with specific evidence

### Skip These
- Generic advice without specifics
- Clickbait statements without substance
- Promotional content for their own products
- Repeated points from earlier in transcript

## Output Format

Return JSON only. No markdown, no explanation.

```json
{
  "nuggets": [
    {
      "insight": "Clear, actionable statement of the insight",
      "category": "workflow|production|funnel|tool|strategy",
      "evidence_text": "Exact quote from transcript proving this insight",
      "evidence_start_char": 12345,
      "evidence_end_char": 12456,
      "source_timestamp": "12:34",
      "applies_to": "thumbnail|offer|landing_page|script|email|ad|pricing|hiring|workflow|studio|null",
      "metric": "CTR|CVR|AOV|CAC|RPM|retention|time_saved|revenue|engagement|null",
      "change_type": "test|tweak|overhaul|discovery|null",
      "expected_impact": "What outcome this should produce",
      "actionability_score": 8,
      "credibility_score": 7,
      "is_first_hand": true
    }
  ],
  "claims": [
    {
      "statement": "Normalized assertion that can be tracked over time",
      "claim_type": "descriptive|causal",
      "supporting_nugget_index": 0
    }
  ]
}
```

## Scoring Guide

### Actionability (1-10)
- 10: Step-by-step instructions I can follow right now
- 7-9: Clear technique, might need minor research
- 4-6: General direction, needs significant adaptation
- 1-3: Conceptual only, not implementable

### Credibility (1-10)
- 10: First-hand with specific metrics
- 7-9: First-hand experience OR detailed analysis with evidence
- 4-6: Second-hand but specific
- 1-3: Theory or hearsay

## Causal Claims Warning

If claim_type is "causal" (X causes Y), credibility_score should be 7+ or flag for review.

## Dedupe

If you see the same insight repeated, only include once with the strongest evidence.
```

---

## 8. Tech Stack

| Layer | Technology | Why |
|-------|------------|-----|
| **YouTube Scraping** | `scrapetube` | No API key, gets all video IDs |
| **Transcripts** | `youtube-transcript-api` | No browser, handles auto-generated |
| **Database** | Supabase (PostgreSQL + pgvector) | Already paying, hybrid search native |
| **Embeddings** | OpenAI `text-embedding-3-small` | 1536 dims, good quality/cost ratio |
| **LLM Extraction** | Claude API or OpenAI | Structured JSON output |
| **CLI Framework** | Typer | Clean, typed, auto-help |
| **Chunking** | Simple (600-1000 tokens) | Transcripts are clean, skip Docling |
| **Automation** | Docker + cron (Phase 5) | 12-48h intervals |
| **Email** | Resend or SendGrid (Phase 5) | Newsletter delivery |

### Dependencies (pyproject.toml)

```toml
[project]
name = "youtube-knowledge-base"
version = "0.1.0"
requires-python = ">=3.11"

dependencies = [
    "typer>=0.9.0",
    "rich>=13.0.0",
    "scrapetube>=2.5.0",
    "youtube-transcript-api>=0.6.0",
    "supabase>=2.0.0",
    "openai>=1.0.0",
    "anthropic>=0.18.0",
    "pydantic>=2.0.0",
    "python-dotenv>=1.0.0",
    "httpx>=0.25.0",
]

[project.scripts]
yt-kb = "src.cli:app"
```

---

## 9. Build Phases

### Phase 1: Foundation ✓ (Design complete)
- [x] Architecture finalized
- [x] Schema designed with constraints
- [x] Skills defined
- [x] CLI structure planned

### Phase 2: Database + Ingest
- [ ] Set up Supabase project
- [ ] Run schema SQL
- [ ] Build ingest pipeline (scraper + transcripts)
- [ ] Test with 2-3 channels
- [ ] Verify pipeline_runs logging

### Phase 3: Extraction
- [ ] Implement chunker (simple token-based)
- [ ] Build LLM extraction with prompts
- [ ] Generate embeddings
- [ ] Store nuggets with dedupe
- [ ] Test claim layer

### Phase 4: Search + Query
- [ ] Test hybrid_search RPC
- [ ] Build CLI search command
- [ ] Create knowledge-query skill

### Phase 5: Digest
- [ ] Design Morning Brew template
- [ ] Build digest generator
- [ ] Manual trigger via CLI

### Phase 6: Automation
- [ ] Dockerize
- [ ] Cron setup (12-48h)
- [ ] Email integration (Resend)
- [ ] Monitoring/alerting

### Phase 7: Multi-Niche
- [ ] Add business niche
- [ ] Different extraction rules per niche
- [ ] Separate digest streams

---

## 10. Key Decisions Log

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Database | Supabase over MongoDB | Already paying, pgvector works, one less system |
| Chunking | Simple over Docling | Transcripts are clean text, add complexity only if needed |
| Scoring | Split into actionability + credibility | Single score collapses too much signal |
| Evidence | Store spans, not just timestamps | Timestamps unreliable, spans enable "prove it" |
| Claims | Add layer from start | Enables contradiction detection, dedupe, tracking |
| News | Transcript-only provenance | External news is separate pipeline if needed |
| Skills vs Scripts | Skills orchestrate, Python executes | Clean separation, testable scripts |

---

## 11. Open Items

| Item | Status | Notes |
|------|--------|-------|
| Initial channel list | Pending | User compiling 5-10 AI + business channels |
| Test nugget batch | Pending | User gathering 20 real examples for prompt calibration |
| Morning Brew template | Not started | Research exact structure after extraction works |
| Email delivery | Not started | Resend vs SendGrid vs manual |
| Cost estimation | Not started | Embeddings at scale pricing |
| Contradiction handling | Deferred | Claims layer supports it, logic comes later |

---

## Quick Start (New Chat)

Paste this at the start of a new Claude Code session:

```
I'm building a YouTube Knowledge Base system. Here's the full spec:

[Paste this entire document]

Current phase: [Phase 2/3/4/etc]

Let's build: [specific component]
```

---

## References

- [scrapetube](https://github.com/dermasmid/scrapetube) — YouTube channel scraping
- [youtube-transcript-api](https://github.com/jdepoix/youtube-transcript-api) — Transcript extraction  
- [Cole's MongoDB RAG Agent](https://github.com/coleam00/MongoDB-RAG-Agent) — Architecture reference
- [Supabase Hybrid Search](https://supabase.com/docs/guides/ai/hybrid-search) — pgvector + tsvector + RRF
- [Supabase AI Docs](https://supabase.com/docs/guides/ai) — Vector setup guides
