"""Digest API endpoints."""

from fastapi import APIRouter, Query, Depends, HTTPException
from typing import Optional, Dict, Any
from datetime import datetime

from src.digest.generator import generate_digest
from src.api.auth import verify_api_key

router = APIRouter()


@router.post("/digest")
async def create_digest(
    niche: str = Query(..., description="Niche for digest"),
    week: Optional[str] = Query(None, description="Week start date (YYYY-MM-DD)"),
    preview: bool = Query(False, description="Preview mode (don't save to database)"),
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """Generate a weekly digest newsletter.

    Creates a Morning Brew-style newsletter with top insights from the week.

    Args:
        niche: Niche name (e.g., 'ai', 'business')
        week: Optional week start date (YYYY-MM-DD). Defaults to current week.
        preview: If true, generates digest but doesn't save to database

    Returns:
        Generated digest with content and metadata
    """
    try:
        # Parse week date if provided
        week_of = None
        if week:
            try:
                week_of = datetime.fromisoformat(week).date()
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid date format. Use YYYY-MM-DD"
                )

        # Generate digest
        result = generate_digest(niche=niche, week_of=week_of, preview=preview)

        return {
            "success": True,
            "niche": niche,
            "week_of": week if week else "current",
            "digest_id": result.get('digest_id'),
            "nugget_count": result['nugget_count'],
            "preview": preview,
            "content": result['content']
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/digest/{digest_id}")
async def get_digest(
    digest_id: str,
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """Get a previously generated digest by ID.

    Args:
        digest_id: UUID of the digest

    Returns:
        Digest content and metadata
    """
    try:
        from src.db import get_client

        supabase = get_client()
        response = supabase.table('digests').select('*').eq('id', digest_id).execute()

        if not response.data:
            raise HTTPException(status_code=404, detail="Digest not found")

        return response.data[0]

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/digest/list/{niche}")
async def list_digests(
    niche: str,
    limit: int = Query(10, description="Maximum results", ge=1, le=50),
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """List recent digests for a niche.

    Args:
        niche: Niche name
        limit: Maximum number of digests to return

    Returns:
        List of recent digests
    """
    try:
        from src.db import get_client

        supabase = get_client()

        # Get niche ID
        niche_response = supabase.table('niches').select('id').eq('name', niche).execute()
        if not niche_response.data:
            raise HTTPException(status_code=404, detail=f"Niche '{niche}' not found")

        niche_id = niche_response.data[0]['id']

        # Get digests
        response = supabase.table('digests')\
            .select('id, week_of, nugget_ids, created_at')\
            .eq('niche_id', niche_id)\
            .order('created_at', desc=True)\
            .limit(limit)\
            .execute()

        # Calculate nugget_count from nugget_ids array length
        for digest in response.data:
            digest['nugget_count'] = len(digest.get('nugget_ids', []))

        return {
            "niche": niche,
            "count": len(response.data),
            "digests": response.data
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
