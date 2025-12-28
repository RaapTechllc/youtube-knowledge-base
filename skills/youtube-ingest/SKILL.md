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
