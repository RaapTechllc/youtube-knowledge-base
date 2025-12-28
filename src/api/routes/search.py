"""Search API endpoints."""

from fastapi import APIRouter, Query, Depends
from typing import Optional, List, Dict, Any

from src.search.hybrid import hybrid_search
from src.api.auth import verify_api_key

router = APIRouter()


@router.get("/search")
async def search_nuggets(
    q: str = Query(..., description="Search query", min_length=1),
    niche: Optional[str] = Query(None, description="Filter by niche"),
    category: Optional[str] = Query(None, description="Filter by category"),
    creator: Optional[str] = Query(None, description="Filter by creator"),
    limit: int = Query(10, description="Maximum results", ge=1, le=100),
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """Search the knowledge base using hybrid search.

    Combines semantic (vector) search with keyword matching for best results.

    Args:
        q: Search query text
        niche: Optional niche filter (e.g., 'ai', 'business')
        category: Optional category filter (e.g., 'tool', 'strategy')
        creator: Optional creator name filter
        limit: Maximum number of results (1-100)

    Returns:
        Search results with nuggets, scores, and metadata
    """
    try:
        results = hybrid_search(
            query=q,
            niche=niche,
            category=category,
            creator=creator,
            limit=limit
        )

        return {
            "query": q,
            "filters": {
                "niche": niche,
                "category": category,
                "creator": creator
            },
            "count": len(results),
            "results": results
        }

    except Exception as e:
        return {
            "error": str(e),
            "query": q,
            "results": []
        }
