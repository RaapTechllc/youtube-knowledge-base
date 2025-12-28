"""Digest generation orchestration.

Compiles weekly nuggets into Morning Brew-style newsletters.
"""

from typing import Dict, Any, Optional
from datetime import date


def generate_digest(
    niche: str,
    week_of: Optional[date] = None,
    preview: bool = False
) -> Dict[str, Any]:
    """Generate weekly digest for a niche.

    Args:
        niche: Niche name ('ai', 'business', etc.)
        week_of: Week start date (defaults to current week)
        preview: Preview without saving to database

    Returns:
        Dict with:
            - content: Markdown digest content
            - nugget_count: Number of nuggets included
            - digest_id: UUID if saved (None if preview)

    Pipeline:
        1. Determine week_of date (current week if not specified)
        2. Call Supabase get_weekly_nuggets() function
        3. Sort nuggets by combined scores
        4. Select top 3 for featured section
        5. Select next 5-7 for quick hits
        6. Group remaining by category
        7. Get source video metadata
        8. Format using templates
        9. Save to digests table (unless preview)
    """
    from datetime import datetime, timedelta
    from src.db import get_client
    from src.digest.templates import create_digest_markdown

    supabase = get_client()

    # Step 1: Determine week_of date (Monday of the week)
    if week_of is None:
        today = datetime.now().date()
        week_of = today - timedelta(days=today.weekday())  # Get Monday

    # Step 2: Get niche_id from database
    niche_response = supabase.table('niches').select('id').eq('name', niche).execute()
    if not niche_response.data:
        raise ValueError(f"Niche '{niche}' not found")

    niche_id = niche_response.data[0]['id']

    # Step 3: Call Supabase RPC get_weekly_nuggets()
    response = supabase.rpc('get_weekly_nuggets', {
        'p_niche_id': str(niche_id),
        'p_week_start': week_of.isoformat(),
        'p_limit': 50  # Get up to 50 nuggets for the week
    }).execute()

    nuggets = response.data or []

    if not nuggets:
        raise ValueError(f"No nuggets found for week of {week_of}")

    # Step 4: Sort nuggets by combined scores
    sorted_nuggets = sorted(
        nuggets,
        key=lambda n: n.get('actionability_score', 0) + n.get('credibility_score', 0),
        reverse=True
    )

    # Step 5: Split into top_3, quick_hits, categorized
    top_3 = sorted_nuggets[:3]
    quick_hits = sorted_nuggets[3:10]  # Next 7 for quick hits
    categorized = sorted_nuggets[10:]  # Remaining for category section

    # Step 6: Get source video metadata
    video_ids = list(set(n.get('video_id') for n in nuggets if n.get('video_id')))

    source_videos = []
    if video_ids:
        videos_response = supabase.table('videos') \
            .select('id, title, video_id, published_at, channels(name)') \
            .in_('id', video_ids) \
            .execute()

        for v in videos_response.data:
            if not v.get('video_id'):
                continue  # Skip malformed videos without video_id
            source_videos.append({
                'creator': v.get('channels', {}).get('name', 'Unknown'),
                'title': v.get('title', 'Untitled'),
                'url': f"https://youtube.com/watch?v={v['video_id']}",
                'published': v.get('published_at', 'N/A')
            })

    # Step 7: Format using templates
    content = create_digest_markdown(
        niche=niche,
        week_of=week_of,
        top_nuggets=top_3,
        quick_hits=quick_hits,
        categorized=categorized,
        source_videos=source_videos
    )

    # Step 8: Save to digests table (unless preview)
    digest_id = None
    if not preview:
        nugget_ids = [n.get('id') for n in nuggets if n.get('id')]
        digest_response = supabase.table('digests').insert({
            'niche_id': niche_id,
            'week_of': week_of.isoformat(),
            'title': f"{niche.title()} Creator Insights | Week of {week_of}",
            'content': content,
            'nugget_ids': nugget_ids
        }).execute()

        if digest_response.data:
            digest_id = digest_response.data[0].get('id')

    # Step 9: Return result
    return {
        'content': content,
        'nugget_count': len(nuggets),
        'digest_id': digest_id
    }
