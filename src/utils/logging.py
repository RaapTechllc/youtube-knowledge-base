"""Pipeline run logging to database.

Tracks execution stats, errors, and timing for all pipeline operations.
"""

from typing import Dict, Any, Optional, List
from uuid import UUID
from datetime import datetime
from src.db import get_client


def log_pipeline_run(
    command: str,
    params: Dict[str, Any],
    counts: Dict[str, int],
    errors: Optional[List[Dict[str, Any]]] = None,
    status: str = "completed"
) -> UUID:
    """Log a pipeline run to the database.

    Args:
        command: Command name ('ingest', 'extract', 'digest', etc.)
        params: Parameters passed to command (channel_id, days, niche, etc.)
        counts: Counts dict (videos_found, nuggets_created, etc.)
        errors: List of error dicts (error, video_id, message)
        status: Status ('running', 'completed', 'failed', 'partial')

    Returns:
        UUID of the pipeline_run record

    Notes:
        - Call at start with status='running', then update on completion
        - Tracks timing (started_at, finished_at)
        - Stores params, counts, errors as JSONB
    """
    supabase = get_client()

    # Insert pipeline run record
    response = supabase.table('pipeline_runs').insert({
        'command': command,
        'params': params,
        'counts': counts,
        'errors': errors or [],
        'status': status
    }).execute()

    # Return the UUID of the created record
    return response.data[0]['id']


def update_pipeline_run(
    run_id: UUID,
    counts: Optional[Dict[str, int]] = None,
    errors: Optional[List[Dict[str, Any]]] = None,
    status: Optional[str] = None
) -> None:
    """Update a pipeline run record.

    Args:
        run_id: UUID of pipeline_run to update
        counts: Updated counts (merged with existing)
        errors: Errors to append
        status: New status
    """
    supabase = get_client()

    # Build update data
    update_data = {}

    # Update counts if provided
    if counts is not None:
        update_data['counts'] = counts

    # Append errors if provided
    if errors is not None:
        # Fetch existing errors first
        existing = supabase.table('pipeline_runs').select('errors').eq('id', run_id).execute()
        if existing.data:
            existing_errors = existing.data[0].get('errors', [])
            update_data['errors'] = existing_errors + errors

    # Update status and set finished_at if status changed
    if status is not None:
        update_data['status'] = status
        if status != 'running':
            update_data['finished_at'] = datetime.now().isoformat()

    # Execute update if there's anything to update
    if update_data:
        supabase.table('pipeline_runs').update(update_data).eq('id', run_id).execute()
