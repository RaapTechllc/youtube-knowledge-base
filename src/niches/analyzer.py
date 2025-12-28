"""Cross-niche analytics and comparison.

Analyzes patterns across different niches to find common themes,
unique characteristics, and cross-pollination opportunities.
"""

from typing import Dict, Any, List, Optional
from collections import Counter

from src.db import get_client


def analyze_cross_niche_insights(
    niches: Optional[List[str]] = None,
    min_overlap: int = 2
) -> Dict[str, Any]:
    """Analyze insights that appear across multiple niches.

    Finds concepts, strategies, or tools that are discussed
    in multiple niches, indicating cross-domain applicability.

    Args:
        niches: List of niches to analyze. If None, analyzes all.
        min_overlap: Minimum number of niches for a topic to appear in

    Returns:
        Cross-niche analysis with shared topics and unique insights
    """
    try:
        supabase = get_client()

        # Get all niches if not specified
        if not niches:
            niches_response = supabase.table('niches').select('name').execute()
            niches = [n['name'] for n in niches_response.data]

        # Get nuggets for each niche
        niche_data = {}
        for niche in niches:
            niche_response = supabase.table('niches').select('id').eq('name', niche).execute()
            if not niche_response.data:
                continue

            niche_id = niche_response.data[0]['id']

            # Get nuggets for this niche
            nuggets_response = supabase.table('nuggets')\
                .select('category, insight, creator')\
                .eq('niche_id', niche_id)\
                .execute()

            niche_data[niche] = nuggets_response.data

        # Analyze categories across niches
        category_overlap = {}
        for niche, nuggets in niche_data.items():
            for nugget in nuggets:
                category = nugget.get('category', 'unknown')
                if category not in category_overlap:
                    category_overlap[category] = set()
                category_overlap[category].add(niche)

        # Find shared categories
        shared_categories = [
            {
                "category": cat,
                "niches": list(niches_set),
                "overlap_count": len(niches_set)
            }
            for cat, niches_set in category_overlap.items()
            if len(niches_set) >= min_overlap
        ]

        # Sort by overlap count
        shared_categories.sort(key=lambda x: x['overlap_count'], reverse=True)

        # Get niche-specific stats
        niche_stats = {}
        for niche, nuggets in niche_data.items():
            categories = Counter(n.get('category', 'unknown') for n in nuggets)
            creators = len(set(n.get('creator') for n in nuggets if n.get('creator')))

            niche_stats[niche] = {
                "nugget_count": len(nuggets),
                "creator_count": creators,
                "top_categories": [
                    {"category": cat, "count": count}
                    for cat, count in categories.most_common(5)
                ]
            }

        return {
            "analyzed_niches": niches,
            "niche_count": len(niches),
            "shared_categories": shared_categories,
            "niche_stats": niche_stats,
            "cross_pollination_opportunities": _find_cross_pollination(niche_data)
        }

    except Exception as e:
        return {"error": str(e)}


def compare_niches(niche_a: str, niche_b: str) -> Dict[str, Any]:
    """Compare two niches to find similarities and differences.

    Args:
        niche_a: First niche to compare
        niche_b: Second niche to compare

    Returns:
        Comparison analysis
    """
    try:
        supabase = get_client()

        # Get data for both niches
        niches_data = {}
        for niche in [niche_a, niche_b]:
            niche_response = supabase.table('niches').select('id').eq('name', niche).execute()
            if not niche_response.data:
                return {"error": f"Niche '{niche}' not found"}

            niche_id = niche_response.data[0]['id']

            # Get nuggets
            nuggets_response = supabase.table('nuggets')\
                .select('*')\
                .eq('niche_id', niche_id)\
                .execute()

            niches_data[niche] = nuggets_response.data

        # Compare categories
        categories_a = Counter(n.get('category', 'unknown') for n in niches_data[niche_a])
        categories_b = Counter(n.get('category', 'unknown') for n in niches_data[niche_b])

        shared_categories = set(categories_a.keys()) & set(categories_b.keys())
        unique_to_a = set(categories_a.keys()) - set(categories_b.keys())
        unique_to_b = set(categories_b.keys()) - set(categories_a.keys())

        # Compare creators
        creators_a = set(n.get('creator') for n in niches_data[niche_a] if n.get('creator'))
        creators_b = set(n.get('creator') for n in niches_data[niche_b] if n.get('creator'))

        shared_creators = creators_a & creators_b

        # Compare quality metrics
        avg_actionability_a = sum(
            n.get('actionability_score', 0) for n in niches_data[niche_a]
        ) / max(len(niches_data[niche_a]), 1)

        avg_actionability_b = sum(
            n.get('actionability_score', 0) for n in niches_data[niche_b]
        ) / max(len(niches_data[niche_b]), 1)

        avg_credibility_a = sum(
            n.get('credibility_score', 0) for n in niches_data[niche_a]
        ) / max(len(niches_data[niche_a]), 1)

        avg_credibility_b = sum(
            n.get('credibility_score', 0) for n in niches_data[niche_b]
        ) / max(len(niches_data[niche_b]), 1)

        return {
            "niche_a": {
                "name": niche_a,
                "nugget_count": len(niches_data[niche_a]),
                "creator_count": len(creators_a),
                "avg_actionability": round(avg_actionability_a, 2),
                "avg_credibility": round(avg_credibility_a, 2),
                "top_categories": [
                    {"category": cat, "count": count}
                    for cat, count in categories_a.most_common(5)
                ]
            },
            "niche_b": {
                "name": niche_b,
                "nugget_count": len(niches_data[niche_b]),
                "creator_count": len(creators_b),
                "avg_actionability": round(avg_actionability_b, 2),
                "avg_credibility": round(avg_credibility_b, 2),
                "top_categories": [
                    {"category": cat, "count": count}
                    for cat, count in categories_b.most_common(5)
                ]
            },
            "similarities": {
                "shared_categories": list(shared_categories),
                "shared_creators": list(shared_creators),
                "category_overlap_rate": len(shared_categories) / max(
                    len(set(categories_a.keys()) | set(categories_b.keys())), 1
                )
            },
            "differences": {
                "unique_to_a": list(unique_to_a),
                "unique_to_b": list(unique_to_b),
                "actionability_delta": round(avg_actionability_a - avg_actionability_b, 2),
                "credibility_delta": round(avg_credibility_a - avg_credibility_b, 2)
            }
        }

    except Exception as e:
        return {"error": str(e)}


def _find_cross_pollination(niche_data: Dict[str, List[Dict]]) -> List[Dict[str, Any]]:
    """Find cross-pollination opportunities between niches.

    Identifies insights from one niche that could be valuable in another.

    Args:
        niche_data: Dictionary mapping niche names to their nuggets

    Returns:
        List of cross-pollination opportunities
    """
    opportunities = []

    # Look for high-quality insights that use general strategies
    # that could apply to multiple niches
    general_categories = {'strategy', 'framework', 'tool', 'principle'}

    for niche, nuggets in niche_data.items():
        for nugget in nuggets:
            category = nugget.get('category', '')
            actionability = nugget.get('actionability_score', 0)

            # High-quality insights in general categories
            if category in general_categories and actionability >= 8:
                # Find niches that don't have this category well-covered
                applicable_niches = []
                for other_niche, other_nuggets in niche_data.items():
                    if other_niche == niche:
                        continue

                    # Count nuggets in this category
                    category_count = sum(
                        1 for n in other_nuggets
                        if n.get('category') == category
                    )

                    # If underrepresented, could be an opportunity
                    if category_count < 5:
                        applicable_niches.append(other_niche)

                if applicable_niches:
                    opportunities.append({
                        "insight": nugget.get('insight', '')[:100] + "...",
                        "from_niche": niche,
                        "applicable_to": applicable_niches,
                        "category": category,
                        "actionability": actionability
                    })

    # Sort by actionability
    opportunities.sort(key=lambda x: x['actionability'], reverse=True)

    return opportunities[:10]  # Top 10 opportunities
