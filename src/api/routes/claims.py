"""Claims API endpoints."""

from fastapi import APIRouter, Query, Depends, HTTPException
from typing import Optional, Dict, Any

from src.claims.tracker import find_contradictions
from src.claims.credibility import calculate_creator_credibility, get_top_credible_creators
from src.api.auth import verify_api_key

router = APIRouter()


@router.get("/claims/contradictions")
async def get_contradictions(
    category: Optional[str] = Query(None, description="Filter by category"),
    creator: Optional[str] = Query(None, description="Filter by creator"),
    limit: int = Query(20, description="Maximum results", ge=1, le=100),
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """Find contradicting claims across creators.

    Args:
        category: Optional category filter
        creator: Optional creator filter
        limit: Maximum number of contradictions to return

    Returns:
        List of contradicting claim pairs
    """
    try:
        contradictions = find_contradictions(category=category, creator=creator)

        return {
            "count": len(contradictions),
            "limit": limit,
            "contradictions": contradictions[:limit]
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/claims/credibility/{creator}")
async def get_creator_credibility(
    creator: str,
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """Get credibility score for a specific creator.

    Calculates credibility based on:
    - First-hand vs second-hand information rate
    - Average credibility scores
    - Number of contradictions
    - Total nuggets and claims

    Args:
        creator: Creator name

    Returns:
        Credibility score and breakdown
    """
    try:
        score = calculate_creator_credibility(creator)

        if not score:
            raise HTTPException(
                status_code=404,
                detail=f"No data found for creator '{creator}'"
            )

        return {
            "creator": creator,
            "credibility": score
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/claims/credibility")
async def list_creator_credibility(
    niche: Optional[str] = Query(None, description="Filter by niche"),
    limit: int = Query(10, description="Maximum results", ge=1, le=50),
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """List top creators by credibility score.

    Args:
        niche: Optional niche filter
        limit: Maximum number of creators to return

    Returns:
        List of creators with credibility scores
    """
    try:
        scores = get_top_credible_creators(niche=niche, limit=limit)

        return {
            "count": len(scores),
            "niche": niche,
            "creators": scores
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
