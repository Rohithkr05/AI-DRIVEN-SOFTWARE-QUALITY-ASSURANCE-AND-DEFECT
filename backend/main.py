from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from typing import Any, Dict, Optional

from pathlib import Path
import sys
import shutil
import re
import uuid
import logging
import pandas as pd
import joblib
from contextlib import asynccontextmanager

from backend.config import get_settings, validate_production_settings
from backend.security import (
    SecurityHeadersMiddleware,
    RequestSizeLimitMiddleware,
    rate_limit,
    log_and_mask_exception,
    get_current_user,
    validate_source_file_content,
    logger as security_logger,
)


# ============================================================
# PROJECT PATH
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ============================================================
# PROJECT MODULES
# ============================================================

from src.analysis.metric_extractor import extract_metrics
from src.analysis.java_metric_extractor import extract_java_metrics
from src.analysis.cpp_metric_extractor import extract_cpp_metrics, extract_c_metrics
from src.analysis.js_metric_extractor import extract_js_metrics
from src.analysis.web_metric_extractor import extract_html_metrics, extract_css_metrics
from src.risk.risk_engine import analyze_risks, calculate_final_risk


# ============================================================
# FASTAPI APPLICATION
# ============================================================

# ============================================================
# SETTINGS & LIFESPAN
# ============================================================

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialise database and validate configuration on startup."""
    try:
        from backend.database import init_db
        init_db()
    except Exception as e:
        security_logger.error(f"Database initialisation failed: {e}")

    # Validate production settings and log security warnings
    warnings = validate_production_settings(settings)
    for warning in warnings:
        security_logger.warning(warning)
    yield


app = FastAPI(
    title="CodeGuard AI API",
    description="AI-Driven Software Quality Assurance and Defect Intelligence Platform API",
    version="1.0.0",
    docs_url=settings.docs_url,
    redoc_url=settings.redoc_url,
    openapi_url=settings.openapi_url,
    debug=settings.DEBUG,
    lifespan=lifespan
)


# ============================================================
# SECURITY MIDDLEWARE (OWASP HEADERS, HOST, SIZE LIMIT, CORS)
# ============================================================

# 1. Security Headers (nosniff, DENY, CSP, Referrer-Policy, Permissions-Policy, HSTS)
app.add_middleware(SecurityHeadersMiddleware)

# 2. Request Body Size Limits (protects against oversized payloads)
app.add_middleware(RequestSizeLimitMiddleware)

# 3. Trusted Host Header Validation (prevents Host header injection)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.ALLOWED_HOSTS,
)

# 4. CORS Hardening (Explicit origins, no wildcard with credentials, environment-isolated regex)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$" if settings.ENVIRONMENT != "production" else None,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With", "X-CSRF-Token", "Accept", "Origin"],
)


# ============================================================
# GLOBAL EXCEPTION HANDLER (SANITIZED ERROR RESPONSES)
# ============================================================

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Ensure unhandled exceptions never leak stack traces or internal filesystem paths."""
    masked = log_and_mask_exception(exc, "An unexpected server error occurred")
    return JSONResponse(
        status_code=masked.status_code,
        content={"detail": masked.detail},
    )


# ============================================================
# ROUTERS
# ============================================================

from backend.routers.auth_router import router as auth_router
from backend.routers.refactor_router import router as refactor_router
from backend.routers.verify_router import router as verify_router
from backend.routers.history_router import router as history_router
from backend.routers.recommendation_router import router as recommendation_router

app.include_router(auth_router)
app.include_router(refactor_router)
app.include_router(verify_router)
app.include_router(history_router)
app.include_router(recommendation_router)


# ============================================================
# MODEL
# ============================================================

MODEL_PATH = PROJECT_ROOT / "models" / "xgboost_model.pkl"

try:
    model = joblib.load(MODEL_PATH)
    print(f"XGBoost model loaded successfully: {MODEL_PATH}")
except Exception as error:
    model = None
    print(f"WARNING: Could not load XGBoost model: {error}")


# ============================================================
# UPLOAD DIRECTORY
# ============================================================

UPLOAD_DIR = PROJECT_ROOT / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# KC1 FEATURE ORDER
# ============================================================

FEATURE_COLUMNS = [
    "loc",
    "v(g)",
    "ev(g)",
    "iv(g)",
    "n",
    "v",
    "l",
    "d",
    "i",
    "e",
    "b",
    "t",
    "lOCode",
    "lOComment",
    "lOBlank",
    "locCodeAndComment",
    "uniq_Op",
    "uniq_Opnd",
    "total_Op",
    "total_Opnd",
    "branchCount"
]


# ============================================================
# ROOT
# ============================================================

@app.get("/")
def root():
    return {
        "message": "CodeGuard AI API is running",
        "status": "success"
    }


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "model_loaded": model is not None
    }


# ============================================================
# SOURCE CODE ANALYSIS (HARDENED UPLOAD, STREAMING & RATE LIMITED)
# ============================================================

@app.post(
    "/analyze",
    dependencies=[Depends(rate_limit("analyze", max_requests=settings.RATE_LIMIT_ANALYZE_PER_MIN, window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS))]
)
async def analyze_source_code(
    file: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    # --------------------------------------------------------
    # 1. Validate file presence & filename security
    # --------------------------------------------------------
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file selected."
        )

    raw_filename = file.filename.strip()

    # Reject null bytes, encoded null bytes, and malicious control characters
    if "\x00" in raw_filename or "%00" in raw_filename or "\\0" in raw_filename or any(ord(c) < 32 for c in raw_filename):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename contains invalid characters."
        )

    if len(raw_filename) > 255:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename exceeds maximum allowed length (255 characters)."
        )

    # Path traversal detection
    if ".." in raw_filename or "/" in raw_filename or "\\" in raw_filename:
        base = Path(raw_filename).name
        if ".." in base or not base:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid filename: path traversal sequences are not permitted."
            )
        safe_filename = base
    else:
        safe_filename = Path(raw_filename).name

    extension = Path(safe_filename).suffix.lower()

    if not extension or extension not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Supported files include Python (.py), Java (.java), C (.c), C++ (.cpp, .cc, .cxx), JavaScript (.js, .jsx), HTML (.html, .htm), and CSS (.css)."
        )

    # Sanitize characters in safe_filename
    safe_filename = re.sub(r'[^a-zA-Z0-9_.-]', '_', safe_filename)
    if not safe_filename or safe_filename.startswith('.'):
        safe_filename = f"upload_{uuid.uuid4().hex[:6]}{extension}"

    # --------------------------------------------------------
    # 2. Collision-free temporary file storage
    # --------------------------------------------------------
    unique_prefix = uuid.uuid4().hex
    temp_file_path = UPLOAD_DIR / f"{unique_prefix}_{safe_filename}"

    total_bytes = 0
    try:
        # --------------------------------------------------------
        # 3. Stream upload in chunks with size limit enforcement
        # --------------------------------------------------------
        content_bytes = bytearray()
        with temp_file_path.open("wb") as buffer:
            while True:
                chunk = await file.read(settings.UPLOAD_CHUNK_SIZE_BYTES)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > settings.MAX_UPLOAD_SIZE_BYTES:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail="Uploaded file exceeds maximum allowed size of 2 MB."
                    )
                buffer.write(chunk)
                content_bytes.extend(chunk)

        if total_bytes == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file cannot be empty."
            )

        source_code_text = validate_source_file_content(bytes(content_bytes))

        # --------------------------------------------------------
        # 4. Extract software metrics
        # --------------------------------------------------------
        try:
            if extension == ".py":
                metrics = extract_metrics(temp_file_path)
                detected_language = "Python"
            elif extension == ".java":
                metrics = extract_java_metrics(temp_file_path)
                detected_language = "Java"
            elif extension == ".c":
                metrics = extract_c_metrics(temp_file_path)
                detected_language = "C"
            elif extension in [".cpp", ".cc", ".cxx"]:
                metrics = extract_cpp_metrics(temp_file_path)
                detected_language = "C++"
            elif extension in [".js", ".jsx", ".mjs", ".cjs"]:
                metrics = extract_js_metrics(temp_file_path)
                detected_language = "JavaScript"
            elif extension in [".html", ".htm"]:
                metrics = extract_html_metrics(temp_file_path)
                detected_language = "HTML"
            elif extension == ".css":
                metrics = extract_css_metrics(temp_file_path)
                detected_language = "CSS"
            else:
                raise ValueError(f"Unsupported file type: {extension}")
        except HTTPException:
            raise
        except Exception as error:
            security_logger.warning(f"Metric extraction failed for {safe_filename}: {error}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Metric extraction failed: unable to parse source code."
            )

        # --------------------------------------------------------
        # 5. AI Prediction (XGBoost)
        # --------------------------------------------------------
        if model is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="XGBoost defect prediction model is unavailable."
            )

        try:
            feature_data = {
                column: metrics.get(column, 0)
                for column in FEATURE_COLUMNS
            }

            X = pd.DataFrame(
                [feature_data],
                columns=FEATURE_COLUMNS
            )

            ai_probability = float(
                model.predict_proba(X)[0][1]
            )

            # Project threshold
            prediction_threshold = 0.60

            if ai_probability >= prediction_threshold:
                ai_prediction = "DEFECTIVE"
            else:
                ai_prediction = "NON-DEFECTIVE"

        except Exception as error:
            raise log_and_mask_exception(error, "AI defect prediction failed")

        # --------------------------------------------------------
        # 6. Structural Risk Analysis
        # --------------------------------------------------------
        try:
            risk_analysis = analyze_risks(
                metrics,
                ai_probability=ai_probability,
                ai_prediction=ai_prediction
            )

            code_risk_score = float(
                risk_analysis["code_risk_score"]
            )

            detected_risks = risk_analysis[
                "detected_risks"
            ]

            recommended_actions = risk_analysis[
                "recommended_actions"
            ]

        except Exception as error:
            raise log_and_mask_exception(error, "Structural risk analysis failed")

        # --------------------------------------------------------
        # 7. Final Hybrid Risk Calculation
        # --------------------------------------------------------
        try:
            final_risk = calculate_final_risk(
                ai_probability=ai_probability,
                code_risk_score=code_risk_score,
                complexity=metrics.get("v(g)", 0),
                branch_count=metrics.get("branchCount", 0)
            )

            hybrid_score = float(
                final_risk["hybrid_score"]
            )

            final_risk_level = final_risk[
                "final_risk_level"
            ]

            severe_complexity = final_risk[
                "severe_complexity"
            ]

        except Exception as error:
            raise log_and_mask_exception(error, "Hybrid risk calculation failed")

        # ========================================================
        # 8. RETURN COMPLETE ANALYSIS (Sanitized: NO internal path disclosure)
        # ========================================================
        return {
            "success": True,
            "source_code": source_code_text,
            "file": {
                "name": safe_filename,
                "size": total_bytes,
                "language": detected_language,
                "path": safe_filename,
            },
            "metrics": {
                "loc": metrics.get("loc", 0),
                "cyclomatic_complexity": metrics.get("v(g)", 0),
                "branch_count": metrics.get("branchCount", 0),
                "halstead_volume": metrics.get("v", 0),
                "total_operators": metrics.get("total_Op", 0),
                "total_operands": metrics.get("total_Opnd", 0),
                "unique_operators": metrics.get("uniq_Op", 0),
                "unique_operands": metrics.get("uniq_Opnd", 0),
                "comments": metrics.get("lOComment", 0),
                "blank_lines": metrics.get("lOBlank", 0)
            },
            "ai_analysis": {
                "defect_probability": ai_probability,
                "defect_probability_percent": round(ai_probability * 100, 2),
                "prediction": ai_prediction,
                "threshold": prediction_threshold
            },
            "code_quality": {
                "risk_score": code_risk_score,
                "risk_score_percent": round(code_risk_score * 100, 2)
            },
            "hybrid_analysis": {
                "hybrid_score": hybrid_score,
                "hybrid_score_percent": round(hybrid_score * 100, 2),
                "final_risk_level": final_risk_level,
                "severe_complexity": severe_complexity
            },
            "detected_risks": detected_risks,
            "recommended_actions": recommended_actions
        }

    finally:
        # Safe cleanup: temporary upload file is deleted immediately after processing
        try:
            if temp_file_path.exists():
                temp_file_path.unlink()
        except Exception as cleanup_error:
            security_logger.warning(f"Could not remove temporary upload file {temp_file_path}: {cleanup_error}")