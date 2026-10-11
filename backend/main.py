from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from pathlib import Path
import sys
import shutil
import pandas as pd
import joblib
from contextlib import asynccontextmanager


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
# STARTUP: Initialise database
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialise database on startup. Existing data is never deleted."""
    try:
        from backend.database import init_db
        init_db()
    except Exception as e:
        print(f"WARNING: Database initialisation failed: {e}")
    yield


app = FastAPI(
    title="CodeGuard AI API",
    description="AI-Driven Software Quality Assurance and Defect Intelligence Platform API",
    version="1.0.0",
    lifespan=lifespan
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# ROUTERS
# ============================================================

from backend.routers.refactor_router import router as refactor_router
from backend.routers.verify_router import router as verify_router
from backend.routers.history_router import router as history_router
from backend.routers.recommendation_router import router as recommendation_router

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
# SOURCE CODE ANALYSIS
# ============================================================

@app.post("/analyze")
async def analyze_source_code(
    file: UploadFile = File(...)
):

    # --------------------------------------------------------
    # Validate file
    # --------------------------------------------------------

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="No file selected."
        )

    extension = Path(file.filename).suffix.lower()

    allowed_extensions = {
        ".py", ".java", ".c", ".cpp", ".cc", ".cxx",
        ".js", ".jsx", ".mjs", ".cjs",
        ".html", ".htm", ".css"
    }

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Supported files include Python (.py), Java (.java), C (.c), C++ (.cpp, .cc, .cxx), JavaScript (.js, .jsx), HTML (.html, .htm), and CSS (.css)."
        )


    # --------------------------------------------------------
    # Save uploaded file
    # --------------------------------------------------------

    safe_filename = Path(file.filename).name

    file_path = UPLOAD_DIR / safe_filename

    try:

        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Could not save uploaded file: {error}"
        )


    # --------------------------------------------------------
    # Extract software metrics
    # --------------------------------------------------------

    try:
        if extension == ".py":
            metrics = extract_metrics(file_path)
            detected_language = "Python"
        elif extension == ".java":
            metrics = extract_java_metrics(file_path)
            detected_language = "Java"
        elif extension == ".c":
            metrics = extract_c_metrics(file_path)
            detected_language = "C"
        elif extension in [".cpp", ".cc", ".cxx"]:
            metrics = extract_cpp_metrics(file_path)
            detected_language = "C++"
        elif extension in [".js", ".jsx", ".mjs", ".cjs"]:
            metrics = extract_js_metrics(file_path)
            detected_language = "JavaScript"
        elif extension in [".html", ".htm"]:
            metrics = extract_html_metrics(file_path)
            detected_language = "HTML"
        elif extension == ".css":
            metrics = extract_css_metrics(file_path)
            detected_language = "CSS"
        else:
            raise ValueError(f"Unsupported file type: {extension}")
    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"Metric extraction failed: {error}"
        )


    # --------------------------------------------------------
    # AI PREDICTION
    # --------------------------------------------------------

    if model is None:

        raise HTTPException(
            status_code=500,
            detail="XGBoost model could not be loaded."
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

        raise HTTPException(
            status_code=500,
            detail=f"AI prediction failed: {error}"
        )


    # --------------------------------------------------------
    # STRUCTURAL RISK ANALYSIS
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

        raise HTTPException(
            status_code=500,
            detail=f"Risk analysis failed: {error}"
        )


    # --------------------------------------------------------
    # FINAL HYBRID RISK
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

        raise HTTPException(
            status_code=500,
            detail=f"Final risk calculation failed: {error}"
        )


    # ========================================================
    # RETURN COMPLETE ANALYSIS
    # ========================================================

    return {

        "success": True,

        "file": {
            "name": safe_filename,
            "size": file_path.stat().st_size,
            "language": detected_language,
            "path": str(file_path),
        },

        "metrics": {

            "loc": metrics.get("loc", 0),

            "cyclomatic_complexity":
                metrics.get("v(g)", 0),

            "branch_count":
                metrics.get("branchCount", 0),

            "halstead_volume":
                metrics.get("v", 0),

            "total_operators":
                metrics.get("total_Op", 0),

            "total_operands":
                metrics.get("total_Opnd", 0),

            "unique_operators":
                metrics.get("uniq_Op", 0),

            "unique_operands":
                metrics.get("uniq_Opnd", 0),

            "comments":
                metrics.get("lOComment", 0),

            "blank_lines":
                metrics.get("lOBlank", 0)
        },

        "ai_analysis": {

            "defect_probability":
                ai_probability,

            "defect_probability_percent":
                round(ai_probability * 100, 2),

            "prediction":
                ai_prediction,

            "threshold":
                prediction_threshold
        },

        "code_quality": {

            "risk_score":
                code_risk_score,

            "risk_score_percent":
                round(code_risk_score * 100, 2)
        },

        "hybrid_analysis": {

            "hybrid_score":
                hybrid_score,

            "hybrid_score_percent":
                round(hybrid_score * 100, 2),

            "final_risk_level":
                final_risk_level,

            "severe_complexity":
                severe_complexity
        },

        "detected_risks":
            detected_risks,

        "recommended_actions":
            recommended_actions

    }