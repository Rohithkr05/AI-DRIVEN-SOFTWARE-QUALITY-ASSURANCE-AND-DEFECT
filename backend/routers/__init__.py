"""
CodeGuard AI - Backend Routers
Exposes modular API routers for CodeGuard AI backend services.
"""

from backend.routers.refactor_router import router as refactor_router
from backend.routers.verify_router import router as verify_router
from backend.routers.history_router import router as history_router
from backend.routers.recommendation_router import router as recommendation_router

__all__ = ["refactor_router", "verify_router", "history_router", "recommendation_router"]
