"""Calculate creator credibility scores based on claims."""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import logging
from src.db import get_client

logger = logging.getLogger(__name__)


def calculate_creator_credibility(creator: str) -> Dict[str, Any]:
    """Calculate credibility score for a creator based on their claims.

    Factors:
    - Number of specific claims made (vs vague advice)
    - Claim consistency over time
    - Whether claims are first-hand or second-hand
    - Contradiction rate with other creators
    - Evidence confidence scores

    Args:
        creator: Creator name

    Returns:
        Dict with credibility metrics

    Example:
        {
          'creator': 'MrBeast',
          'credibility_score': 85,
          'total_claims': 24,
          'specific_claims': 20,
          'first_hand_rate': 0.83,
          'avg_confidence': 8.2,
          'contradictions': 2
        }
    """
    supabase = get_client()

    # Get all nuggets from this creator
    nuggets_response = supabase.table('nuggets') \
        .select('*, claim_evidence(claim_id, confidence_score)') \
        .eq('creator', creator) \
        .execute()

    nuggets = nuggets_response.data

    if not nuggets:
        return {
            'creator': creator,
            'credibility_score': 0,
            'message': 'No nuggets found'
        }

    # Calculate metrics
    total_nuggets = len(nuggets)
    first_hand_count = len([n for n in nuggets if n.get('is_first_hand')])
    first_hand_rate = first_hand_count / total_nuggets if total_nuggets > 0 else 0

    # Actionability and credibility scores
    actionability_scores = [n.get('actionability_score', 0) for n in nuggets]
    credibility_scores = [n.get('credibility_score', 0) for n in nuggets]

    avg_actionability = sum(actionability_scores) / len(actionability_scores) if actionability_scores else 0
    avg_credibility = sum(credibility_scores) / len(credibility_scores) if credibility_scores else 0

    # Claims data
    total_claims = sum(len(n.get('claim_evidence', [])) for n in nuggets)

    if total_claims > 0:
        all_confidence_scores = [
            evidence.get('confidence_score', 0)
            for n in nuggets
            for evidence in n.get('claim_evidence', [])
            if evidence.get('confidence_score')
        ]
        avg_claim_confidence = sum(all_confidence_scores) / len(all_confidence_scores) if all_confidence_scores else 0
    else:
        avg_claim_confidence = 0

    # Get contradictions involving this creator
    from src.claims.tracker import find_contradictions
    contradictions = find_contradictions(creator=creator)
    contradiction_count = len(contradictions)

    # Calculate overall credibility score (0-100)
    # Weighted factors:
    # - 30%: Average credibility score from nuggets
    # - 25%: First-hand experience rate
    # - 25%: Average claim confidence
    # - 15%: Actionability (shows specificity)
    # - 5%: Low contradiction rate (penalty for contradictions)

    credibility_component = (avg_credibility / 10) * 30
    first_hand_component = first_hand_rate * 25
    claim_confidence_component = (avg_claim_confidence / 10) * 25 if total_claims > 0 else 0
    actionability_component = (avg_actionability / 10) * 15
    contradiction_penalty = max(0, 5 - (contradiction_count * 0.5))

    credibility_score = (
        credibility_component +
        first_hand_component +
        claim_confidence_component +
        actionability_component +
        contradiction_penalty
    )

    return {
        'creator': creator,
        'credibility_score': round(credibility_score, 1),
        'total_nuggets': total_nuggets,
        'total_claims': total_claims,
        'first_hand_rate': round(first_hand_rate, 2),
        'avg_credibility': round(avg_credibility, 1),
        'avg_actionability': round(avg_actionability, 1),
        'avg_claim_confidence': round(avg_claim_confidence, 1),
        'contradictions': contradiction_count,
        'breakdown': {
            'credibility_component': round(credibility_component, 1),
            'first_hand_component': round(first_hand_component, 1),
            'claim_confidence_component': round(claim_confidence_component, 1),
            'actionability_component': round(actionability_component, 1),
            'contradiction_penalty': round(contradiction_penalty, 1)
        }
    }


def get_top_credible_creators(niche: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
    """Get top creators by credibility score.

    Args:
        niche: Filter by niche
        limit: Max results

    Returns:
        List of creator credibility scores sorted by score
    """
    supabase = get_client()

    # Get all creators
    query = supabase.table('nuggets').select('creator, niches(name)').execute()

    # Get unique creators
    creators = list(set([n['creator'] for n in query.data if n.get('creator')]))

    # Filter by niche if specified
    if niche:
        niche_creators = list(set([
            n['creator']
            for n in query.data
            if n.get('niches', {}).get('name') == niche
        ]))
        creators = [c for c in creators if c in niche_creators]

    # Calculate credibility for each
    credibility_scores = []
    for creator in creators:
        score = calculate_creator_credibility(creator)
        credibility_scores.append(score)

    # Sort by score
    credibility_scores.sort(key=lambda x: x['credibility_score'], reverse=True)

    return credibility_scores[:limit]
