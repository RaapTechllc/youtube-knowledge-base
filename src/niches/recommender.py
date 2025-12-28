"""Niche recommendation engine.

Recommends new niches to add based on:
- Creator overlap
- Topic similarity
- User interests
- Market gaps
"""

from typing import Dict, Any, List, Optional
from collections import Counter

from src.db import get_client
from src.niches.prompts import NICHE_CONFIGS


def recommend_niches(
    current_niches: Optional[List[str]] = None,
    limit: int = 5
) -> List[Dict[str, Any]]:
    """Recommend new niches to add based on current setup.

    Args:
        current_niches: List of niches currently being tracked.
                       If None, gets from database.
        limit: Maximum number of recommendations

    Returns:
        List of recommended niches with reasoning
    """
    try:
        supabase = get_client()

        # Get current niches if not provided
        if not current_niches:
            niches_response = supabase.table('niches').select('name').execute()
            current_niches = [n['name'] for n in niches_response.data]

        # Get all available niches
        all_niches = set(NICHE_CONFIGS.keys())
        potential_niches = all_niches - set(current_niches)

        if not potential_niches:
            return []

        # Score each potential niche
        recommendations = []
        for niche in potential_niches:
            score, reasons = _score_niche(niche, current_niches)

            recommendations.append({
                "niche": niche,
                "name": NICHE_CONFIGS[niche]['name'],
                "score": score,
                "reasons": reasons,
                "categories": NICHE_CONFIGS[niche]['categories'],
                "focus_areas": NICHE_CONFIGS[niche]['focus_areas']
            })

        # Sort by score
        recommendations.sort(key=lambda x: x['score'], reverse=True)

        return recommendations[:limit]

    except Exception as e:
        return [{"error": str(e)}]


def get_niche_recommendations(user_interests: List[str]) -> List[Dict[str, Any]]:
    """Get niche recommendations based on user interests.

    Args:
        user_interests: List of topics the user is interested in

    Returns:
        List of matching niches with relevance scores
    """
    recommendations = []

    for niche, config in NICHE_CONFIGS.items():
        # Calculate relevance score
        score = 0
        matching_areas = []

        # Check focus areas
        for area in config['focus_areas']:
            for interest in user_interests:
                if interest.lower() in area.lower():
                    score += 1
                    matching_areas.append(area)

        # Check categories
        for category in config['categories']:
            for interest in user_interests:
                if interest.lower() in category.lower():
                    score += 0.5

        if score > 0:
            recommendations.append({
                "niche": niche,
                "name": config['name'],
                "relevance_score": round(score, 1),
                "matching_areas": matching_areas,
                "all_focus_areas": config['focus_areas']
            })

    # Sort by relevance
    recommendations.sort(key=lambda x: x['relevance_score'], reverse=True)

    return recommendations


def _score_niche(niche: str, current_niches: List[str]) -> tuple[float, List[str]]:
    """Score a potential niche based on complementarity with current niches.

    Args:
        niche: Niche to score
        current_niches: Currently tracked niches

    Returns:
        Tuple of (score, list of reasons)
    """
    score = 0.0
    reasons = []

    niche_config = NICHE_CONFIGS[niche]

    # Base score for all niches
    score += 1.0

    # Complementarity scoring
    if not current_niches:
        reasons.append("No niches yet - great starting point")
        score += 2.0
    else:
        # Check for complementary niches
        complementary_pairs = {
            ('ai', 'tech'): "AI and tech are highly complementary",
            ('ai', 'business'): "AI business applications are trending",
            ('business', 'marketing'): "Business and marketing go hand-in-hand",
            ('business', 'finance'): "Business and finance are closely related",
            ('tech', 'business'): "Tech entrepreneurship is a strong combination",
            ('health', 'finance'): "Health and wealth are key life areas",
        }

        for current in current_niches:
            pair = tuple(sorted([niche, current]))
            if pair in complementary_pairs:
                reasons.append(complementary_pairs[pair])
                score += 1.5

    # Diversity scoring
    current_categories = set()
    for current in current_niches:
        if current in NICHE_CONFIGS:
            current_categories.update(NICHE_CONFIGS[current]['categories'])

    niche_categories = set(niche_config['categories'])
    new_categories = niche_categories - current_categories

    if new_categories:
        reasons.append(f"Adds {len(new_categories)} new category types")
        score += len(new_categories) * 0.3

    # Popularity/demand scoring (based on general market demand)
    high_demand = {'ai', 'business', 'tech', 'marketing', 'finance'}
    if niche in high_demand:
        reasons.append("High market demand for this niche")
        score += 1.0

    # Content richness (niches with more defined focus areas)
    if len(niche_config['focus_areas']) >= 6:
        reasons.append("Rich content area with many focus topics")
        score += 0.5

    return score, reasons
