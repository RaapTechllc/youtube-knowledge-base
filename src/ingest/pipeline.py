"""Ingestion pipeline orchestration.

Coordinates scraping, transcript fetching, and database storage.
"""

from typing import Optional, Dict, Any, Tuple
from uuid import UUID
import time
import random
from src.db import get_client
from src.ingest.scraper import get_channel_videos
from src.ingest.transcripts import get_transcript, TranscriptStatus
from src.utils.logging import log_pipeline_run, update_pipeline_run


def ingest_channel(
    channel_name: str,
    days: Optional[int] = None,
    full: bool = False,
    dry_run: bool = False
) -> Dict[str, Any]:
    """Ingest videos from a specific channel.

    Args:
        channel_name: Channel name (as stored in database)
        days: Only ingest videos from last N days
        full: Ingest full channel history
        dry_run: Preview without saving to database

    Returns:
        Dict with stats:
            - videos_found: Total videos discovered
            - transcripts_ok: Transcripts successfully fetched
            - transcripts_failed: Transcripts that failed
            - videos_stored: Videos saved to database

    Pipeline:
        1. Look up channel in database
        2. Scrape video metadata from YouTube
        3. Filter videos by date range (if specified)
        4. Fetch transcripts for each video
        5. Batch upsert to Supabase videos table
        6. Log run to pipeline_runs table
    """
    supabase = get_client()

    # Step 1: Look up channel in database
    response = supabase.table('channels').select('*').eq('name', channel_name).execute()
    if not response.data:
        raise ValueError(f"Channel '{channel_name}' not found. Add it first with 'yt-kb channel add'")

    channel = response.data[0]
    channel_id = channel['youtube_id']

    # Step 2: Start pipeline run logging
    run_id = log_pipeline_run(
        command='ingest',
        params={'channel_name': channel_name, 'days': days, 'full': full, 'dry_run': dry_run},
        counts={},
        status='running'
    )

    # Step 3: Scrape videos from YouTube
    print(f"Scraping videos from channel {channel_name} ({channel_id})...")
    videos = get_channel_videos(channel_id, days=days, full=full)

    # Step 3.5: Filter out videos that already have transcripts (aggressive caching)
    # Check which videos already exist in DB with successful transcripts
    video_ids = [v['video_id'] for v in videos]

    # Guard: Only query if we have videos to check
    if video_ids:
        existing_response = supabase.table('videos').select('video_id, transcript_status').eq('channel_id', channel['id']).in_('video_id', video_ids).execute()
        existing_ok = {v['video_id'] for v in existing_response.data if v['transcript_status'] == 'ok'}
        videos_to_process = [v for v in videos if v['video_id'] not in existing_ok]

        if existing_ok:
            print(f"Skipping {len(existing_ok)} videos with existing transcripts (cached)")
    else:
        existing_ok = set()
        videos_to_process = []

    videos = videos_to_process

    # Initialize stats
    stats = {
        'videos_found': len(videos),
        'transcripts_ok': 0,
        'transcripts_failed': 0,
        'videos_stored': 0
    }
    errors = []

    # Step 4: Process each video
    video_records = []
    rate_limited = False

    for i, video in enumerate(videos, 1):
        print(f"Processing video {i}/{len(videos)}: {video['title'][:50]}...")

        # Add randomized delay between requests to avoid YouTube rate limiting
        # Randomized 1.5-3s delay makes pattern less predictable and more human-like
        if i > 1:
            delay = random.uniform(1.5, 3.0)
            time.sleep(delay)

        # Fetch transcript with retry logic
        transcript_text, status = get_transcript_with_retry(video['video_id'])

        # CRITICAL: Check for rate limiting and stop immediately
        if status == TranscriptStatus.RATE_LIMITED:
            print(f"\n[RATE LIMIT DETECTED] Pausing ingestion to avoid further blocking.")
            print(f"Processed {i}/{len(videos)} videos before rate limit.")
            print(f"Recommendation: Wait 30-60 minutes before retrying.")
            errors.append({
                'video_id': video['video_id'],
                'error': 'Rate limit detected - YouTube blocking requests'
            })
            rate_limited = True
            break  # Stop processing remaining videos

        if status == TranscriptStatus.OK:
            stats['transcripts_ok'] += 1
        else:
            stats['transcripts_failed'] += 1
            errors.append({
                'video_id': video['video_id'],
                'error': f"Transcript status: {status}"
            })

        # Prepare video record for database
        video_record = {
            'channel_id': channel['id'],
            'video_id': video['video_id'],
            'title': video['title'],
            'description': video['description'],
            'published_at': video['published_at'],
            'duration_seconds': video['duration_seconds'],
            'transcript': transcript_text,
            'transcript_status': status,
            'processed': False
        }

        video_records.append(video_record)

    # Step 5: Batch upsert to database (unless dry_run)
    if not dry_run and video_records:
        print(f"Storing {len(video_records)} videos to database...")
        # Upsert based on (channel_id, video_id) unique constraint
        supabase.table('videos').upsert(
            video_records,
            on_conflict='channel_id,video_id'
        ).execute()
        stats['videos_stored'] = len(video_records)
    elif dry_run:
        print(f"Dry run: Would store {len(video_records)} videos")

    # Step 6: Update pipeline run
    final_status = 'partial' if rate_limited else 'completed'
    update_pipeline_run(
        run_id,
        counts=stats,
        errors=errors,
        status=final_status
    )

    return stats


def ingest_niche(
    niche: str,
    days: int = 10,
    dry_run: bool = False
) -> Dict[str, Any]:
    """Ingest videos from all channels in a niche.

    Args:
        niche: Niche name ('ai', 'business', etc.)
        days: Only ingest videos from last N days
        dry_run: Preview without saving to database

    Returns:
        Dict with stats aggregated across all channels
    """
    supabase = get_client()

    # Get all active channels for this niche
    # First get the niche ID
    niche_response = supabase.table('niches').select('id').eq('name', niche).execute()
    if not niche_response.data:
        raise ValueError(f"Niche '{niche}' not found")

    niche_id = niche_response.data[0]['id']

    # Then get channels for that niche
    response = supabase.table('channels').select('*, niches(name)').eq('niche_id', niche_id).eq('active', True).execute()

    if not response.data:
        raise ValueError(f"No active channels found for niche '{niche}'")

    channels = response.data
    print(f"Found {len(channels)} active channels in '{niche}' niche")

    # Aggregate stats across all channels
    total_stats = {
        'channels_processed': 0,
        'videos_found': 0,
        'transcripts_ok': 0,
        'transcripts_failed': 0,
        'videos_stored': 0
    }

    # Process each channel
    for channel in channels:
        try:
            print(f"\n=== Processing channel: {channel['name']} ===")
            channel_stats = ingest_channel(
                channel_name=channel['name'],
                days=days,
                dry_run=dry_run
            )

            # Aggregate stats
            total_stats['channels_processed'] += 1
            total_stats['videos_found'] += channel_stats.get('videos_found', 0)
            total_stats['transcripts_ok'] += channel_stats.get('transcripts_ok', 0)
            total_stats['transcripts_failed'] += channel_stats.get('transcripts_failed', 0)
            total_stats['videos_stored'] += channel_stats.get('videos_stored', 0)

        except Exception as e:
            print(f"Error processing channel {channel['name']}: {e}")
            continue

    return total_stats


def get_transcript_with_retry(video_id: str, max_retries: int = 3) -> Tuple[str, str]:
    """Fetch transcript with exponential backoff retry.

    Args:
        video_id: YouTube video ID
        max_retries: Maximum number of retry attempts

    Returns:
        Tuple of (transcript_text, status)
    """
    for attempt in range(max_retries):
        transcript, status = get_transcript(video_id)

        # CRITICAL: If rate limited, return immediately without retry
        # The pipeline will handle this by pausing/stopping the run
        if status == TranscriptStatus.RATE_LIMITED:
            return transcript, status

        # Only retry on ERROR status (not on MISSING, DISABLED, NON_ENGLISH, TOO_SHORT, RATE_LIMITED)
        if status != TranscriptStatus.ERROR:
            return transcript, status

        # Exponential backoff: 1s, 2s, 4s
        if attempt < max_retries - 1:
            wait_time = 2 ** attempt
            print(f"  Retrying in {wait_time}s... (attempt {attempt + 1}/{max_retries})")
            time.sleep(wait_time)

    # All retries exhausted
    return "", TranscriptStatus.ERROR
