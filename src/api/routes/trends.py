"""Trends API endpoints."""

from fastapi import APIRouter, Query, Depends, HTTPException
from typing import Optional, Dict, Any

from src.trends.detector import detect_trending_topics, get_trending_keywords
from src.trends.analyzer import compare_creator_approaches
from src.api.auth import verify_api_key

router = APIRouter()


@router.get("/trends/topics")
async def get_trending_topics(
    niche: Optional[str] = Query(None, description="Filter by niche"),
    days: int = Query(7, description="Days to look back", ge=1, le=90),
    min_creators: int = Query(2, description="Minimum creators per topic", ge=1),
    limit: int = Query(10, description="Maximum results", ge=1, le=50),
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """Get trending topics across creators.

    Uses semantic clustering to identify topics being discussed
    by multiple creators.

    Args:
        niche: Optional niche filter
        days: Number of days to look back
        min_creators: Minimum number of creators required for a topic
        limit: Maximum number of topics to return

    Returns:
        List of trending topics with metadata
    """
    try:
        topics = detect_trending_topics(
            niche=niche,
            days=days,
            min_creators=min_creators,
            limit=limit
        )

        return {
            "count": len(topics),
            "filters": {
                "niche": niche,
                "days": days,
                "min_creators": min_creators
            },
            "topics": topics
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/trends/keywords")
async def get_keywords(
    niche: Optional[str] = Query(None, description="Filter by niche"),
    days: int = Query(7, description="Days to look back", ge=1, le=90),
    limit: int = Query(20, description="Maximum results", ge=1, le=100),
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """Get trending keywords from recent nuggets.

    Extracts and counts frequently mentioned keywords.

    Args:
        niche: Optional niche filter
        days: Number of days to look back
        limit: Maximum number of keywords to return

    Returns:
        List of keywords with frequency counts
    """
    try:
        keywords = get_trending_keywords(niche=niche, days=days, limit=limit)

        return {
            "count": len(keywords),
            "filters": {
                "niche": niche,
                "days": days
            },
            "keywords": keywords
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/trends/compare")
async def compare_creators(
    creator_a: str = Query(..., description="First creator name"),
    creator_b: str = Query(..., description="Second creator name"),
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """Compare two creators' content and approaches.

    Analyzes differences in:
    - Content focus (categories)
    - Information style (first-hand vs second-hand)
    - Quality metrics (actionability, credibility)

    Args:
        creator_a: First creator name
        creator_b: Second creator name

    Returns:
        Comparison analysis
    """
    try:
        comparison = compare_creator_approaches(creator_a=creator_a, creator_b=creator_b)

        if 'error' in comparison:
            raise HTTPException(status_code=404, detail=comparison['error'])

        return {
            "creator_a": creator_a,
            "creator_b": creator_b,
            "comparison": comparison
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
