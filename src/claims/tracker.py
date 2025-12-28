"""Track claims over time and detect contradictions."""

from typing import List, Dict, Any, Optional
from datetime import datetime
import hashlib
import logging
from src.db import get_client

logger = logging.getLogger(__name__)


def track_claim(
    statement: str,
    claim_type: str,
    category: str,
    nugget_id: str,
    video_id: str,
    confidence: int
) -> Dict[str, Any]:
    """Track a claim and link it to evidence.

    Args:
        statement: Normalized claim statement
        claim_type: 'descriptive' or 'causal'
        category: Claim category
        nugget_id: Source nugget UUID
        video_id: Source video UUID
        confidence: Confidence score (1-10)

    Returns:
        Dict with claim_id and status
    """
    supabase = get_client()

    # Generate hash for deduplication
    claim_hash = hashlib.sha256(statement.lower().encode()).hexdigest()

    # Check if claim already exists
    existing = supabase.table('claims') \
        .select('id, statement, status') \
        .eq('statement', statement) \
        .execute()

    if existing.data:
        # Claim exists, link new evidence
        claim_id = existing.data[0]['id']
        logger.info(f"[Claims] Claim already tracked: {statement[:50]}...")

    else:
        # Create new claim
        claim_response = supabase.table('claims').insert({
            'statement': statement,
            'category': category,
            'claim_type': claim_type,
            'status': 'active'
        }).execute()

        claim_id = claim_response.data[0]['id']
        logger.info(f"[Claims] New claim tracked: {statement[:50]}...")

    # Link evidence
    supabase.table('claim_evidence').insert({
        'claim_id': claim_id,
        'nugget_id': nugget_id,
        'video_id': video_id,
        'confidence_score': confidence
    }).execute()

    return {
        'claim_id': claim_id,
        'statement': statement,
        'is_new': not bool(existing.data)
    }


def find_contradictions(
    claim_id: Optional[str] = None,
    category: Optional[str] = None,
    creator: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Find contradicting claims across creators or within a creator's history.

    Args:
        claim_id: Specific claim to check for contradictions
        category: Filter by category
        creator: Filter by specific creator

    Returns:
        List of contradiction pairs

    Example:
        [{
          'claim_a': 'Thumbnails should be bright',
          'claim_b': 'Thumbnails should use dark contrast',
          'creator_a': 'Creator X',
          'creator_b': 'Creator Y',
          'contradiction_type': 'opposing_advice'
        }]
    """
    from src.extract.embeddings import generate_embedding

    supabase = get_client()

    # Get claims with their evidence
    query = supabase.table('claims') \
        .select('*, claim_evidence(*, nuggets(creator, video_id))') \
        .eq('status', 'active')

    if category:
        query = query.eq('category', category)

    if claim_id:
        query = query.eq('id', claim_id)

    response = query.execute()
    claims = response.data

    # Simple contradiction detection based on keywords
    contradictions = []
    opposing_pairs = [
        ('bright', 'dark'),
        ('increase', 'decrease'),
        ('always', 'never'),
        ('should', 'shouldn\'t'),
        ('yes', 'no'),
        ('more', 'less')
    ]

    for i, claim_a in enumerate(claims):
        for claim_b in claims[i+1:]:
            # Check for opposing keywords
            statement_a = claim_a['statement'].lower()
            statement_b = claim_b['statement'].lower()

            for word1, word2 in opposing_pairs:
                if (word1 in statement_a and word2 in statement_b) or \
                   (word2 in statement_a and word1 in statement_b):

                    # Get creators
                    creators_a = list(set([
                        e['nuggets']['creator']
                        for e in claim_a['claim_evidence']
                        if e.get('nuggets')
                    ]))
                    creators_b = list(set([
                        e['nuggets']['creator']
                        for e in claim_b['claim_evidence']
                        if e.get('nuggets')
                    ]))

                    # Filter by creator if specified
                    if creator:
                        if creator not in creators_a and creator not in creators_b:
                            continue

                    contradiction_type = 'cross_creator' if set(creators_a) != set(creators_b) else 'same_creator'

                    contradictions.append({
                        'claim_a_id': claim_a['id'],
                        'claim_a': claim_a['statement'],
                        'claim_b_id': claim_b['id'],
                        'claim_b': claim_b['statement'],
                        'creators_a': creators_a,
                        'creators_b': creators_b,
                        'contradiction_type': contradiction_type,
                        'detected_at': datetime.now().isoformat()
                    })

    logger.info(f"[Claims] Found {len(contradictions)} potential contradictions")
    return contradictions


def get_claim_history(claim_id: str) -> Dict[str, Any]:
    """Get complete history of a claim.

    Args:
        claim_id: Claim UUID

    Returns:
        Dict with claim info and all evidence over time
    """
    supabase = get_client()

    # Get claim with all evidence
    response = supabase.table('claims') \
        .select('*, claim_evidence(*, nuggets(creator, insight, created_at), videos(title, published_at))') \
        .eq('id', claim_id) \
        .execute()

    if not response.data:
        return {}

    claim = response.data[0]

    # Sort evidence by date
    evidence = sorted(
        claim['claim_evidence'],
        key=lambda e: e.get('nuggets', {}).get('created_at', ''),
        reverse=True
    )

    return {
        'claim': claim['statement'],
        'claim_type': claim['claim_type'],
        'category': claim['category'],
        'status': claim['status'],
        'first_seen': claim['first_seen_at'],
        'evidence_count': len(evidence),
        'evidence': evidence
    }
