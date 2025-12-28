"""Hybrid search combining semantic (vector) and keyword (full-text) search.

Uses Supabase RPC function for Reciprocal Rank Fusion (RRF).
"""

from typing import List, Dict, Any, Optional
from uuid import UUID


def hybrid_search(
    query: str,
    niche: Optional[str] = None,
    category: Optional[str] = None,
    creator: Optional[str] = None,
    limit: int = 10
) -> List[Dict[str, Any]]:
    """Search the knowledge base using hybrid search.

    Args:
        query: Search query text
        niche: Filter by niche name ('ai', 'business', etc.)
        category: Filter by category ('workflow', 'production', etc.)
        creator: Filter by creator name
        limit: Maximum number of results

    Returns:
        List of nuggets with scores, sorted by relevance

    Pipeline:
        1. Generate query embedding via OpenAI
        2. Look up niche_id if niche filter specified
        3. Call Supabase hybrid_search() RPC function
        4. Apply additional filters (category, creator) if specified
        5. Return formatted results
    """
    from src.db import get_client
    from src.extract.embeddings import generate_embedding

    supabase = get_client()

    # Step 1: Generate query embedding
    query_embedding = generate_embedding(query)

    # Step 2: Get niche_id if filtering by niche
    niche_id = None
    if niche:
        niche_response = supabase.table('niches').select('id').eq('name', niche).execute()
        if niche_response.data:
            niche_id = niche_response.data[0]['id']
        else:
            # Niche not found - return empty results
            return []

    # Step 3: Call Supabase hybrid_search RPC function
    response = supabase.rpc('hybrid_search', {
        'query_text': query,
        'query_embedding': query_embedding,
        'match_count': limit * 2,  # Get extra results for post-filtering
        'niche_filter': niche_id
    }).execute()

    results = response.data or []

    # Step 4: Apply additional filters (category, creator)
    if category:
        results = [r for r in results if r.get('category') == category]

    if creator:
        results = [r for r in results if r.get('creator') == creator]

    # Step 5: Return top results (limited)
    return results[:limit]
