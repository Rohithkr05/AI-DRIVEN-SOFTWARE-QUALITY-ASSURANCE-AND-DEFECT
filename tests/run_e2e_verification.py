import json
import requests
from pathlib import Path

code = Path("tests/refactor_quality_test.py").read_text(encoding="utf-8")

# 1. Analyze
analyze_resp = requests.post(
    "http://127.0.0.1:8000/analyze",
    files={"file": ("refactor_quality_test.py", code, "text/plain")}
)
analyze_data = analyze_resp.json()
print("=== BASELINE ANALYSIS ===")
print("Baseline CC:", analyze_data["metrics"]["cyclomatic_complexity"])
print("Baseline LOC:", analyze_data["metrics"]["loc"])
print("Baseline Branches:", analyze_data["metrics"]["branch_count"])
print("Baseline Risk Level:", analyze_data["hybrid_analysis"]["final_risk_level"])
print("Baseline Risk Score:", str(analyze_data["code_quality"]["risk_score_percent"]) + "%")

# 2. Refactor
refactor_resp = requests.post(
    "http://127.0.0.1:8000/refactor",
    json={
        "code": code,
        "filename": "refactor_quality_test.py",
        "language": "Python",
        "detected_risks": analyze_data.get("detected_risks", []),
        "recommended_actions": analyze_data.get("recommended_actions", []),
    }
)
refactor_data = refactor_resp.json()
refactored_code = refactor_data["refactored_code"]

print("\n=== AI REFACTORING RESULT ===")
print("Provider:", refactor_data["provider_used"])
print("Fallback Used:", refactor_data["fallback_used"])
print("Summary of Changes:", json.dumps(refactor_data["summary_of_changes"], indent=2))
print("Problems Addressed:", json.dumps(refactor_data["problems_addressed"], indent=2))
print("Trade-offs:", json.dumps(refactor_data["trade_offs"], indent=2))
print("Original LOC:", len(code.splitlines()), "-> Refactored LOC:", len(refactored_code.splitlines()))

# 3. Functional Equivalence
env_orig, env_ref = {}, {}
exec(code, env_orig)
exec(refactored_code, env_ref)

test_orders = [
    [
        {"customer_type": "premium", "amount": 1500},
        {"customer_type": "regular", "amount": 1200},
        {"customer_type": "new", "amount": 800}
    ],
    [
        {"customer_type": "premium", "amount": 1000},
        {"customer_type": "regular", "amount": 1000},
        {"customer_type": "new", "amount": 1000}
    ],
    [
        {"customer_type": "premium", "amount": 500},
        {"customer_type": "regular", "amount": 500},
        {"customer_type": "new", "amount": 0}
    ],
    [
        {"customer_type": "unknown", "amount": 2000},
        {"customer_type": "vip", "amount": -100}
    ],
]

all_match = True
for batch_idx, batch in enumerate(test_orders):
    orig_out = env_orig["process_orders"](batch)
    ref_out = env_ref["process_orders"](batch)
    if orig_out != ref_out:
        all_match = False
        print(f"Batch {batch_idx} MISMATCH: {orig_out} vs {ref_out}")
    else:
        print(f"Batch {batch_idx} match: {ref_out}")

print("Functional Equivalence:", "PASSED (100% output match)" if all_match else "FAILED")

# 4. Verification Endpoint
verify_resp = requests.post(
    "http://127.0.0.1:8000/verify",
    json={
        "original_code": code,
        "refactored_code": refactored_code,
        "filename": "refactor_quality_test.py",
        "language": "Python",
        "original_analysis": analyze_data,
        "refactoring_accepted": True
    }
)
verify_data = verify_resp.json()
print("\n=== VERIFICATION PIPELINE RESULT ===")
print("Overall Status:", verify_data["overall_verification_status"])
print("Syntax/Compilation:", verify_data["verification_checks"]["syntax_compilation"]["status"])
print("Static Analysis Check:", verify_data["verification_checks"]["static_analysis"]["status"])
print("Behavioral Equivalence Check:", verify_data["verification_checks"]["behavioral_equivalence"]["status"])
print("Refactored CC:", verify_data["refactored_analysis"]["metrics"]["cyclomatic_complexity"])
print("Refactored LOC:", verify_data["refactored_analysis"]["metrics"]["loc"])
print("Refactored Branches:", verify_data["refactored_analysis"]["metrics"]["branch_count"])
print("Refactored Risk Level:", verify_data["refactored_analysis"]["hybrid_analysis"]["final_risk_level"])
print("Refactored Risk Score:", str(verify_data["refactored_analysis"]["code_quality"]["risk_score_percent"]) + "%")

print("\n=== METRIC IMPROVEMENTS ===")
for imp in verify_data.get("improvements", []):
    print(f"  + {imp['metric']}: {imp['original']} -> {imp['refactored']} (delta: {imp['delta']})")

# 5. Phase 6 Quality Scorecard Calculation
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.test_quality_scorecard import py_calculate_quality_index

mc = verify_data["metric_comparison"]
orig_qii = py_calculate_quality_index(
    defect_prob=mc.get("original_defect_probability"),
    structural_risk=mc.get("original_structural_risk"),
    cyclomatic_complexity=mc.get("original_complexity"),
)
ref_qii = py_calculate_quality_index(
    defect_prob=mc.get("refactored_defect_probability"),
    structural_risk=mc.get("refactored_structural_risk"),
    cyclomatic_complexity=mc.get("refactored_complexity"),
)

print("\n=== PHASE 6 QUALITY SCORECARD (QII) ===")
if orig_qii and ref_qii:
    delta_pts = ref_qii["index"] - orig_qii["index"]
    outcome = "IMPROVED" if delta_pts > 0.5 else ("REGRESSED" if delta_pts < -0.5 else "UNCHANGED")
    print(f"Original Baseline Quality Index:   {orig_qii['display']} / 100")
    print(f"Refactored Candidate Quality Index: {ref_qii['display']} / 100")
    print(f"Net Score Shift (Delta):           {'+' if delta_pts > 0 else ''}{delta_pts:.1f} pts")
    print(f"Overall Quality Outcome:           {outcome}")
    print("Component Breakdown:")
    for c in ref_qii["components"]:
        print(f"  - {c['name']}: {c['score']:.1f}/100 (Effective Weight: {c['effective_weight']})")
else:
    print("Quality Improvement Index could not be computed (Insufficient Data)")

print("\n=== REFACTORING CODE COMPARISON ===")
print("--- ORIGINAL SOURCE CODE ---")
print(code)
print("--- REFACTORED SOURCE CODE ---")
print(refactored_code)
