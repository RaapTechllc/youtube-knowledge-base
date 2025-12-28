"""Nuggets API endpoints."""

from fastapi import APIRouter, Query, Path, Depends, HTTPException
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta

from src.db import get_client
from src.api.auth import verify_api_key

router = APIRouter()


@router.get("/nuggets")
async def list_nuggets(
    niche: Optional[str] = Query(None, description="Filter by niche"),
    creator: Optional[str] = Query(None, description="Filter by creator"),
    category: Optional[str] = Query(None, description="Filter by category"),
    min_actionability: Optional[int] = Query(None, description="Minimum actionability score (1-10)", ge=1, le=10),
    min_credibility: Optional[int] = Query(None, description="Minimum credibility score (1-10)", ge=1, le=10),
    days: Optional[int] = Query(None, description="Nuggets from last N days", ge=1),
    limit: int = Query(20, description="Maximum results", ge=1, le=100),
    offset: int = Query(0, description="Offset for pagination", ge=0),
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """List nuggets with optional filters.

    Args:
        niche: Filter by niche name
        creator: Filter by creator name
        category: Filter by category
        min_actionability: Minimum actionability score (1-10)
        min_credibility: Minimum credibility score (1-10)
        days: Only include nuggets from last N days
        limit: Maximum results (1-100)
        offset: Offset for pagination

    Returns:
        List of nuggets matching filters
    """
    try:
        supabase = get_client()

        # Build query
        query = supabase.table('nuggets').select('*')

        # Apply filters
        if niche:
            niche_response = supabase.table('niches').select('id').eq('name', niche).execute()
            if niche_response.data:
                query = query.eq('niche_id', niche_response.data[0]['id'])

        if creator:
            query = query.eq('creator', creator)

        if category:
            query = query.eq('category', category)

        if min_actionability:
            query = query.gte('actionability_score', min_actionability)

        if min_credibility:
            query = query.gte('credibility_score', min_credibility)

        if days:
            cutoff = datetime.now() - timedelta(days=days)
            query = query.gte('created_at', cutoff.isoformat())

        # Apply pagination
        query = query.range(offset, offset + limit - 1)

        # Execute query
        response = query.execute()

        return {
            "count": len(response.data),
            "limit": limit,
            "offset": offset,
            "nuggets": response.data
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/nuggets/{nugget_id}")
async def get_nugget(
    nugget_id: str = Path(..., description="Nugget UUID"),
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """Get a specific nugget by ID.

    Args:
        nugget_id: UUID of the nugget

    Returns:
        Nugget details with video and channel information
    """
    try:
        supabase = get_client()

        # Get nugget with related data
        response = supabase.table('nuggets')\
            .select('*, videos(id, video_id, title, channels(name))')\
            .eq('id', nugget_id)\
            .execute()

        if not response.data:
            raise HTTPException(status_code=404, detail="Nugget not found")

        nugget = response.data[0]

        # Construct missing video fields from joined data
        if 'videos' in nugget and nugget['videos']:
            video = nugget['videos']
            video['youtube_url'] = f"https://youtube.com/watch?v={video.get('video_id', '')}"
            video['creator'] = video.get('channels', {}).get('name', 'Unknown') if video.get('channels') else 'Unknown'

        return nugget

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/nuggets/by-video/{video_id}")
async def get_nuggets_by_video(
    video_id: str = Path(..., description="Video UUID"),
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """Get all nuggets from a specific video.

    Args:
        video_id: UUID of the video

    Returns:
        List of nuggets from the video
    """
    try:
        supabase = get_client()

        # Get video info with channel data
        video_response = supabase.table('videos')\
            .select('*, channels(name)')\
            .eq('id', video_id)\
            .execute()
        if not video_response.data:
            raise HTTPException(status_code=404, detail="Video not found")

        video = video_response.data[0]

        # Construct missing fields
        creator = video.get('channels', {}).get('name', 'Unknown') if video.get('channels') else 'Unknown'
        youtube_url = f"https://youtube.com/watch?v={video.get('video_id', '')}"

        # Get nuggets
        nuggets_response = supabase.table('nuggets')\
            .select('*')\
            .eq('video_id', video_id)\
            .execute()

        return {
            "video": {
                "id": video['id'],
                "title": video.get('title', 'Untitled'),
                "creator": creator,
                "youtube_url": youtube_url
            },
            "count": len(nuggets_response.data),
            "nuggets": nuggets_response.data
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
