"""
CodeGuard AI - Re-analysis and Verification Service (Phase 5)
Provides independent re-analysis of refactored code, multi-language syntax and compilation
checks without executing untrusted code on the host, before-and-after metric comparisons,
and verification result classification.
"""

import ast
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple

import joblib
import pandas as pd

# Project root
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.analysis.metric_extractor import extract_metrics
from src.analysis.java_metric_extractor import extract_java_metrics
from src.analysis.cpp_metric_extractor import extract_c_metrics, extract_cpp_metrics
from src.risk.risk_engine import analyze_risks, calculate_final_risk

# Authoritative feature columns in KC1 order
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
    "branchCount",
]

# Supported language mappings and extension sets
LANGUAGE_MAP: Dict[str, str] = {
    "python": "Python",
    "java": "Java",
    "c": "C",
    "c++": "C++",
    "cpp": "C++",
}

LANGUAGE_EXTENSIONS: Dict[str, set] = {
    "Python": {".py"},
    "Java": {".java"},
    "C": {".c"},
    "C++": {".cpp", ".cc", ".cxx"},
}

# XGBoost model cache
_MODEL_CACHE = None


def get_model():
    """
    Retrieve or lazily load the trained XGBoost model.
    """
    global _MODEL_CACHE
    if _MODEL_CACHE is None:
        model_path = PROJECT_ROOT / "models" / "xgboost_model.pkl"
        if not model_path.exists():
            raise FileNotFoundError(f"XGBoost model file not found at: {model_path}")
        _MODEL_CACHE = joblib.load(model_path)
    return _MODEL_CACHE


def normalize_language(raw_lang: str) -> str:
    """
    Normalize language string to authoritative casing.
    Raises ValueError if unsupported.
    """
    cleaned = (raw_lang or "").strip().lower()
    if cleaned not in LANGUAGE_MAP:
        raise ValueError(
            f"Unsupported language '{raw_lang}'. Supported languages: Python, Java, C, C++."
        )
    return LANGUAGE_MAP[cleaned]


def validate_filename_extension(filename: str, language: str) -> None:
    """
    Ensure filename extension matches the specified language.
    Raises ValueError on mismatch.
    """
    ext = Path(filename).suffix.lower()
    allowed = LANGUAGE_EXTENSIONS.get(language, set())
    if not ext or ext not in allowed:
        allowed_str = ", ".join(sorted(allowed))
        raise ValueError(
            f"Filename '{filename}' has invalid extension '{ext}' for {language}. "
            f"Allowed extensions: {allowed_str}"
        )


def run_syntax_compilation_check(
    code: str,
    language: str,
    filename: str
) -> Dict[str, Any]:
    """
    Perform non-destructive syntax or compilation checks appropriate for each language.
    Does NOT execute untrusted uploaded code on the host.

    Returns a structured dictionary with:
      - status: PASSED | FAILED | NOT AVAILABLE | NOT RUN
      - tool: name of tool or parser
      - compiler_available: bool
      - description: human-readable check purpose
      - details: specific output or error information
    """
    norm_lang = normalize_language(language)

    if norm_lang == "Python":
        # Python: Syntax validation using ast.parse (no execution)
        try:
            ast.parse(code, filename=filename)
            return {
                "status": "PASSED",
                "tool": "Python AST Parser (ast.parse)",
                "compiler_available": True,
                "description": "Non-destructive Abstract Syntax Tree parse validation.",
                "details": "Python syntax is valid. No syntax errors detected."
            }
        except SyntaxError as e:
            return {
                "status": "FAILED",
                "tool": "Python AST Parser (ast.parse)",
                "compiler_available": True,
                "description": "Non-destructive Abstract Syntax Tree parse validation.",
                "details": f"SyntaxError at line {e.lineno}, col {e.offset}: {e.msg}"
            }
        except Exception as e:
            return {
                "status": "FAILED",
                "tool": "Python AST Parser (ast.parse)",
                "compiler_available": True,
                "description": "Non-destructive Abstract Syntax Tree parse validation.",
                "details": f"Syntax parsing failed: {e}"
            }

    elif norm_lang == "Java":
        # Java: Check javac compiler availability and perform compilation check
        javac_path = shutil.which("javac")
        if not javac_path:
            return {
                "status": "NOT AVAILABLE",
                "tool": "Java Compiler (javac)",
                "compiler_available": False,
                "description": "Compilation check using Java Compiler (javac).",
                "details": "Java compiler (javac) is not available in system PATH. Compilation check could not be performed."
            }

        # Java compiler is available; compile to temporary directory (do NOT run bytecode)
        temp_dir = tempfile.mkdtemp(prefix="codeguard_java_")
        try:
            # Create a file matching the target filename or default class
            safe_name = Path(filename).name if filename.endswith(".java") else "Source.java"
            java_file = Path(temp_dir) / safe_name
            java_file.write_text(code, encoding="utf-8")

            # Run javac without executing the class
            result = subprocess.run(
                [javac_path, "-d", temp_dir, str(java_file)],
                capture_output=True,
                text=True,
                timeout=12
            )

            if result.returncode == 0:
                return {
                    "status": "PASSED",
                    "tool": f"Java Compiler ({Path(javac_path).name})",
                    "compiler_available": True,
                    "description": "Compilation check using javac.",
                    "details": "Java compilation succeeded without errors. Bytecode verified."
                }
            else:
                stderr_clean = result.stderr.strip() or result.stdout.strip()
                return {
                    "status": "FAILED",
                    "tool": f"Java Compiler ({Path(javac_path).name})",
                    "compiler_available": True,
                    "description": "Compilation check using javac.",
                    "details": f"Compilation failed: {stderr_clean[:600]}"
                }
        except subprocess.TimeoutExpired:
            return {
                "status": "FAILED",
                "tool": f"Java Compiler ({Path(javac_path).name})",
                "compiler_available": True,
                "description": "Compilation check using javac.",
                "details": "Compilation timed out after 12 seconds."
            }
        except Exception as e:
            return {
                "status": "FAILED",
                "tool": f"Java Compiler ({Path(javac_path).name})",
                "compiler_available": True,
                "description": "Compilation check using javac.",
                "details": f"Compilation execution error: {e}"
            }
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    elif norm_lang in {"C", "C++"}:
        # C/C++: Check for gcc/g++/clang/clang++ and run -fsyntax-only
        compiler_name = None
        compiler_path = None
        if norm_lang == "C":
            for candidate in ["gcc", "clang"]:
                found = shutil.which(candidate)
                if found:
                    compiler_name = candidate
                    compiler_path = found
                    break
        else: # C++
            for candidate in ["g++", "clang++", "gcc"]:
                found = shutil.which(candidate)
                if found:
                    compiler_name = candidate
                    compiler_path = found
                    break

        if not compiler_path:
            return {
                "status": "NOT AVAILABLE",
                "tool": f"{norm_lang} Compiler (gcc/g++/clang)",
                "compiler_available": False,
                "description": f"Syntax-only compilation check using {norm_lang} compiler.",
                "details": f"No compatible {norm_lang} compiler (gcc, g++, clang) was found on system PATH. Syntax-only check could not be performed."
            }

        ext = ".c" if norm_lang == "C" else ".cpp"
        with tempfile.NamedTemporaryFile("w", suffix=ext, delete=False, encoding="utf-8") as tf:
            tf.write(code)
            tmp_source_path = tf.name

        try:
            # -fsyntax-only parses code for syntax errors without generating object files or executing
            result = subprocess.run(
                [compiler_path, "-fsyntax-only", tmp_source_path],
                capture_output=True,
                text=True,
                timeout=12
            )

            if result.returncode == 0:
                return {
                    "status": "PASSED",
                    "tool": f"{norm_lang} Compiler ({Path(compiler_path).name})",
                    "compiler_available": True,
                    "description": f"Syntax check using {Path(compiler_path).name} with -fsyntax-only.",
                    "details": f"{norm_lang} syntax validation passed without compilation errors."
                }
            else:
                stderr_clean = result.stderr.strip() or result.stdout.strip()
                return {
                    "status": "FAILED",
                    "tool": f"{norm_lang} Compiler ({Path(compiler_path).name})",
                    "compiler_available": True,
                    "description": f"Syntax check using {Path(compiler_path).name} with -fsyntax-only.",
                    "details": f"Syntax check failed: {stderr_clean[:600]}"
                }
        except subprocess.TimeoutExpired:
            return {
                "status": "FAILED",
                "tool": f"{norm_lang} Compiler ({Path(compiler_path).name})",
                "compiler_available": True,
                "description": f"Syntax check using {Path(compiler_path).name} with -fsyntax-only.",
                "details": "Syntax check timed out after 12 seconds."
            }
        except Exception as e:
            return {
                "status": "FAILED",
                "tool": f"{norm_lang} Compiler ({Path(compiler_path).name})",
                "compiler_available": True,
                "description": f"Syntax check using {Path(compiler_path).name} with -fsyntax-only.",
                "details": f"Syntax check execution error: {e}"
            }
        finally:
            Path(tmp_source_path).unlink(missing_ok=True)

    else:
        return {
            "status": "NOT AVAILABLE",
            "tool": "Unknown",
            "compiler_available": False,
            "description": "Syntax/compilation check.",
            "details": f"Language '{norm_lang}' is not supported by verification tools."
        }


def reanalyze_code(
    code: str,
    language: str,
    filename: str
) -> Dict[str, Any]:
    """
    Independently extract software metrics, evaluate the XGBoost defect model,
    and compute hybrid risk for a source code string.
    Reuses existing metric extraction, XGBoost prediction, and risk-engine functions.
    """
    norm_lang = normalize_language(language)

    # Determine file extension for metric extraction
    if norm_lang == "Python":
        ext = ".py"
    elif norm_lang == "Java":
        ext = ".java"
    elif norm_lang == "C":
        ext = ".c"
    elif norm_lang == "C++":
        ext = ".cpp"
    else:
        raise ValueError(f"Unsupported language: {norm_lang}")

    # Stage code to temporary file
    with tempfile.NamedTemporaryFile("w", suffix=ext, delete=False, encoding="utf-8") as tf:
        tf.write(code)
        temp_file_path = Path(tf.name)

    try:
        # 1. Metric extraction
        if norm_lang == "Python":
            metrics = extract_metrics(temp_file_path)
        elif norm_lang == "Java":
            metrics = extract_java_metrics(temp_file_path)
        elif norm_lang == "C":
            metrics = extract_c_metrics(temp_file_path)
        elif norm_lang == "C++":
            metrics = extract_cpp_metrics(temp_file_path)
        else:
            raise ValueError(f"Metric extraction pipeline not available for {norm_lang}")

        # 2. XGBoost defect prediction
        model = get_model()
        feature_data = {
            col: metrics.get(col, 0)
            for col in FEATURE_COLUMNS
        }
        X = pd.DataFrame([feature_data], columns=FEATURE_COLUMNS)
        ai_probability = float(model.predict_proba(X)[0][1])

        prediction_threshold = 0.60
        ai_prediction = "DEFECTIVE" if ai_probability >= prediction_threshold else "NON-DEFECTIVE"

        # 3. Structural risk analysis
        risk_analysis = analyze_risks(
            metrics,
            ai_probability=ai_probability,
            ai_prediction=ai_prediction
        )
        code_risk_score = float(risk_analysis.get("code_risk_score", 0.0))
        detected_risks = risk_analysis.get("detected_risks", [])
        recommended_actions = risk_analysis.get("recommended_actions", [])

        # 4. Final hybrid risk
        complexity_val = metrics.get("v(g)", 0)
        branch_count_val = metrics.get("branchCount", 0)

        final_risk = calculate_final_risk(
            ai_probability=ai_probability,
            code_risk_score=code_risk_score,
            complexity=complexity_val,
            branch_count=branch_count_val
        )

        hybrid_score = float(final_risk.get("hybrid_score", 0.0))
        final_risk_level = final_risk.get("final_risk_level", "LOW")
        severe_complexity = final_risk.get("severe_complexity", False)

        # Assemble full structured analysis
        return {
            "file": {
                "name": Path(filename).name,
                "size": len(code.encode("utf-8")),
                "language": norm_lang,
            },
            "metrics": {
                "loc": metrics.get("loc", 0),
                "cyclomatic_complexity": complexity_val,
                "branch_count": branch_count_val,
                "halstead_volume": metrics.get("v", 0),
                "total_operators": metrics.get("total_Op", 0),
                "total_operands": metrics.get("total_Opnd", 0),
                "unique_operators": metrics.get("uniq_Op", 0),
                "unique_operands": metrics.get("uniq_Opnd", 0),
                "comments": metrics.get("lOComment", 0),
                "blank_lines": metrics.get("lOBlank", 0),
            },
            "ai_analysis": {
                "defect_probability": ai_probability,
                "defect_probability_percent": round(ai_probability * 100, 2),
                "prediction": ai_prediction,
                "threshold": prediction_threshold,
            },
            "code_quality": {
                "risk_score": code_risk_score,
                "risk_score_percent": round(code_risk_score * 100, 2),
            },
            "hybrid_analysis": {
                "hybrid_score": hybrid_score,
                "hybrid_score_percent": round(hybrid_score * 100, 2),
                "final_risk_level": final_risk_level,
                "severe_complexity": severe_complexity,
            },
            "detected_risks": detected_risks,
            "recommended_actions": recommended_actions,
        }

    finally:
        temp_file_path.unlink(missing_ok=True)


def compare_analyses(
    original_analysis: Dict[str, Any],
    refactored_analysis: Dict[str, Any]
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Compare original and refactored analysis results.
    Distinguishes improved metrics, worsened metrics (regressions), and unchanged metrics.
    Avoids asserting that probability reduction proves real-world defect absence.
    """
    orig_m = original_analysis.get("metrics", {})
    ref_m = refactored_analysis.get("metrics", {})

    orig_ai = original_analysis.get("ai_analysis", {})
    ref_ai = refactored_analysis.get("ai_analysis", {})

    orig_q = original_analysis.get("code_quality", {})
    ref_q = refactored_analysis.get("code_quality", {})

    orig_h = original_analysis.get("hybrid_analysis", {})
    ref_h = refactored_analysis.get("hybrid_analysis", {})

    orig_cc = orig_m.get("cyclomatic_complexity", 0)
    ref_cc = ref_m.get("cyclomatic_complexity", 0)
    diff_cc = ref_cc - orig_cc

    orig_bc = orig_m.get("branch_count", 0)
    ref_bc = ref_m.get("branch_count", 0)
    diff_bc = ref_bc - orig_bc

    orig_sr = float(orig_q.get("risk_score", 0.0))
    ref_sr = float(ref_q.get("risk_score", 0.0))
    diff_sr = round(ref_sr - orig_sr, 4)

    orig_dp = float(orig_ai.get("defect_probability", 0.0))
    ref_dp = float(ref_ai.get("defect_probability", 0.0))
    diff_dp = round(ref_dp - orig_dp, 4)

    orig_hs = float(orig_h.get("hybrid_score", 0.0))
    ref_hs = float(ref_h.get("hybrid_score", 0.0))
    diff_hs = round(ref_hs - orig_hs, 4)

    orig_rl = orig_h.get("final_risk_level", "LOW")
    ref_rl = ref_h.get("final_risk_level", "LOW")

    orig_loc = orig_m.get("loc", 0)
    ref_loc = ref_m.get("loc", 0)
    diff_loc = ref_loc - orig_loc

    orig_hv = float(orig_m.get("halstead_volume", 0.0))
    ref_hv = float(ref_m.get("halstead_volume", 0.0))
    diff_hv = round(ref_hv - orig_hv, 2)

    metric_comparison = {
        "original_complexity": orig_cc,
        "refactored_complexity": ref_cc,
        "complexity_difference": diff_cc,

        "original_branch_count": orig_bc,
        "refactored_branch_count": ref_bc,
        "branch_count_difference": diff_bc,

        "original_structural_risk": orig_sr,
        "refactored_structural_risk": ref_sr,
        "structural_risk_difference": diff_sr,

        "original_defect_probability": orig_dp,
        "refactored_defect_probability": ref_dp,
        "defect_probability_difference": diff_dp,

        "original_hybrid_score": orig_hs,
        "refactored_hybrid_score": ref_hs,
        "hybrid_score_difference": diff_hs,

        "original_final_risk_level": orig_rl,
        "refactored_final_risk_level": ref_rl,

        "original_loc": orig_loc,
        "refactored_loc": ref_loc,
        "loc_difference": diff_loc,

        "original_halstead_volume": orig_hv,
        "refactored_halstead_volume": ref_hv,
        "halstead_volume_difference": diff_hv,
    }

    improvements = []
    regressions = []
    unchanged_metrics = []

    # 1. Cyclomatic complexity
    if diff_cc < 0:
        improvements.append({
            "metric": "Cyclomatic Complexity",
            "original": orig_cc,
            "refactored": ref_cc,
            "delta": diff_cc,
            "description": f"Cyclomatic complexity reduced by {abs(diff_cc)} (from {orig_cc} to {ref_cc}), simplifying execution pathways."
        })
    elif diff_cc > 0:
        regressions.append({
            "metric": "Cyclomatic Complexity",
            "original": orig_cc,
            "refactored": ref_cc,
            "delta": diff_cc,
            "description": f"Cyclomatic complexity increased by {diff_cc} (from {orig_cc} to {ref_cc}), adding decision branches."
        })
    else:
        unchanged_metrics.append({
            "metric": "Cyclomatic Complexity",
            "value": orig_cc,
            "description": f"Cyclomatic complexity remained unchanged at {orig_cc}."
        })

    # 2. Branch count
    if diff_bc < 0:
        improvements.append({
            "metric": "Branch Count",
            "original": orig_bc,
            "refactored": ref_bc,
            "delta": diff_bc,
            "description": f"Branch count reduced by {abs(diff_bc)} (from {orig_bc} to {ref_bc}), reducing conditional nesting."
        })
    elif diff_bc > 0:
        regressions.append({
            "metric": "Branch Count",
            "original": orig_bc,
            "refactored": ref_bc,
            "delta": diff_bc,
            "description": f"Branch count increased by {diff_bc} (from {orig_bc} to {ref_bc})."
        })
    else:
        unchanged_metrics.append({
            "metric": "Branch Count",
            "value": orig_bc,
            "description": f"Branch count remained unchanged at {orig_bc}."
        })

    # 3. Structural risk score
    if diff_sr < 0:
        improvements.append({
            "metric": "Structural Risk Score",
            "original": orig_sr,
            "refactored": ref_sr,
            "delta": diff_sr,
            "description": f"Structural code risk score decreased by {abs(diff_sr):.4f} (from {orig_sr:.2f} to {ref_sr:.2f})."
        })
    elif diff_sr > 0:
        regressions.append({
            "metric": "Structural Risk Score",
            "original": orig_sr,
            "refactored": ref_sr,
            "delta": diff_sr,
            "description": f"Structural code risk score increased by {diff_sr:.4f} (from {orig_sr:.2f} to {ref_sr:.2f})."
        })
    else:
        unchanged_metrics.append({
            "metric": "Structural Risk Score",
            "value": orig_sr,
            "description": f"Structural code risk score remained at {orig_sr:.2f}."
        })

    # 4. Defect probability (with scientific note)
    if diff_dp < 0:
        improvements.append({
            "metric": "Defect Probability",
            "original": orig_dp,
            "refactored": ref_dp,
            "delta": diff_dp,
            "description": (
                f"Statistical defect probability decreased from {orig_dp:.1%} to {ref_dp:.1%} "
                f"(statistical risk estimate based on structural metrics; does not prove runtime defect absence)."
            )
        })
    elif diff_dp > 0:
        regressions.append({
            "metric": "Defect Probability",
            "original": orig_dp,
            "refactored": ref_dp,
            "delta": diff_dp,
            "description": f"Statistical defect probability increased from {orig_dp:.1%} to {ref_dp:.1%}."
        })
    else:
        unchanged_metrics.append({
            "metric": "Defect Probability",
            "value": orig_dp,
            "description": f"Statistical defect probability remained at {orig_dp:.1%}."
        })

    # 5. Hybrid score
    if diff_hs < 0:
        improvements.append({
            "metric": "Hybrid Risk Score",
            "original": orig_hs,
            "refactored": ref_hs,
            "delta": diff_hs,
            "description": f"Hybrid quality risk score decreased from {orig_hs:.4f} to {ref_hs:.4f}."
        })
    elif diff_hs > 0:
        regressions.append({
            "metric": "Hybrid Risk Score",
            "original": orig_hs,
            "refactored": ref_hs,
            "delta": diff_hs,
            "description": f"Hybrid quality risk score increased from {orig_hs:.4f} to {ref_hs:.4f}."
        })
    else:
        unchanged_metrics.append({
            "metric": "Hybrid Risk Score",
            "value": orig_hs,
            "description": f"Hybrid quality risk score remained at {orig_hs:.4f}."
        })

    # 6. Final risk level
    risk_rank = {"LOW": 1, "MEDIUM": 2, "HIGH": 3}
    orig_rank = risk_rank.get(orig_rl, 2)
    ref_rank = risk_rank.get(ref_rl, 2)

    if ref_rank < orig_rank:
        improvements.append({
            "metric": "Final Risk Level",
            "original": orig_rl,
            "refactored": ref_rl,
            "delta": ref_rank - orig_rank,
            "description": f"Final composite risk level improved from {orig_rl} to {ref_rl}."
        })
    elif ref_rank > orig_rank:
        regressions.append({
            "metric": "Final Risk Level",
            "original": orig_rl,
            "refactored": ref_rl,
            "delta": ref_rank - orig_rank,
            "description": f"Final composite risk level shifted higher from {orig_rl} to {ref_rl}."
        })
    else:
        unchanged_metrics.append({
            "metric": "Final Risk Level",
            "value": orig_rl,
            "description": f"Final composite risk level remained at {orig_rl}."
        })

    # Lines of code (informative)
    if diff_loc == 0:
        unchanged_metrics.append({
            "metric": "Lines of Code (LOC)",
            "value": orig_loc,
            "description": f"Lines of code remained at {orig_loc}."
        })

    return metric_comparison, improvements, regressions, unchanged_metrics


def verify_refactoring(
    original_code: str,
    refactored_code: str,
    filename: str,
    language: str,
    original_analysis: Optional[Dict[str, Any]] = None,
    refactoring_accepted: bool = True
) -> Dict[str, Any]:
    """
    Main verification entrypoint:
    1. Validates source code presence and length.
    2. Runs syntax and compilation checks (safe, non-executing).
    3. Re-analyzes refactored code (and original code if original_analysis is missing).
    4. Computes before-and-after metric comparisons and classifies changes.
    5. Classifies overall verification status and builds research-grade explanation.
    """
    norm_lang = normalize_language(language)
    validate_filename_extension(filename, norm_lang)

    # 1. Independent syntax / compilation verification
    syntax_result = run_syntax_compilation_check(
        code=refactored_code,
        language=norm_lang,
        filename=filename
    )

    # 2. Re-analyze refactored code
    refactored_analysis = None
    static_analysis_status = "PASSED"
    static_analysis_details = "Metric extraction, AI prediction, and hybrid risk assessment completed successfully."

    try:
        refactored_analysis = reanalyze_code(
            code=refactored_code,
            language=norm_lang,
            filename=filename
        )
    except Exception as e:
        static_analysis_status = "FAILED"
        static_analysis_details = f"Static metric re-analysis failed: {e}"

    # 3. Baseline original analysis (reuse provided or re-analyze original on-the-fly)
    active_original_analysis = original_analysis
    if not active_original_analysis or not active_original_analysis.get("metrics"):
        try:
            active_original_analysis = reanalyze_code(
                code=original_code,
                language=norm_lang,
                filename=filename
            )
        except Exception as e:
            active_original_analysis = {
                "file": {"name": filename, "language": norm_lang, "size": len(original_code.encode("utf-8"))},
                "metrics": {"cyclomatic_complexity": 0, "branch_count": 0, "loc": 0, "halstead_volume": 0},
                "ai_analysis": {"defect_probability": 0.0, "prediction": "NON-DEFECTIVE"},
                "code_quality": {"risk_score": 0.0},
                "hybrid_analysis": {"hybrid_score": 0.0, "final_risk_level": "LOW", "severe_complexity": False},
                "detected_risks": [],
                "recommended_actions": [],
                "note": f"Original analysis could not be extracted: {e}"
            }

    # 4. Independent Verification Checks dictionary
    verification_checks = {
        "static_analysis": {
            "status": static_analysis_status,
            "name": "Static Metric Re-analysis & Risk Assessment",
            "description": "Extracts cyclomatic complexity, branch count, Halstead metrics, and computes XGBoost defect probability and hybrid risk.",
            "details": static_analysis_details
        },
        "syntax_compilation": {
            "status": syntax_result["status"],
            "name": "Syntax & Compilation Validation",
            "tool": syntax_result.get("tool", "Unknown"),
            "compiler_available": syntax_result.get("compiler_available", False),
            "description": syntax_result.get("description", "Non-destructive syntax and compilation check."),
            "details": syntax_result.get("details", "")
        },
        "test_execution": {
            "status": "NOT RUN",
            "name": "Automated Isolated Test Execution",
            "description": "Execution of comprehensive test suites within an isolated sandbox environment.",
            "details": "Automated host test execution disabled to prevent untrusted code execution on the server environment. Safe container isolation is not configured."
        },
        "behavioral_equivalence": {
            "status": "NOT PROVEN",
            "name": "Formal Behavioural Equivalence",
            "description": "Mathematical proof or symbolic execution proving identical runtime semantics.",
            "details": "Full behavioral equivalence cannot be formally proven without formal semantic verification theorems or exhaustive symbolic execution. Structural quality improvements and syntax validation provide empirical evidence, not formal mathematical proof."
        }
    }

    # 5. Unavailable checks list
    unavailable_checks = []
    if syntax_result["status"] == "NOT AVAILABLE":
        unavailable_checks.append({
            "check": "Syntax / Compilation Validation",
            "tool": syntax_result.get("tool", "Compiler"),
            "reason": syntax_result.get("details", "Compiler tool is not installed or available on PATH.")
        })

    unavailable_checks.append({
        "check": "Automated Test Suite Execution",
        "reason": "Host test execution is disabled to guarantee backend safety; isolated sandbox container is not configured."
    })

    unavailable_checks.append({
        "check": "Formal Semantic Equivalence Proof",
        "reason": "Mathematical theorem proving and symbolic execution tools are not configured for this pipeline."
    })

    # 6. Comparisons (if refactored analysis succeeded)
    metric_comparison = {}
    improvements = []
    regressions = []
    unchanged_metrics = []

    if static_analysis_status == "PASSED" and refactored_analysis:
        metric_comparison, improvements, regressions, unchanged_metrics = compare_analyses(
            active_original_analysis,
            refactored_analysis
        )

    # 7. Overall verification status classification
    # Authoritative values: PASSED, FAILED, NOT RUN, NOT AVAILABLE, NOT PROVEN
    if static_analysis_status == "FAILED" or syntax_result["status"] == "FAILED":
        overall_status = "FAILED"
    elif syntax_result["status"] == "NOT AVAILABLE":
        # Never mark unavailable checks as PASSED
        overall_status = "NOT AVAILABLE"
    else:
        overall_status = "PASSED"

    # 8. Explanation generation
    explanation_parts = []
    explanation_parts.append(
        f"Verification completed with overall status: {overall_status}."
    )

    if syntax_result["status"] == "PASSED":
        explanation_parts.append(
            f"Syntax and compilation validation passed using {syntax_result.get('tool')}."
        )
    elif syntax_result["status"] == "FAILED":
        explanation_parts.append(
            f"Syntax validation failed: {syntax_result.get('details')}."
        )
    elif syntax_result["status"] == "NOT AVAILABLE":
        explanation_parts.append(
            f"Compiler validation was NOT AVAILABLE because the compiler was not found on PATH."
        )

    if metric_comparison:
        diff_cc = metric_comparison.get("complexity_difference", 0)
        diff_bc = metric_comparison.get("branch_count_difference", 0)
        orig_cc = metric_comparison.get("original_complexity", 0)
        ref_cc = metric_comparison.get("refactored_complexity", 0)
        orig_rl = metric_comparison.get("original_final_risk_level", "LOW")
        ref_rl = metric_comparison.get("refactored_final_risk_level", "LOW")

        if diff_cc < 0:
            explanation_parts.append(
                f"Cyclomatic complexity decreased by {abs(diff_cc)} (from {orig_cc} to {ref_cc}), indicating structural simplification."
            )
        elif diff_cc > 0:
            explanation_parts.append(
                f"Cyclomatic complexity increased by {diff_cc} (from {orig_cc} to {ref_cc})."
            )
        else:
            explanation_parts.append(
                f"Cyclomatic complexity remained unchanged at {orig_cc}."
            )

        if orig_rl != ref_rl:
            explanation_parts.append(
                f"Final composite risk level transitioned from {orig_rl} to {ref_rl}."
            )
        else:
            explanation_parts.append(
                f"Final composite risk level is {ref_rl}."
            )

    explanation_parts.append(
        "Verification note: Defect probabilities represent statistical risk estimates derived from static metrics, "
        "not empirical proof of defect elimination. Full behavioral equivalence remains NOT PROVEN without formal semantic verification."
    )

    explanation = " ".join(explanation_parts)

    return {
        "success": True,
        "refactoring_accepted": refactoring_accepted,
        "filename": filename,
        "language": norm_lang,
        "original_analysis": active_original_analysis,
        "refactored_analysis": refactored_analysis,
        "metric_comparison": metric_comparison,
        "verification_checks": verification_checks,
        "improvements": improvements,
        "regressions": regressions,
        "unchanged_metrics": unchanged_metrics,
        "unavailable_checks": unavailable_checks,
        "overall_verification_status": overall_status,
        "explanation": explanation
    }
