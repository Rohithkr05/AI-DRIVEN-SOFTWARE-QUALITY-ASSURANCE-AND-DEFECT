"""
CodeGuard AI - Recommendations Module
"""

from src.recommendations.recommendation_engine import (
    RecommendationEngine,
    generate_recommendations,
    generate_optimization_plan,
)

__all__ = [
    "RecommendationEngine",
    "generate_recommendations",
    "generate_optimization_plan",
]
