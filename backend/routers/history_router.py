"""
CodeGuard AI - Phase 7: History & Project Management API Router
Endpoints for Projects, Analysis History, Refactoring History,
Verification History, Audit Report History, and Quality Trends.
"""

import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend import database as db
from backend.security import get_current_user, log_and_mask_exception

router = APIRouter(tags=["History & Projects"])


# ============================================================
# SCHEMAS
# ============================================================

class ProjectCreate(BaseModel):
    project_name: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=1000)


class ProjectUpdate(BaseModel):
    project_name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)


class SaveAnalysisRequest(BaseModel):
    project_id: str = Field(..., min_length=1)
    filename: str = Field(..., min_length=1, max_length=255)
    programming_language: str = Field(..., min_length=1)
    file_hash: str = Field(default="")
    loc: float = Field(default=0)
    cyclomatic_complexity: float = Field(default=0)
    branch_count: float = Field(default=0)
    structural_risk: float = Field(default=0)
    ai_defect_probability: float = Field(default=0)
    hybrid_risk: float = Field(default=0)
    final_risk_level: str = Field(default="UNKNOWN")
    analysis_status: str = Field(default="COMPLETED")
    raw_metrics: dict = Field(default_factory=dict)
    raw_analysis: dict = Field(default_factory=dict)
    model_version: str = Field(default="1.0")


class SaveRefactoringRequest(BaseModel):
    analysis_id: str = Field(..., min_length=1)
    project_id: str = Field(..., min_length=1)
    provider_used: str = Field(default="")
    accepted_or_rejected: str = Field(default="PENDING")
    summary_of_changes: List[str] = Field(default_factory=list)
    verification_status: str = Field(default="NOT RUN")


class UpdateRefactoringVerificationRequest(BaseModel):
    verification_status: str = Field(..., min_length=1)


class SaveVerificationRequest(BaseModel):
    analysis_id: str = Field(..., min_length=1)
    project_id: str = Field(..., min_length=1)
    before_metrics: dict = Field(default_factory=dict)
    after_metrics: dict = Field(default_factory=dict)
    verification_status: str = Field(default="NOT RUN")
    syntax_status: str = Field(default="NOT RUN")
    automated_test_status: str = Field(default="NOT AVAILABLE")
    behavioural_equivalence_status: str = Field(default="NOT PROVEN")


class SaveReportRequest(BaseModel):
    project_id: str = Field(..., min_length=1)
    analysis_id: Optional[str] = Field(default=None)
    report_filename: str = Field(..., min_length=1, max_length=255)
    report_status: str = Field(default="AVAILABLE")


# ============================================================
# HELPER
# ============================================================

def _require_project(project_id: str, user_id: Optional[str] = None):
    project = db.get_project(project_id, user_id=user_id)
    if project is None:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
    return project


def _require_analysis(analysis_id: str, user_id: Optional[str] = None):
    record = db.get_analysis(analysis_id, user_id=user_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Analysis '{analysis_id}' not found.")
    return record


# ============================================================
# PROJECT ENDPOINTS
# ============================================================

@router.post("/projects", status_code=status.HTTP_201_CREATED, summary="Create a new project")
def create_project(body: ProjectCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    """Create a new project. project_name must be unique."""
    project_id = str(uuid.uuid4())
    try:
        project = db.create_project(
            project_id,
            body.project_name.strip(),
            body.description.strip(),
            user_id=current_user.get("id"),
        )
    except Exception as exc:
        if "UNIQUE constraint" in str(exc):
            raise HTTPException(status_code=409, detail=f"A project named '{body.project_name}' already exists.")
        raise log_and_mask_exception(exc, "Could not create project")
    return project


@router.get("/projects", summary="List all projects")
def list_projects(current_user: Dict[str, Any] = Depends(get_current_user)):
    """Return all projects ordered by creation date (newest first)."""
    try:
        projects = db.list_projects(user_id=current_user.get("id"))
    except Exception as exc:
        raise log_and_mask_exception(exc, "Could not list projects")
    return {"projects": projects, "count": len(projects)}


@router.get("/projects/{project_id}", summary="Get a single project")
def get_project(project_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """Return a project by ID including its analysis count."""
    project = _require_project(project_id, user_id=current_user.get("id"))
    analyses = db.list_analyses(project_id=project_id, limit=1000, user_id=current_user.get("id"))
    project["analysis_count"] = len(analyses)
    return project


@router.put("/projects/{project_id}", summary="Rename or update a project")
def update_project(project_id: str, body: ProjectUpdate, current_user: Dict[str, Any] = Depends(get_current_user)):
    """Update project_name and/or description."""
    _require_project(project_id, user_id=current_user.get("id"))
    try:
        updated = db.update_project(
            project_id,
            name=body.project_name.strip() if body.project_name else None,
            description=body.description.strip() if body.description is not None else None,
            user_id=current_user.get("id"),
        )
    except Exception as exc:
        if "UNIQUE constraint" in str(exc):
            raise HTTPException(status_code=409, detail=f"A project named '{body.project_name}' already exists.")
        raise log_and_mask_exception(exc, "Could not update project")
    return updated


@router.delete("/projects/{project_id}", summary="Delete a project and all its history")
def delete_project(project_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    Permanently delete a project and ALL associated analysis, refactoring,
    verification and report database records.
    Report PDF files on disk are NOT automatically removed.
    The built-in 'default-project' cannot be deleted.
    """
    if project_id == "default-project":
        raise HTTPException(
            status_code=403,
            detail="The Default Project cannot be deleted. It is a system-managed project."
        )
    _require_project(project_id, user_id=current_user.get("id"))
    try:
        success = db.delete_project(project_id, user_id=current_user.get("id"))
    except Exception as exc:
        raise log_and_mask_exception(exc, "Could not delete project")
    if not success:
        raise HTTPException(status_code=400, detail="Project deletion failed.")
    return {"deleted": True, "project_id": project_id}


# ============================================================
# ANALYSIS HISTORY ENDPOINTS
# ============================================================

@router.post("/history/analyses", status_code=status.HTTP_201_CREATED, summary="Save an analysis result")
def save_analysis(body: SaveAnalysisRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    """Persist a completed analysis result to the database."""
    _require_project(body.project_id, user_id=current_user.get("id"))
    analysis_id = str(uuid.uuid4())
    try:
        record = db.save_analysis(
            analysis_id=analysis_id,
            project_id=body.project_id,
            filename=body.filename,
            programming_language=body.programming_language,
            file_hash=body.file_hash,
            loc=body.loc,
            cyclomatic_complexity=body.cyclomatic_complexity,
            branch_count=body.branch_count,
            structural_risk=body.structural_risk,
            ai_defect_probability=body.ai_defect_probability,
            hybrid_risk=body.hybrid_risk,
            final_risk_level=body.final_risk_level,
            analysis_status=body.analysis_status,
            raw_metrics=body.raw_metrics,
            raw_analysis=body.raw_analysis,
            model_version=body.model_version,
            user_id=current_user.get("id"),
        )
    except Exception as exc:
        raise log_and_mask_exception(exc, "Could not save analysis")
    return record


@router.get("/history/analyses", summary="List analysis history")
def list_analyses(
    project_id: Optional[str] = Query(default=None),
    language: Optional[str] = Query(default=None),
    risk_level: Optional[str] = Query(default=None),
    filename: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """
    List analysis records with optional filters.
    Historical values are always returned as originally recorded —
    they are never recalculated.
    """
    try:
        records = db.list_analyses(
            project_id=project_id,
            language=language,
            risk_level=risk_level,
            filename_search=filename,
            limit=limit,
            offset=offset,
            user_id=current_user.get("id"),
        )
    except Exception as exc:
        raise log_and_mask_exception(exc, "Could not list analyses")
    return {"analyses": records, "count": len(records)}


@router.get("/history/analyses/{analysis_id}", summary="Get a single historical analysis")
def get_analysis(analysis_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    Return a single historical analysis record.
    Values reflect exactly what the engine returned at analysis time.
    """
    record = _require_analysis(analysis_id, user_id=current_user.get("id"))
    return record


@router.get("/history/compare", summary="Compare two historical analyses side by side")
def compare_analyses(
    first_id: str = Query(..., description="First analysis ID"),
    second_id: str = Query(..., description="Second analysis ID"),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """
    Return a structured side-by-side comparison of two historical analyses.
    Delta and percentage change are computed from stored values only.
    """
    try:
        result = db.compare_analyses(first_id, second_id, user_id=current_user.get("id"))
    except Exception as exc:
        raise log_and_mask_exception(exc, "Comparison failed")
    if result is None:
        raise HTTPException(status_code=404, detail="One or both analyses not found.")
    return result


# ============================================================
# QUALITY TRENDS ENDPOINT
# ============================================================

@router.get("/history/trends/{project_id}", summary="Get quality trend data for a project")
def get_trends(
    project_id: str,
    filename: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None, description="ISO-8601 start date"),
    date_to: Optional[str] = Query(default=None, description="ISO-8601 end date"),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """
    Return time-series trend data for quality metrics within a project.
    Only recorded data is returned — no interpolation or fabrication.
    """
    _require_project(project_id, user_id=current_user.get("id"))
    try:
        result = db.get_trends(
            project_id=project_id,
            filename=filename,
            date_from=date_from,
            date_to=date_to,
            user_id=current_user.get("id"),
        )
    except Exception as exc:
        raise log_and_mask_exception(exc, "Could not retrieve trends")
    return result


# ============================================================
# REFACTORING HISTORY ENDPOINTS
# ============================================================

@router.post("/history/refactoring", status_code=status.HTTP_201_CREATED, summary="Save a refactoring record")
def save_refactoring(body: SaveRefactoringRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    _require_project(body.project_id, user_id=current_user.get("id"))
    _require_analysis(body.analysis_id, user_id=current_user.get("id"))
    refactoring_id = str(uuid.uuid4())
    try:
        record = db.save_refactoring(
            refactoring_id=refactoring_id,
            analysis_id=body.analysis_id,
            project_id=body.project_id,
            provider_used=body.provider_used,
            accepted_or_rejected=body.accepted_or_rejected,
            summary_of_changes=body.summary_of_changes,
            verification_status=body.verification_status,
            user_id=current_user.get("id"),
        )
    except Exception as exc:
        raise log_and_mask_exception(exc, "Could not save refactoring")
    return record


@router.get("/history/refactoring", summary="List refactoring history")
def list_refactoring(
    project_id: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    try:
        records = db.list_refactoring_history(
            project_id=project_id,
            limit=limit,
            offset=offset,
            user_id=current_user.get("id"),
        )
    except Exception as exc:
        raise log_and_mask_exception(exc, "Could not list refactoring history")
    return {"refactoring_history": records, "count": len(records)}


@router.patch("/history/refactoring/{refactoring_id}/verification", summary="Update verification status of a refactoring record")
def update_refactoring_verification(
    refactoring_id: str,
    body: UpdateRefactoringVerificationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    record = db.get_refactoring(refactoring_id, user_id=current_user.get("id"))
    if record is None:
        raise HTTPException(status_code=404, detail=f"Refactoring record '{refactoring_id}' not found.")
    ok = db.update_refactoring_verification_status(
        refactoring_id,
        body.verification_status,
        user_id=current_user.get("id"),
    )
    return {"success": ok, "refactoring_id": refactoring_id, "verification_status": body.verification_status}


# ============================================================
# VERIFICATION HISTORY ENDPOINTS
# ============================================================

@router.post("/history/verification", status_code=status.HTTP_201_CREATED, summary="Save a verification record")
def save_verification(body: SaveVerificationRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    _require_project(body.project_id, user_id=current_user.get("id"))
    _require_analysis(body.analysis_id, user_id=current_user.get("id"))
    verification_id = str(uuid.uuid4())
    try:
        record = db.save_verification(
            verification_id=verification_id,
            analysis_id=body.analysis_id,
            project_id=body.project_id,
            before_metrics=body.before_metrics,
            after_metrics=body.after_metrics,
            verification_status=body.verification_status,
            syntax_status=body.syntax_status,
            automated_test_status=body.automated_test_status,
            behavioural_equivalence_status=body.behavioural_equivalence_status,
            user_id=current_user.get("id"),
        )
    except Exception as exc:
        raise log_and_mask_exception(exc, "Could not save verification")
    return record


@router.get("/history/verification", summary="List verification history")
def list_verification(
    project_id: Optional[str] = Query(default=None),
    analysis_id: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    try:
        records = db.list_verification_history(
            project_id=project_id,
            analysis_id=analysis_id,
            limit=limit,
            offset=offset,
            user_id=current_user.get("id"),
        )
    except Exception as exc:
        raise log_and_mask_exception(exc, "Could not list verification history")
    return {"verification_history": records, "count": len(records)}


# ============================================================
# AUDIT REPORT HISTORY ENDPOINTS
# ============================================================

@router.post("/history/reports", status_code=status.HTTP_201_CREATED, summary="Register a generated report")
def save_report(body: SaveReportRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    """Register a generated PDF report in the database."""
    _require_project(body.project_id, user_id=current_user.get("id"))
    if body.analysis_id:
        _require_analysis(body.analysis_id, user_id=current_user.get("id"))
    safe_name = Path(body.report_filename).name
    if not safe_name:
        raise HTTPException(status_code=400, detail="Invalid report filename.")
    report_id = str(uuid.uuid4())
    try:
        record = db.save_report(
            report_id=report_id,
            project_id=body.project_id,
            analysis_id=body.analysis_id,
            report_filename=safe_name,
            report_status=body.report_status,
            user_id=current_user.get("id"),
        )
    except Exception as exc:
        raise log_and_mask_exception(exc, "Could not save report record")
    return record


@router.get("/history/reports", summary="List report history")
def list_reports(
    project_id: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    try:
        records = db.list_reports(
            project_id=project_id,
            limit=limit,
            offset=offset,
            user_id=current_user.get("id"),
        )
    except Exception as exc:
        raise log_and_mask_exception(exc, "Could not list reports")

    # Annotate each record with a file_available flag without exposing server paths
    for r in records:
        file_path = db.get_report_file_path(r.get("report_filename", ""))
        r["file_available"] = file_path is not None
    return {"reports": records, "count": len(records)}


@router.get("/history/reports/{report_id}/download", summary="Download a historical PDF report")
def download_report(report_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    Stream a previously generated PDF report.
    Historical reports preserve the original recorded results.
    Never regenerates a report from current analysis data.
    """
    record = db.get_report(report_id, user_id=current_user.get("id"))
    if record is None:
        raise HTTPException(status_code=404, detail="Report record not found.")

    file_path = db.get_report_file_path(record.get("report_filename", ""))
    if file_path is None:
        raise HTTPException(
            status_code=404,
            detail="Report file is not available on disk. It may have been removed."
        )

    return FileResponse(
        path=str(file_path),
        media_type="application/pdf",
        filename=record["report_filename"],
    )
