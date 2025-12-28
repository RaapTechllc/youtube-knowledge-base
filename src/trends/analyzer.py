"""Analyze cross-creator patterns and consensus insights."""

from typing import List, Dict, Any, Optional
from collections import Counter
from datetime import datetime, timedelta
import logging
from src.db import get_client

logger = logging.getLogger(__name__)


def analyze_cross_creator_patterns(
    niche: Optional[str] = None,
    days: int = 30
) -> Dict[str, Any]:
    """Analyze patterns across multiple creators.

    Args:
        niche: Filter by niche
        days: Look back N days

    Returns:
        Dict with cross-creator analysis

    Example:
        {
          'total_creators': 10,
          'consensus_topics': [...],
          'divergent_topics': [...],
          'adoption_patterns': {...}
        }
    """
    supabase = get_client()

    # Get recent nuggets
    cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()

    query = supabase.table('nuggets') \
        .select('*') \
        .gte('created_at', cutoff_date)

    if niche:
        niche_response = supabase.table('niches').select('id').eq('name', niche).execute()
        if niche_response.data:
            query = query.eq('niche_id', niche_response.data[0]['id'])

    response = query.execute()
    nuggets = response.data

    # Group by creator
    creators = {}
    for nugget in nuggets:
        creator = nugget.get('creator', 'Unknown')
        if creator not in creators:
            creators[creator] = []
        creators[creator].append(nugget)

    # Analyze categories each creator focuses on
    creator_categories = {}
    for creator, creator_nuggets in creators.items():
        categories = [n.get('category', '') for n in creator_nuggets if n.get('category')]
        creator_categories[creator] = Counter(categories)

    # Find consensus topics (categories discussed by 50%+ of creators)
    all_categories = [cat for cats in creator_categories.values() for cat in cats]
    category_creator_count = Counter()

    for category in set(all_categories):
        creators_discussing = len([c for c, cats in creator_categories.items() if category in cats])
        category_creator_count[category] = creators_discussing

    consensus_threshold = len(creators) * 0.5
    consensus_topics = [
        {
            'category': cat,
            'creator_count': count,
            'percentage': round((count / len(creators)) * 100, 1)
        }
        for cat, count in category_creator_count.items()
        if count >= consensus_threshold
    ]

    # Find divergent topics (discussed by only 1-2 creators)
    divergent_topics = [
        {
            'category': cat,
            'creator_count': count
        }
        for cat, count in category_creator_count.items()
        if count <= 2
    ]

    return {
        'total_creators': len(creators),
        'total_nuggets': len(nuggets),
        'consensus_topics': sorted(consensus_topics, key=lambda x: x['creator_count'], reverse=True),
        'divergent_topics': divergent_topics[:10],
        'creator_focus': {
            creator: [cat for cat, _ in cats.most_common(3)]
            for creator, cats in creator_categories.items()
        }
    }


def get_consensus_insights(
    topic: str,
    min_creators: int = 3
) -> List[Dict[str, Any]]:
    """Get insights where multiple creators agree on a topic.

    Args:
        topic: Topic keyword to search
        min_creators: Minimum creators needed for consensus

    Returns:
        List of consensus insights

    Example:
        [{
          'insight_theme': 'Thumbnails should use high contrast',
          'creators': ['Creator A', 'Creator B', 'Creator C'],
          'nugget_ids': [...],
          'consensus_strength': 0.85
        }]
    """
    supabase = get_client()

    # Search for nuggets containing topic
    response = supabase.table('nuggets') \
        .select('*') \
        .ilike('insight', f'%{topic}%') \
        .execute()

    nuggets = response.data

    if len(nuggets) < min_creators:
        return []

    # Group by creator
    creators = list(set([n.get('creator', '') for n in nuggets if n.get('creator')]))

    if len(creators) < min_creators:
        return []

    # Simple consensus detection based on similar insights
    # In production, could use LLM to detect semantic similarity
    consensus_insights = [{
        'insight_theme': topic,
        'creators': creators,
        'creator_count': len(creators),
        'nugget_count': len(nuggets),
        'sample_insights': [n['insight'] for n in nuggets[:5]],
        'consensus_strength': min(1.0, len(creators) / 10)  # Cap at 10 creators
    }]

    return consensus_insights


def compare_creator_approaches(
    creator_a: str,
    creator_b: str
) -> Dict[str, Any]:
    """Compare two creators' approaches and philosophies.

    Args:
        creator_a: First creator name
        creator_b: Second creator name

    Returns:
        Dict with comparison analysis
    """
    supabase = get_client()

    # Get nuggets for both creators
    nuggets_a = supabase.table('nuggets').select('*').eq('creator', creator_a).execute().data
    nuggets_b = supabase.table('nuggets').select('*').eq('creator', creator_b).execute().data

    if not nuggets_a or not nuggets_b:
        return {'error': 'Insufficient data for comparison'}

    # Compare categories
    categories_a = Counter([n.get('category', '') for n in nuggets_a if n.get('category')])
    categories_b = Counter([n.get('category', '') for n in nuggets_b if n.get('category')])

    shared_categories = set(categories_a.keys()) & set(categories_b.keys())
    unique_to_a = set(categories_a.keys()) - set(categories_b.keys())
    unique_to_b = set(categories_b.keys()) - set(categories_a.keys())

    # Compare first-hand vs analysis style
    first_hand_a = len([n for n in nuggets_a if n.get('is_first_hand')])
    first_hand_b = len([n for n in nuggets_b if n.get('is_first_hand')])

    first_hand_rate_a = first_hand_a / len(nuggets_a) if nuggets_a else 0
    first_hand_rate_b = first_hand_b / len(nuggets_b) if nuggets_b else 0

    # Compare average scores
    avg_actionability_a = sum(n.get('actionability_score', 0) for n in nuggets_a) / len(nuggets_a)
    avg_actionability_b = sum(n.get('actionability_score', 0) for n in nuggets_b) / len(nuggets_b)

    avg_credibility_a = sum(n.get('credibility_score', 0) for n in nuggets_a) / len(nuggets_a)
    avg_credibility_b = sum(n.get('credibility_score', 0) for n in nuggets_b) / len(nuggets_b)

    return {
        'creator_a': creator_a,
        'creator_b': creator_b,
        'nugget_count_a': len(nuggets_a),
        'nugget_count_b': len(nuggets_b),
        'shared_categories': list(shared_categories),
        'unique_to_a': list(unique_to_a),
        'unique_to_b': list(unique_to_b),
        'first_hand_rate_a': round(first_hand_rate_a, 2),
        'first_hand_rate_b': round(first_hand_rate_b, 2),
        'avg_actionability_a': round(avg_actionability_a, 1),
        'avg_actionability_b': round(avg_actionability_b, 1),
        'avg_credibility_a': round(avg_credibility_a, 1),
        'avg_credibility_b': round(avg_credibility_b, 1),
        'style_comparison': {
            creator_a: 'Practitioner' if first_hand_rate_a > 0.7 else 'Analyst',
            creator_b: 'Practitioner' if first_hand_rate_b > 0.7 else 'Analyst'
        }
    }
