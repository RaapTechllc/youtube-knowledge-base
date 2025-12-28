# YouTube Knowledge Base

A CLI-driven pipeline that scrapes YouTube transcripts, extracts high-value insights using LLM analysis, and provides hybrid search over a growing knowledge base.

## Overview

Top creators (Hormozi, MrBeast, Cole Medin) spend millions on research. This system distills their public insights into a searchable, growing knowledge base that compounds over time.

### What It Does

1. **Scrapes** YouTube transcripts from curated creator channels (5-10 channels per niche)
2. **Extracts** high-value insights ("nuggets") using LLM-powered analysis
3. **Stores** them in a searchable vector database with hybrid search (semantic + keyword)
4. **Generates** weekly newsletters in Morning Brew style
5. **Compounds** knowledge over time into a queryable intelligence system

### Initial Niches

| Niche | Focus Areas | Example Creators |
|-------|-------------|------------------|
| **AI** | Workflows, tool drops, agent builds, Claude/GPT usage | Cole Medin, Matthew Berman, David Ondrej, All About AI |
| **Business** | Funnels, thumbnails, offers, studio setups, tax strategies | Alex Hormozi, Codie Sanchez, My First Million |

## Architecture

The system follows a **3-layer architecture**:

**Layer 1: Skills** (What to do)
- Defined in `skills/*/SKILL.md`
- Natural language orchestration instructions
- Maps to specific CLI commands

**Layer 2: CLI** (Decision making)
- Python Typer CLI in `src/cli.py`
- Routes commands to appropriate modules
- Handles validation and logging

**Layer 3: Execution** (Doing the work)
- Modules in `src/ingest/`, `src/extract/`, `src/search/`, `src/digest/`
- Deterministic operations (scraping, DB writes, embeddings)
- Supabase for storage and search

## Installation

### Prerequisites

- Python 3.11 or higher
- Supabase account ([sign up free](https://supabase.com))
- OpenAI API key ([get here](https://platform.openai.com/api-keys))
- Anthropic authentication:
  - **Option 1 (Recommended):** OAuth token from Claude Code or your OAuth integration
  - **Option 2:** API key ([get here](https://console.anthropic.com/settings/keys))

### Setup

1. **Clone and install:**
   ```bash
   git clone <your-repo-url>
   cd NEWYTSCRAPER
   pip install -e .
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env and fill in your API keys
   ```

3. **Set up Supabase database:**
   - Create a new Supabase project
   - Run the schema SQL from `src/db/schema.sql` in the SQL Editor
   - Copy your `SUPABASE_URL` and `SUPABASE_KEY` to `.env`

4. **Verify installation:**
   ```bash
   yt-kb --help
   ```

## Quick Start

### 1. Add YouTube Channels

```bash
# Add a channel to track
yt-kb channel add UCxxxxx --name "Cole Medin" --niche ai

# List all channels
yt-kb channel list
```

### 2. Ingest Videos

```bash
# Ingest recent videos from all channels in a niche
yt-kb ingest --days 10 --niche ai

# Ingest full history from a specific channel
yt-kb ingest --channel "Cole Medin" --full
```

### 3. Extract Insights

```bash
# Extract nuggets from unprocessed videos
yt-kb extract --niche ai

# Preview extraction without saving
yt-kb extract --niche ai --dry-run

# Extract from specific video
yt-kb extract --video-id <uuid>
```

### 4. Search Knowledge Base

```bash
# Search all niches
yt-kb search "Claude Code workflows"

# Search specific niche
yt-kb search "thumbnail optimization" --niche business

# Filter by category
yt-kb search "lighting setup" --category production

# Filter by creator
yt-kb search "offers" --creator "Alex Hormozi"
```

### 5. Generate Weekly Digest

```bash
# Generate current week's digest
yt-kb digest --niche ai

# Generate specific week
yt-kb digest --niche ai --week 2024-12-23

# Preview without saving
yt-kb digest --niche ai --preview
```

### 6. Run Full Pipeline

```bash
# Ingest → Extract → (optional) Digest
yt-kb run --niche ai --days 7
```

## CLI Reference

### Channel Management

```bash
yt-kb channel add <youtube_id> --name "Name" --niche ai
yt-kb channel list [--niche ai]
yt-kb channel disable <name>
```

### Ingestion

```bash
yt-kb ingest --days 10 [--niche ai] [--channel "Name"]
yt-kb ingest --channel "Name" --full
```

### Extraction

```bash
yt-kb extract [--niche ai] [--video-id uuid] [--dry-run]
```

### Search

```bash
yt-kb search "query" [--niche ai] [--category workflow] [--creator "Name"] [--limit 10]
```

### Digest

```bash
yt-kb digest [--niche ai] [--week 2024-12-23] [--preview]
```

### Pipeline

```bash
yt-kb run --niche ai --days 7  # Full pipeline
```

### Utilities

```bash
yt-kb status                    # Show DB stats, recent runs
yt-kb validate --video-id uuid  # Check extraction quality
```

## What Makes a "Nugget" Valuable

- Workflow changes from creators who actually USE the tools
- Specific techniques (e.g., "3-light setup for thumbnails")
- Strategies that cost millions to discover
- Tools, tips, breaking news, tax strategies
- Must pass the **"friend test"** — would you text this to a friend?

## Tech Stack

| Layer | Technology | Why |
|-------|------------|-----|
| **YouTube Scraping** | `scrapetube` | No API key, gets all video IDs |
| **Transcripts** | `youtube-transcript-api` | No browser, handles auto-generated |
| **Database** | Supabase (PostgreSQL + pgvector) | Hybrid search native |
| **Embeddings** | OpenAI `text-embedding-3-small` | 1536 dims, good quality/cost ratio |
| **LLM Extraction** | Claude Opus 4.5 | Structured JSON output, best quality |
| **CLI Framework** | Typer | Clean, typed, auto-help |
| **Chunking** | Simple (600-1000 tokens) | Transcripts are clean, skip complexity |

## Project Structure

```
youtube-knowledge-base/
├── pyproject.toml
├── .env.example
├── README.md
│
├── src/
│   ├── cli.py                     # Typer CLI entry point
│   ├── config.py                  # Settings, env vars, Supabase client
│   │
│   ├── db/
│   │   ├── supabase.py            # Supabase client wrapper
│   │   └── schema.sql             # Full schema
│   │
│   ├── ingest/
│   │   ├── scraper.py             # scrapetube wrapper
│   │   ├── transcripts.py         # youtube-transcript-api wrapper
│   │   └── pipeline.py            # Orchestrates ingest flow
│   │
│   ├── extract/
│   │   ├── prompts.py             # LLM extraction prompts
│   │   ├── extractor.py           # Main extraction logic
│   │   ├── chunker.py             # Transcript chunking
│   │   └── embeddings.py          # OpenAI embedding generation
│   │
│   ├── search/
│   │   └── hybrid.py              # Hybrid search interface
│   │
│   ├── digest/
│   │   ├── templates.py           # Newsletter templates
│   │   └── generator.py           # Compile weekly digest
│   │
│   └── utils/
│       ├── hashing.py             # Dedupe hash generation
│       └── logging.py             # Pipeline run logging
│
├── skills/                        # Claude Code Skills
│   ├── youtube-ingest/
│   ├── nugget-extractor/
│   ├── knowledge-query/
│   └── digest-generator/
│
└── tests/
    ├── test_ingest.py
    ├── test_extract.py
    └── test_search.py
```

## Development

### Run Tests

```bash
pytest
```

### Code Quality

```bash
# Format code
black src/ tests/

# Lint
ruff check src/ tests/

# Type check
mypy src/
```

## Roadmap

### Current (Phase 1-8)
- ✅ Database + Ingest
- ✅ Extraction
- ✅ Search + Query
- ✅ Digest
- ✅ Testing & Docs

### Future
- **Phase 9**: Automation (Docker + cron, email integration)
- **Phase 10**: Multi-Niche (business niche, different extraction rules)
- **Phase 11**: Contradiction Detection (claims layer logic)

## License

MIT

## Support

For questions or issues, please open an issue on GitHub.

---

**Built on a 3-layer architecture that separates concerns to maximize reliability.**
