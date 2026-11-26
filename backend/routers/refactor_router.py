"""
CodeGuard AI - Refactoring API Router
Implements the POST /refactor endpoint connecting to the Groq AI refactoring service.
"""

from pathlib import Path
from typing import Any, Dict, List, Set

from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, Field

from src.refactoring.llm_service import refactor_code
from backend.config import get_settings
from backend.security import rate_limit, log_and_mask_exception, get_current_user

settings = get_settings()

# ============================================================
# CONSTANTS & CONFIGURATION
# ============================================================

MAX_CODE_LENGTH = 500_000      # 500 KB limit for source code payload
MAX_FILENAME_LENGTH = 255      # Standard filesystem max filename length

# Authoritative supported languages and normalized forms
LANGUAGE_MAP: Dict[str, str] = {
    "python": "Python",
    "java": "Java",
    "c": "C",
    "c++": "C++",
    "cpp": "C++",
}

# Authoritative language to allowed file extensions mapping
LANGUAGE_EXTENSIONS: Dict[str, Set[str]] = {
    "Python": {".py"},
    "Java": {".java"},
    "C": {".c"},
    "C++": {".cpp", ".cc", ".cxx"},
}

router = APIRouter(tags=["Refactoring"])


# ============================================================
# SCHEMAS
# ============================================================

class RefactorRequest(BaseModel):
    code: str = Field(..., description="Complete original source code to refactor")
    filename: str = Field(..., description="Filename including extension matching language")
    language: str = Field(..., description="Programming language: Python, Java, C, or C++")
    detected_risks: List[Any] = Field(default_factory=list, description="List of detected risks from risk engine")
    recommended_actions: List[Any] = Field(default_factory=list, description="List of recommended actions from risk engine")


class RefactorResponse(BaseModel):
    success: bool = Field(..., description="Indicates if refactoring succeeded")
    filename: str = Field(..., description="Validated filename")
    language: str = Field(..., description="Authoritative programming language")
    refactored_code: str = Field(..., description="Complete refactored source code")
    summary_of_changes: List[str] = Field(default_factory=list, description="List of improvements made or fallback notes")
    problems_addressed: List[str] = Field(default_factory=list, description="Specific code quality problems addressed")
    trade_offs: List[str] = Field(default_factory=list, description="Any trade-offs incurred during refactoring")
    provider_used: str = Field(..., description="LLM provider or local_fallback")
    fallback_used: bool = Field(..., description="Whether fallback mechanism was engaged")
    message: str = Field(..., description="Human-readable status message")


# ============================================================
# ENDPOINT: POST /refactor
# ============================================================

@router.post(
    "/refactor",
    response_model=RefactorResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(rate_limit("refactor", max_requests=settings.RATE_LIMIT_REFACTOR_PER_MIN, window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS))],
    summary="Refactor source code using Groq AI or rule-based fallback",
    description="Refactors source code for Python, Java, C, or C++ to reduce cyclomatic complexity and improve quality."
)
async def refactor_source_code(
    request: RefactorRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
) -> RefactorResponse:
    # --------------------------------------------------------
    # 1. Validate Code
    # --------------------------------------------------------
    if not request.code or not request.code.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Source code cannot be empty."
        )

    if len(request.code) > MAX_CODE_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Source code exceeds maximum allowed size ({MAX_CODE_LENGTH} characters)."
        )

    # --------------------------------------------------------
    # 2. Validate Language
    # --------------------------------------------------------
    raw_lang = (request.language or "").strip().lower()
    if raw_lang not in LANGUAGE_MAP:
        allowed_names = "Python, Java, C, C++"
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported programming language '{request.language}'. Supported languages are: {allowed_names}."
        )

    canonical_language = LANGUAGE_MAP[raw_lang]

    # --------------------------------------------------------
    # 3. Validate Filename & Path Traversal
    # --------------------------------------------------------
    raw_filename = (request.filename or "").strip()
    if not raw_filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename cannot be empty."
        )

    if len(raw_filename) > MAX_FILENAME_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Filename exceeds maximum length ({MAX_FILENAME_LENGTH} characters)."
        )

    # Reject directory separators, path traversal, or absolute drive paths
    if "/" in raw_filename or "\\" in raw_filename or ".." in raw_filename or ":" in raw_filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename must not contain directory paths or path traversal sequences."
        )

    file_path = Path(raw_filename)
    if file_path.name != raw_filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename must be a simple file name without path components."
        )

    # --------------------------------------------------------
    # 4. Validate Filename Extension Matches Language
    # --------------------------------------------------------
    extension = file_path.suffix.lower()
    allowed_extensions = LANGUAGE_EXTENSIONS[canonical_language]

    if not extension or extension not in allowed_extensions:
        allowed_str = ", ".join(sorted(allowed_extensions))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Filename extension '{extension}' does not match the selected language '{canonical_language}'. "
                f"Expected extension(s): {allowed_str}."
            )
        )

    # --------------------------------------------------------
    # 5. Validate Lists
    # --------------------------------------------------------
    if not isinstance(request.detected_risks, list):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="detected_risks must be a valid list."
        )

    if not isinstance(request.recommended_actions, list):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="recommended_actions must be a valid list."
        )

    sanitized_risks = [
        r if isinstance(r, dict) else {"risk": str(r)}
        for r in request.detected_risks
    ]
    sanitized_actions = [
        a if isinstance(a, dict) else {"action": str(a)}
        for a in request.recommended_actions
    ]

    # --------------------------------------------------------
    # 6. Call Groq AI Refactoring Service
    # --------------------------------------------------------
    try:
        service_result = refactor_code(
            code=request.code,
            language=canonical_language,
            detected_risks=sanitized_risks,
            recommended_actions=sanitized_actions
        )
    except Exception as exc:
        raise log_and_mask_exception(exc, "Refactoring service failed")

    # --------------------------------------------------------
    # 7. Format Response
    # --------------------------------------------------------
    refactored_code = service_result.get("refactored_code", request.code)
    fallback_used = bool(service_result.get("fallback_used", False))
    provider_used = service_result.get("provider_used", "local_fallback" if fallback_used else "groq")
    summary_of_changes = service_result.get("summary_of_changes", [])
    raw_message = service_result.get("message", "")

    # Honest reporting: if fallback returned unchanged code, never report code was refactored
    if fallback_used:
        if refactored_code == request.code:
            message = raw_message or "Fallback engaged: original source code preserved without automated changes."
        else:
            message = raw_message or "Refactoring fallback applied."
    else:
        message = raw_message or "Code refactoring completed successfully."

    return RefactorResponse(
        success=bool(service_result.get("success", True)),
        filename=raw_filename,
        language=canonical_language,
        refactored_code=refactored_code,
        summary_of_changes=summary_of_changes,
        problems_addressed=service_result.get("problems_addressed", []),
        trade_offs=service_result.get("trade_offs", []),
        provider_used=provider_used,
        fallback_used=fallback_used,
        message=message
    )
