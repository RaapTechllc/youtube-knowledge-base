"""Multi-niche support and cross-niche analytics."""

from src.niches.prompts import get_niche_prompt, NICHE_CONFIGS
from src.niches.analyzer import analyze_cross_niche_insights, compare_niches
from src.niches.recommender import recommend_niches, get_niche_recommendations

__all__ = [
    "get_niche_prompt",
    "NICHE_CONFIGS",
    "analyze_cross_niche_insights",
    "compare_niches",
    "recommend_niches",
    "get_niche_recommendations"
]
