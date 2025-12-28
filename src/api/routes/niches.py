"""Niche API endpoints."""

from fastapi import APIRouter, Query, Depends, HTTPException
from typing import Optional, List, Dict, Any

from src.niches.analyzer import analyze_cross_niche_insights, compare_niches
from src.niches.recommender import recommend_niches, get_niche_recommendations
from src.niches.prompts import NICHE_CONFIGS, get_niche_info
from src.api.auth import verify_api_key

router = APIRouter()


@router.get("/niches")
async def list_niches(
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """List all available niches with their configurations.

    Returns:
        Dictionary of all niches and their settings
    """
    return {
        "count": len(NICHE_CONFIGS),
        "niches": {
            niche: {
                "name": config['name'],
                "categories": config['categories'],
                "focus_areas": config['focus_areas']
            }
            for niche, config in NICHE_CONFIGS.items()
        }
    }


@router.get("/niches/{niche}")
async def get_niche(
    niche: str,
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """Get detailed information about a specific niche.

    Args:
        niche: Niche identifier

    Returns:
        Niche configuration and details
    """
    info = get_niche_info(niche)
    if not info or not info.get('name'):
        raise HTTPException(status_code=404, detail=f"Niche '{niche}' not found")

    return {
        "niche": niche,
        "config": info
    }


@router.get("/niches/analyze/cross-niche")
async def analyze_cross_niche(
    niches: Optional[str] = Query(None, description="Comma-separated list of niches to analyze"),
    min_overlap: int = Query(2, description="Minimum niche overlap", ge=1),
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """Analyze insights across multiple niches.

    Finds common themes and cross-pollination opportunities.

    Args:
        niches: Optional comma-separated list of niches. If not provided, analyzes all.
        min_overlap: Minimum number of niches for a topic to appear in

    Returns:
        Cross-niche analysis
    """
    try:
        niche_list = niches.split(',') if niches else None
        result = analyze_cross_niche_insights(niches=niche_list, min_overlap=min_overlap)

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/niches/compare/{niche_a}/{niche_b}")
async def compare_two_niches(
    niche_a: str,
    niche_b: str,
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """Compare two niches to find similarities and differences.

    Args:
        niche_a: First niche to compare
        niche_b: Second niche to compare

    Returns:
        Comparison analysis
    """
    try:
        result = compare_niches(niche_a=niche_a, niche_b=niche_b)

        if 'error' in result:
            raise HTTPException(status_code=404, detail=result['error'])

        return result

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/niches/recommend")
async def get_recommendations(
    current: Optional[str] = Query(None, description="Comma-separated list of current niches"),
    interests: Optional[str] = Query(None, description="Comma-separated list of user interests"),
    limit: int = Query(5, description="Maximum recommendations", ge=1, le=10),
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """Get niche recommendations.

    Based on either current niches (for complementary suggestions)
    or user interests (for personalized suggestions).

    Args:
        current: Current niches (for complementary recommendations)
        interests: User interests (for personalized recommendations)
        limit: Maximum number of recommendations

    Returns:
        List of recommended niches
    """
    try:
        if interests:
            # Interest-based recommendations
            interest_list = [i.strip() for i in interests.split(',')]
            recommendations = get_niche_recommendations(user_interests=interest_list)
        else:
            # Complementary recommendations
            current_list = [n.strip() for n in current.split(',')] if current else None
            recommendations = recommend_niches(current_niches=current_list, limit=limit)

        return {
            "count": len(recommendations),
            "recommendations": recommendations[:limit]
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
