"""Detect trending topics across creators."""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta, timezone
from collections import Counter
import logging
from src.db import get_client
from src.extract.embeddings import generate_embedding

logger = logging.getLogger(__name__)


def detect_trending_topics(
    niche: Optional[str] = None,
    days: int = 7,
    min_creators: int = 2,
    limit: int = 10
) -> List[Dict[str, Any]]:
    """Detect trending topics being discussed by multiple creators.

    Args:
        niche: Filter by niche
        days: Look back N days
        min_creators: Minimum number of creators discussing topic
        limit: Max trending topics to return

    Returns:
        List of trending topics with metadata

    Example:
        [{
          'topic': 'AI automation tools',
          'creator_count': 5,
          'nugget_count': 12,
          'creators': ['Creator A', 'Creator B', ...],
          'sample_insights': [...],
          'trend_score': 85
        }]
    """
    supabase = get_client()

    # Get recent nuggets
    cutoff_date = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()

    query = supabase.table('nuggets') \
        .select('*, niches(name)') \
        .gte('created_at', cutoff_date)

    if niche:
        niche_response = supabase.table('niches').select('id').eq('name', niche).execute()
        if niche_response.data:
            query = query.eq('niche_id', niche_response.data[0]['id'])

    response = query.execute()
    nuggets = response.data

    logger.info(f"[Trends] Analyzing {len(nuggets)} recent nuggets")

    # Group nuggets by semantic similarity using embeddings
    topics = find_topic_clusters(nuggets, min_creators=min_creators)

    # Calculate trend scores
    for topic in topics:
        # Trend score based on:
        # - Creator count (40%)
        # - Nugget count (30%)
        # - Recency (30%)

        creator_score = (topic['creator_count'] / 10) * 40  # Cap at 10 creators
        nugget_score = (topic['nugget_count'] / 20) * 30  # Cap at 20 nuggets

        # Recency: average age of nuggets
        nugget_ages = []
        for nug_id in topic['nugget_ids']:
            nugget = next((n for n in nuggets if n['id'] == nug_id), None)
            if nugget:
                created = datetime.fromisoformat(nugget['created_at'].replace('Z', '+00:00'))
                age_hours = (datetime.now(timezone.utc) - created).total_seconds() / 3600
                nugget_ages.append(age_hours)

        avg_age_hours = sum(nugget_ages) / len(nugget_ages) if nugget_ages else days * 24
        recency_score = max(0, (1 - (avg_age_hours / (days * 24)))) * 30

        topic['trend_score'] = round(creator_score + nugget_score + recency_score, 1)

    # Sort by trend score
    topics.sort(key=lambda t: t['trend_score'], reverse=True)

    return topics[:limit]


def find_topic_clusters(
    nuggets: List[Dict[str, Any]],
    min_creators: int = 2,
    similarity_threshold: float = 0.75
) -> List[Dict[str, Any]]:
    """Group nuggets into topic clusters based on semantic similarity.

    Args:
        nuggets: List of nugget dicts
        min_creators: Minimum creators per topic
        similarity_threshold: Embedding similarity threshold (0-1)

    Returns:
        List of topic clusters
    """
    from sklearn.cluster import DBSCAN
    import numpy as np

    if not nuggets:
        return []

    # Get or generate embeddings
    embeddings = []
    valid_nuggets = []

    for nugget in nuggets:
        if nugget.get('embedding'):
            embeddings.append(nugget['embedding'])
            valid_nuggets.append(nugget)

    if len(embeddings) < min_creators:
        logger.warning(f"[Trends] Not enough nuggets with embeddings")
        return []

    # Cluster using DBSCAN
    embeddings_array = np.array(embeddings)
    clustering = DBSCAN(eps=1 - similarity_threshold, min_samples=min_creators, metric='cosine')
    labels = clustering.fit_predict(embeddings_array)

    # Group by cluster
    clusters = {}
    for idx, label in enumerate(labels):
        if label == -1:  # Noise
            continue

        if label not in clusters:
            clusters[label] = []

        clusters[label].append(valid_nuggets[idx])

    # Format topic clusters
    topics = []

    for cluster_id, cluster_nuggets in clusters.items():
        # Get unique creators
        creators = list(set([n['creator'] for n in cluster_nuggets if n.get('creator')]))

        if len(creators) < min_creators:
            continue

        # Extract common keywords from insights
        all_words = ' '.join([n['insight'] for n in cluster_nuggets]).lower().split()
        common_words = Counter(all_words).most_common(5)
        topic_name = ' '.join([word for word, count in common_words if len(word) > 4])

        topics.append({
            'topic': topic_name or f'Topic {cluster_id}',
            'creator_count': len(creators),
            'nugget_count': len(cluster_nuggets),
            'creators': creators,
            'nugget_ids': [n['id'] for n in cluster_nuggets],
            'sample_insights': [n['insight'] for n in cluster_nuggets[:3]],
            'categories': list(set([n.get('category', '') for n in cluster_nuggets if n.get('category')]))
        })

    return topics


def get_trending_keywords(
    niche: Optional[str] = None,
    days: int = 7,
    limit: int = 20
) -> List[Dict[str, Any]]:
    """Extract trending keywords from recent nuggets.

    Args:
        niche: Filter by niche
        days: Look back N days
        limit: Max keywords

    Returns:
        List of trending keywords with frequency
    """
    supabase = get_client()

    # Get recent nuggets
    cutoff_date = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()

    query = supabase.table('nuggets') \
        .select('insight, category') \
        .gte('created_at', cutoff_date)

    if niche:
        niche_response = supabase.table('niches').select('id').eq('name', niche).execute()
        if niche_response.data:
            query = query.eq('niche_id', niche_response.data[0]['id'])

    response = query.execute()
    nuggets = response.data

    # Extract keywords (simple approach - can be enhanced with NLP)
    all_text = ' '.join([n['insight'] for n in nuggets]).lower()

    # Remove common words
    stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
                  'of', 'with', 'by', 'from', 'up', 'about', 'into', 'through', 'during',
                  'before', 'after', 'above', 'below', 'between', 'under', 'again', 'further',
                  'then', 'once', 'here', 'there', 'when', 'where', 'why', 'how', 'all', 'both',
                  'each', 'few', 'more', 'most', 'other', 'some', 'such', 'than', 'too', 'very',
                  'can', 'will', 'just', 'should', 'now', 'use', 'using', 'that', 'this', 'these',
                  'those', 'your', 'their', 'his', 'her', 'its'}

    words = [w for w in all_text.split() if len(w) > 3 and w not in stop_words]

    # Count frequency
    word_counts = Counter(words)

    trending_keywords = [
        {
            'keyword': word,
            'frequency': count,
            'trending_score': count  # Can be enhanced with time-based weighting
        }
        for word, count in word_counts.most_common(limit)
    ]

    return trending_keywords
