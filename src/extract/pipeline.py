"""Extraction orchestration pipeline.

Manages the end-to-end extraction process from videos to nuggets in database.
"""

import hashlib
from typing import Dict, Any, Optional, List
from uuid import UUID
from src.db import get_client
from src.extract.extractor import extract_nuggets, validate_nugget
from src.extract.embeddings import generate_embeddings_batch
from src.utils.logging import log_pipeline_run, update_pipeline_run


def _sanitize_nugget_fields(nugget: Dict[str, Any]) -> Dict[str, Any]:
    """Sanitize nugget fields to match database constraints.

    Args:
        nugget: Raw nugget from LLM

    Returns:
        Sanitized nugget with valid field values
    """
    # Define valid values for constrained fields
    VALID_APPLIES_TO = {'thumbnail', 'offer', 'landing_page', 'script', 'email',
                        'ad', 'pricing', 'hiring', 'workflow', 'studio'}
    VALID_METRICS = {'CTR', 'CVR', 'AOV', 'CAC', 'RPM', 'retention',
                     'time_saved', 'revenue', 'engagement'}
    VALID_CHANGE_TYPES = {'test', 'tweak', 'overhaul', 'discovery'}

    # Sanitize applies_to
    applies_to = nugget.get('applies_to')
    if applies_to and applies_to not in VALID_APPLIES_TO:
        nugget['applies_to'] = None

    # Sanitize metric
    metric = nugget.get('metric')
    if metric and metric not in VALID_METRICS:
        nugget['metric'] = None

    # Sanitize change_type
    change_type = nugget.get('change_type')
    if change_type and change_type not in VALID_CHANGE_TYPES:
        nugget['change_type'] = None

    return nugget


def extract_from_niche(
    niche: str,
    limit: Optional[int] = None,
    dry_run: bool = False
) -> Dict[str, Any]:
    """Extract nuggets from unprocessed videos in a niche.

    Args:
        niche: Niche name ('ai', 'business', etc.)
        limit: Maximum videos to process
        dry_run: Preview without saving

    Returns:
        Dict with stats:
            - videos_processed: Videos analyzed
            - nuggets_extracted: Total nuggets created
            - nuggets_dedupe: Duplicates skipped
            - nuggets_stored: Nuggets saved to DB
    """
    supabase = get_client()

    # Step 1: Get niche ID
    niche_response = supabase.table('niches').select('id').eq('name', niche).execute()
    if not niche_response.data:
        raise ValueError(f"Niche '{niche}' not found")

    niche_id = niche_response.data[0]['id']

    # Step 2: Start pipeline run
    run_id = log_pipeline_run(
        command='extract',
        params={'niche': niche, 'limit': limit, 'dry_run': dry_run},
        counts={},
        status='running'
    )

    # Step 3: Get unprocessed videos with transcripts
    query = supabase.table('videos') \
        .select('*, channels(name, niche_id)') \
        .eq('transcript_status', 'ok') \
        .eq('processed', False)

    if limit:
        query = query.limit(limit)

    response = query.execute()

    # Filter videos by niche
    videos = [v for v in response.data
              if v['channels']['niche_id'] == niche_id]

    print(f"Found {len(videos)} unprocessed videos in '{niche}' niche")

    stats = {
        'videos_processed': 0,
        'nuggets_extracted': 0,
        'nuggets_dedupe': 0,
        'nuggets_stored': 0
    }
    errors = []

    # Step 4: Process each video
    for i, video in enumerate(videos, 1):
        print(f"\nProcessing video {i}/{len(videos)}: {video['title'][:50]}...")

        try:
            # Extract nuggets
            nuggets = extract_nuggets(
                transcript=video['transcript'],
                creator=video['channels']['name'],
                video_title=video['title'],
                channel_name=video['channels']['name'],
                video_id=video['video_id']
            )

            # Validate and filter
            valid_nuggets = [n for n in nuggets if validate_nugget(n)]
            stats['nuggets_extracted'] += len(valid_nuggets)

            print(f"  Extracted {len(valid_nuggets)} valid nuggets")

            # Generate embeddings in batch
            if valid_nuggets:
                insights = [n['insight'] for n in valid_nuggets]
                embeddings = generate_embeddings_batch(insights)

                # Add embeddings and metadata to nuggets
                nugget_records = []
                for nugget, embedding in zip(valid_nuggets, embeddings):
                    # Sanitize fields to match database constraints
                    nugget = _sanitize_nugget_fields(nugget)
                    # Generate dedupe hash
                    dedupe_string = f"{nugget['insight']}{video['channels']['name']}{video['video_id']}{nugget.get('evidence_start_char', '')}"
                    dedupe_hash = hashlib.sha256(dedupe_string.encode()).hexdigest()

                    # Check if already exists
                    existing = supabase.table('nuggets') \
                        .select('id') \
                        .eq('dedupe_hash', dedupe_hash) \
                        .execute()

                    if existing.data:
                        stats['nuggets_dedupe'] += 1
                        continue

                    # Prepare record
                    nugget_record = {
                        'video_id': video['id'],
                        'niche_id': niche_id,
                        'insight': nugget['insight'],
                        'category': nugget['category'],
                        'evidence_text': nugget['evidence_text'],
                        'evidence_start_char': nugget.get('evidence_start_char'),
                        'evidence_end_char': nugget.get('evidence_end_char'),
                        'source_timestamp': nugget.get('source_timestamp'),
                        'applies_to': nugget.get('applies_to'),
                        'metric': nugget.get('metric'),
                        'change_type': nugget.get('change_type'),
                        'expected_impact': nugget.get('expected_impact'),
                        'actionability_score': nugget['actionability_score'],
                        'credibility_score': nugget['credibility_score'],
                        'creator': video['channels']['name'],
                        'is_first_hand': nugget.get('is_first_hand', False),
                        'embedding': embedding,
                        'dedupe_hash': dedupe_hash
                    }

                    nugget_records.append(nugget_record)

                # Batch insert nuggets
                if not dry_run and nugget_records:
                    supabase.table('nuggets').insert(nugget_records).execute()
                    stats['nuggets_stored'] += len(nugget_records)
                    print(f"  Stored {len(nugget_records)} nuggets")
                elif dry_run:
                    stats['nuggets_stored'] += len(nugget_records)
                    print(f"  Dry run: Would store {len(nugget_records)} nuggets")

            # Mark video as processed
            if not dry_run:
                supabase.table('videos') \
                    .update({'processed': True}) \
                    .eq('id', video['id']) \
                    .execute()

            stats['videos_processed'] += 1

        except Exception as e:
            errors.append({
                'video_id': video['video_id'],
                'error': str(e)
            })
            print(f"  ERROR: {e}")
            continue

    # Step 5: Update pipeline run
    update_pipeline_run(
        run_id,
        counts=stats,
        errors=errors,
        status='completed'
    )

    return stats


def extract_from_video(
    video_id: str,
    dry_run: bool = False
) -> Dict[str, Any]:
    """Extract nuggets from a single video.

    Args:
        video_id: YouTube video ID (11 characters)
        dry_run: Preview without saving

    Returns:
        Dict with extraction stats
    """
    supabase = get_client()

    # Get video from database
    response = supabase.table('videos') \
        .select('*, channels(name, niche_id)') \
        .eq('video_id', video_id) \
        .eq('transcript_status', 'ok') \
        .execute()

    if not response.data:
        raise ValueError(f"Video '{video_id}' not found or has no transcript")

    video = response.data[0]

    # Extract nuggets
    nuggets = extract_nuggets(
        transcript=video['transcript'],
        creator=video['channels']['name'],
        video_title=video['title'],
        channel_name=video['channels']['name'],
        video_id=video['video_id']
    )

    # Validate and filter
    valid_nuggets = [n for n in nuggets if validate_nugget(n)]

    stats = {
        'nuggets_extracted': len(valid_nuggets),
        'nuggets_stored': 0
    }

    if valid_nuggets and not dry_run:
        # Generate embeddings
        insights = [n['insight'] for n in valid_nuggets]
        embeddings = generate_embeddings_batch(insights)

        # Prepare nugget records
        nugget_records = []
        for nugget, embedding in zip(valid_nuggets, embeddings):
            dedupe_string = f"{nugget['insight']}{video['channels']['name']}{video['video_id']}{nugget.get('evidence_start_char', '')}"
            dedupe_hash = hashlib.sha256(dedupe_string.encode()).hexdigest()

            nugget_record = {
                'video_id': video['id'],
                'niche_id': video['channels']['niche_id'],
                'insight': nugget['insight'],
                'category': nugget['category'],
                'evidence_text': nugget['evidence_text'],
                'evidence_start_char': nugget.get('evidence_start_char'),
                'evidence_end_char': nugget.get('evidence_end_char'),
                'source_timestamp': nugget.get('source_timestamp'),
                'applies_to': nugget.get('applies_to'),
                'metric': nugget.get('metric'),
                'change_type': nugget.get('change_type'),
                'expected_impact': nugget.get('expected_impact'),
                'actionability_score': nugget['actionability_score'],
                'credibility_score': nugget['credibility_score'],
                'creator': video['channels']['name'],
                'is_first_hand': nugget.get('is_first_hand', False),
                'embedding': embedding,
                'dedupe_hash': dedupe_hash
            }

            nugget_records.append(nugget_record)

        # Insert to database
        supabase.table('nuggets').insert(nugget_records).execute()
        stats['nuggets_stored'] = len(nugget_records)

        # Mark video as processed
        supabase.table('videos') \
            .update({'processed': True}) \
            .eq('id', video['id']) \
            .execute()

    return stats
