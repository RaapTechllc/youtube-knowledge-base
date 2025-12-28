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
