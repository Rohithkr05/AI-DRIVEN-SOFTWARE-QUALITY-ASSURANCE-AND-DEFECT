"""
============================================================
CODEGUARD AI – PHASE 8: RECOMMENDATION & OPTIMIZATION API ROUTER
============================================================
Exposes REST endpoints for:
- POST /recommendations/generate (generate recommendations & optimization plan)
- GET  /recommendations (list with project/analysis/priority/status filters)
- GET  /recommendations/{recommendation_id} (fetch single recommendation)
- PUT  /recommendations/{recommendation_id}/status (update status)
- GET  /recommendations/project/{project_id} (project recommendations + insights + plan)
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from backend import database as db
from backend.security import get_current_user
from src.recommendations.recommendation_engine import (
    generate_recommendations,
    generate_optimization_plan,
)

router = APIRouter(prefix="/recommendations", tags=["Recommendations & Optimization"])


# ============================================================
# PYDANTIC SCHEMAS
# ============================================================

class GenerateRecommendationsRequest(BaseModel):
    analysis_data: Dict[str, Any] = Field(..., description="Full analysis response dict or metrics")
    project_id: Optional[str] = Field(default=None, description="Optional target project ID")
    analysis_id: Optional[str] = Field(default=None, description="Optional associated analysis ID")
    save_to_db: bool = Field(default=True, description="Whether to persist generated recommendations to SQLite")


class StatusUpdateRequest(BaseModel):
    status: str = Field(..., description="New status: PENDING, IN_PROGRESS, COMPLETED, or DISMISSED")


# ============================================================
# ENDPOINTS
# ============================================================

@router.post("/generate", status_code=status.HTTP_200_OK)
def generate_quality_recommendations(
    payload: GenerateRecommendationsRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """
    Generate structured, evidence-based recommendations and a phased
    optimization plan from software analysis metrics and ML signals.
    Optionally persists recommendations to SQLite database.
    """
    project_id = payload.project_id
    analysis_id = payload.analysis_id
    uid = current_user.get("id")

    # If project_id provided, ensure project exists and belongs to user
    if project_id:
        proj = db.get_project(project_id, user_id=uid)
        if not proj:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project with ID '{project_id}' not found.",
            )

    # Generate recommendations using the engine
    recs = generate_recommendations(
        analysis_data=payload.analysis_data,
        project_id=project_id,
        analysis_id=analysis_id,
    )

    # Build phased optimization plan
    plan = generate_optimization_plan(recs)

    # Persist to database if requested and project_id is available
    saved_recs = []
    if payload.save_to_db and project_id:
        db_analysis_id = analysis_id
        if db_analysis_id and not db.get_analysis(db_analysis_id, user_id=uid):
            db_analysis_id = None

        # Check existing recommendations for this analysis to avoid duplicate insertions
        existing = []
        if analysis_id:
            existing = db.list_recommendations(analysis_id=analysis_id, user_id=uid)
        existing_titles = {r["title"] for r in existing}

        for rec in recs:
            if rec["title"] in existing_titles:
                # Reuse existing record
                match = next((r for r in existing if r["title"] == rec["title"]), rec)
                saved_recs.append(match)
                continue

            try:
                saved = db.save_recommendation(
                    recommendation_id=rec["recommendation_id"],
                    project_id=project_id,
                    analysis_id=db_analysis_id,
                    title=rec["title"],
                    description=rec["description"],
                    detected_issue=rec["detected_issue"],
                    evidence=rec["evidence"],
                    severity=rec["severity"],
                    priority=rec["priority"],
                    suggested_action=rec["suggested_action"],
                    expected_benefit=rec["expected_benefit"],
                    verification_method=rec["verification_method"],
                    source_of_recommendation=rec["source_of_recommendation"],
                    status=rec.get("status", "PENDING"),
                    user_id=uid,
                )
                saved_recs.append(saved)
            except Exception as e:
                # Fallback to in-memory recommendation if DB save encounters unexpected constraint
                saved_recs.append(rec)
        recs = saved_recs

    return {
        "success": True,
        "count": len(recs),
        "recommendations": recs,
        "optimization_plan": plan,
    }


@router.get("", status_code=status.HTTP_200_OK)
def list_all_recommendations(
    project_id: Optional[str] = Query(None, description="Filter by project ID"),
    analysis_id: Optional[str] = Query(None, description="Filter by analysis ID"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status"),
    priority: Optional[str] = Query(None, description="Filter by priority (CRITICAL, HIGH, MEDIUM, LOW)"),
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """
    List recommendations from SQLite with optional filtering by project,
    analysis, status, and priority. Sorted CRITICAL -> HIGH -> MEDIUM -> LOW.
    """
    recs = db.list_recommendations(
        project_id=project_id,
        analysis_id=analysis_id,
        status=status_filter,
        priority=priority,
        limit=limit,
        offset=offset,
        user_id=current_user.get("id"),
    )
    return {
        "success": True,
        "count": len(recs),
        "recommendations": recs,
    }


@router.get("/project/{project_id}", status_code=status.HTTP_200_OK)
def get_project_recommendations_and_insights(
    project_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """
    Fetch all recommendations, historical insights (recurring problems, completion rate),
    and the optimization plan for a specific project.
    """
    uid = current_user.get("id")
    proj = db.get_project(project_id, user_id=uid)
    if not proj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID '{project_id}' not found.",
        )

    recommendations = db.list_recommendations(project_id=project_id, user_id=uid)
    insights = db.get_historical_insights(project_id=project_id, user_id=uid)
    optimization_plan = generate_optimization_plan(recommendations)

    return {
        "success": True,
        "project_id": project_id,
        "project_name": proj.get("project_name", ""),
        "count": len(recommendations),
        "recommendations": recommendations,
        "historical_insights": insights,
        "optimization_plan": optimization_plan,
    }


@router.get("/{recommendation_id}", status_code=status.HTTP_200_OK)
def get_single_recommendation(
    recommendation_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Fetch details of a single recommendation by its UUID."""
    rec = db.get_recommendation(recommendation_id, user_id=current_user.get("id"))
    if not rec:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Recommendation with ID '{recommendation_id}' not found.",
        )
    return {
        "success": True,
        "recommendation": rec,
    }


@router.put("/{recommendation_id}/status", status_code=status.HTTP_200_OK)
def update_recommendation_status(
    recommendation_id: str,
    payload: StatusUpdateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """
    Update the lifecycle status of a recommendation.
    Valid statuses: PENDING, IN_PROGRESS, COMPLETED, DISMISSED.
    """
    uid = current_user.get("id")
    rec = db.get_recommendation(recommendation_id, user_id=uid)
    if not rec:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Recommendation with ID '{recommendation_id}' not found.",
        )

    status_upper = payload.status.upper()
    if status_upper not in db.VALID_REC_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status '{payload.status}'. Must be one of: {sorted(list(db.VALID_REC_STATUSES))}",
        )

    updated = db.update_recommendation_status(recommendation_id, status_upper, user_id=uid)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update recommendation status.",
        )

    updated_rec = db.get_recommendation(recommendation_id, user_id=uid)
    return {
        "success": True,
        "message": f"Recommendation status updated to {status_upper}",
        "recommendation": updated_rec,
    }
