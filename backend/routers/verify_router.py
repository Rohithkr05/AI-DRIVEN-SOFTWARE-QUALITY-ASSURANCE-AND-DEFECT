"""
CodeGuard AI - Verification API Router (Phase 5)
Implements the POST /verify endpoint for re-analyzing refactored code,
running non-destructive multi-language syntax/compilation checks, and
generating before-and-after quality metric comparisons.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, Field

from src.verification.verification_service import (
    verify_refactoring,
    LANGUAGE_MAP,
    LANGUAGE_EXTENSIONS,
)
from backend.config import get_settings
from backend.security import rate_limit, log_and_mask_exception, get_current_user

settings = get_settings()

# Constants & Configuration
MAX_CODE_LENGTH = 500_000      # 500 KB limit for source code payload
MAX_FILENAME_LENGTH = 255      # Standard filesystem max filename length

router = APIRouter(tags=["Verification"])


# ============================================================
# SCHEMAS
# ============================================================

class VerifyRequest(BaseModel):
    original_code: str = Field(..., description="Original baseline source code")
    refactored_code: str = Field(..., description="Refactored candidate source code to verify")
    filename: str = Field(..., description="Filename including extension matching language")
    language: str = Field(..., description="Programming language: Python, Java, C, or C++")
    original_analysis: Optional[Dict[str, Any]] = Field(default=None, description="Previous analysis result from /analyze")
    refactoring_accepted: Optional[bool] = Field(default=True, description="Refactoring acceptance status")


class VerifyResponse(BaseModel):
    success: bool = Field(..., description="Indicates if verification pipeline completed successfully")
    refactoring_accepted: bool = Field(default=True, description="Whether the refactoring candidate is accepted")
    filename: str = Field(..., description="Validated filename")
    language: str = Field(..., description="Authoritative normalized programming language")
    original_analysis: Dict[str, Any] = Field(..., description="Baseline quality and defect analysis")
    refactored_analysis: Optional[Dict[str, Any]] = Field(default=None, description="Re-analyzed quality and defect metrics for refactored code")
    metric_comparison: Dict[str, Any] = Field(default_factory=dict, description="Before-and-after metric differences")
    verification_checks: Dict[str, Any] = Field(..., description="Independent checks: static_analysis, syntax_compilation, test_execution, behavioral_equivalence")
    improvements: List[Dict[str, Any]] = Field(default_factory=list, description="List of improved quality metrics")
    regressions: List[Dict[str, Any]] = Field(default_factory=list, description="List of regressed metrics")
    unchanged_metrics: List[Dict[str, Any]] = Field(default_factory=list, description="List of unchanged metrics")
    unavailable_checks: List[Dict[str, Any]] = Field(default_factory=list, description="Checks that could not be executed or proven")
    overall_verification_status: str = Field(..., description="Overall verification outcome: PASSED, FAILED, NOT RUN, NOT AVAILABLE, or NOT PROVEN")
    explanation: str = Field(..., description="Comprehensive explanation of verification results and research notes")


# ============================================================
# ENDPOINT: POST /verify
# ============================================================

@router.post(
    "/verify",
    response_model=VerifyResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(rate_limit("verify", max_requests=settings.RATE_LIMIT_VERIFY_PER_MIN, window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS))],
    summary="Re-analyze and verify refactored code candidate",
    description="Independently re-analyzes refactored code, performs non-destructive syntax checks, compares metrics, and classifies verification status."
)
async def verify_code_candidate(
    request: VerifyRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
) -> VerifyResponse:
    # --------------------------------------------------------
    # 1. Validate Original Code Presence & Size
    # --------------------------------------------------------
    if not request.original_code or not request.original_code.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Original source code cannot be empty."
        )

    if len(request.original_code) > MAX_CODE_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Original source code exceeds maximum allowed size ({MAX_CODE_LENGTH} characters)."
        )

    # --------------------------------------------------------
    # 2. Validate Refactored Code Presence & Size
    # --------------------------------------------------------
    if not request.refactored_code or not request.refactored_code.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Refactored source code cannot be empty."
        )

    if len(request.refactored_code) > MAX_CODE_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Refactored source code exceeds maximum allowed size ({MAX_CODE_LENGTH} characters)."
        )

    # --------------------------------------------------------
    # 3. Validate Language
    # --------------------------------------------------------
    raw_lang = (request.language or "").strip().lower()
    if raw_lang not in LANGUAGE_MAP:
        allowed_names = "Python, Java, C, C++"
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported programming language '{request.language}'. Supported languages are: {allowed_names}."
        )
    normalized_lang = LANGUAGE_MAP[raw_lang]

    # --------------------------------------------------------
    # 4. Validate Filename & Extension
    # --------------------------------------------------------
    safe_filename = Path(request.filename or "").name.strip()
    if not safe_filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is required and cannot be empty."
        )

    if len(safe_filename) > MAX_FILENAME_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Filename exceeds maximum allowed length ({MAX_FILENAME_LENGTH} characters)."
        )

    file_ext = Path(safe_filename).suffix.lower()
    allowed_exts: Set[str] = LANGUAGE_EXTENSIONS.get(normalized_lang, set())

    if not file_ext or file_ext not in allowed_exts:
        allowed_list = ", ".join(sorted(allowed_exts))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file extension '{file_ext}' for language '{normalized_lang}'. Allowed extensions: {allowed_list}."
        )

    # --------------------------------------------------------
    # 5. Execute Verification Pipeline
    # --------------------------------------------------------
    try:
        verification_result = verify_refactoring(
            original_code=request.original_code,
            refactored_code=request.refactored_code,
            filename=safe_filename,
            language=normalized_lang,
            original_analysis=request.original_analysis,
            refactoring_accepted=request.refactoring_accepted if request.refactoring_accepted is not None else True
        )

        return VerifyResponse(**verification_result)

    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(ve)
        )
    except Exception as exc:
        raise log_and_mask_exception(exc, "Verification pipeline failed")
