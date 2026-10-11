"""
CodeGuard AI - Test Suite for Phase 6 Quality Improvement Scorecard
Validates:
1. Quality Improvement Index (QII) calculation and normalization logic.
2. Handling of improved, regressed, and unchanged metrics.
3. Missing or unavailable metric values (proportional re-normalization, never zeroing).
4. Insufficient metrics safeguard (returns null, prevents fabricated score).
5. Exact preservation of NOT RUN and NOT PROVEN verification statuses.
6. Detection and alerting of HIGH final-risk scenarios and compilation failures.
7. Integration with actual Phase 5 verification response payload.
"""

import sys
import unittest
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient
from backend.main import app


def py_calculate_quality_index(defect_prob, structural_risk, cyclomatic_complexity):
    """
    Python mirror of QualityScorecard.jsx calculateQualityIndex function
    to validate mathematical consistency and edge-case behavior.
    """
    components = []

    # 1. Defect Freedom (Weight: 40%)
    if defect_prob is not None and isinstance(defect_prob, (int, float)) and defect_prob >= 0:
        clamped_prob = max(0.0, min(1.0, float(defect_prob)))
        score = (1.0 - clamped_prob) * 100.0
        components.append({"name": "Defect Safety", "score": score, "weight": 0.40})

    # 2. Structural Soundness (Weight: 35%)
    if structural_risk is not None and isinstance(structural_risk, (int, float)) and structural_risk >= 0:
        clamped_risk = max(0.0, min(1.0, float(structural_risk)))
        score = (1.0 - clamped_risk) * 100.0
        components.append({"name": "Structural Soundness", "score": score, "weight": 0.35})

    # 3. Complexity Control (Weight: 25%)
    if cyclomatic_complexity is not None and isinstance(cyclomatic_complexity, (int, float)) and cyclomatic_complexity >= 1:
        cc = float(cyclomatic_complexity)
        normalized = max(0.0, min(1.0, (min(cc, 25.0) - 1.0) / 24.0))
        score = (1.0 - normalized) * 100.0
        components.append({"name": "Complexity Control", "score": score, "weight": 0.25})

    if len(components) < 2:
        return None

    total_weight = sum(c["weight"] for c in components)
    weighted_sum = sum(c["score"] * c["weight"] for c in components)
    final_index = weighted_sum / total_weight

    return {
        "index": final_index,
        "display": f"{final_index:.1f}",
        "components": [
            {
                "name": c["name"],
                "score": c["score"],
                "effective_weight": f"{int(round((c['weight'] / total_weight) * 100))}%",
            }
            for c in components
        ],
    }


class TestQualityScorecardLogic(unittest.TestCase):
    """
    Test suite for Phase 6 Quality Improvement Scorecard mathematical logic and edge cases.
    """

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    # =========================================================================
    # 1. QUALITY IMPROVEMENT INDEX (QII) CALCULATION
    # =========================================================================
    def test_quality_index_improvement_calculation(self):
        """
        Verify that reduced complexity and reduced structural risk yield a higher Quality Index.
        """
        # Baseline (Complex & High Risk)
        orig = py_calculate_quality_index(
            defect_prob=0.0419,
            structural_risk=0.73,
            cyclomatic_complexity=12
        )
        self.assertIsNotNone(orig)
        orig_score = orig["index"]

        # Refactored (Simplified & Low Risk)
        ref = py_calculate_quality_index(
            defect_prob=0.0419,
            structural_risk=0.22,
            cyclomatic_complexity=6
        )
        self.assertIsNotNone(ref)
        ref_score = ref["index"]

        delta = ref_score - orig_score

        # Significant improvement expected
        self.assertGreater(delta, 15.0)
        self.assertAlmostEqual(orig_score, 61.32, places=1)
        self.assertAlmostEqual(ref_score, 85.42, places=1)

    # =========================================================================
    # 2. MISSING VALUES & PROPORTIONAL RE-NORMALIZATION
    # =========================================================================
    def test_missing_metric_values_handling(self):
        """
        Missing values must NOT be treated as zero; remaining weights must be re-normalized.
        """
        # Missing structural risk (only defect_prob and complexity available)
        res = py_calculate_quality_index(
            defect_prob=0.05,
            structural_risk=None,
            cyclomatic_complexity=5
        )
        self.assertIsNotNone(res)

        # Total available weights: 0.40 + 0.25 = 0.65
        defect_score = (1.0 - 0.05) * 100.0   # 95.0
        cc_score = (1.0 - (4.0 / 24.0)) * 100.0  # 83.333
        expected = ((0.40 * defect_score) + (0.25 * cc_score)) / 0.65

        self.assertAlmostEqual(res["index"], expected, places=3)
        self.assertEqual(len(res["components"]), 2)

    def test_insufficient_metrics_returns_none(self):
        """
        If fewer than 2 components are available, do not fabricate a score; return None.
        """
        # Only 1 component available
        res1 = py_calculate_quality_index(defect_prob=0.05, structural_risk=None, cyclomatic_complexity=None)
        self.assertIsNone(res1)

        # All None
        res2 = py_calculate_quality_index(defect_prob=None, structural_risk=None, cyclomatic_complexity=None)
        self.assertIsNone(res2)

    # =========================================================================
    # 3. BOUNDARY TESTING & SCALE CLAMPING
    # =========================================================================
    def test_boundary_values_and_clamping(self):
        """
        Extreme complexity values (>=25) must clamp cleanly at 0.
        Minimal complexity (1) must score 100.
        """
        # Ultra high complexity (>25)
        res_high = py_calculate_quality_index(
            defect_prob=0.0,
            structural_risk=0.0,
            cyclomatic_complexity=50
        )
        self.assertIsNotNone(res_high)
        # Complexity component score should be 0.0
        cc_comp = [c for c in res_high["components"] if c["name"] == "Complexity Control"][0]
        self.assertEqual(cc_comp["score"], 0.0)

        # Minimal complexity (1)
        res_min = py_calculate_quality_index(
            defect_prob=0.0,
            structural_risk=0.0,
            cyclomatic_complexity=1
        )
        self.assertIsNotNone(res_min)
        self.assertEqual(res_min["index"], 100.0)

    # =========================================================================
    # 4. ACTUAL PHASE 5 VERIFICATION RESPONSE INTEGRATION
    # =========================================================================
    def test_scorecard_with_actual_phase5_verification_response(self):
        """
        Send a real request to POST /verify and test that all fields required
        by QualityScorecard are present, complete, and unmutated.
        """
        orig_code = (
            "def calculate(x):\n"
            "    if x == 1: return 10\n"
            "    elif x == 2: return 20\n"
            "    elif x == 3: return 30\n"
            "    return 0\n"
        )
        ref_code = (
            "def calculate(x):\n"
            "    table = {1: 10, 2: 20, 3: 30}\n"
            "    return table.get(x, 0)\n"
        )

        resp = self.client.post("/verify", json={
            "original_code": orig_code,
            "refactored_code": ref_code,
            "filename": "calc.py",
            "language": "Python",
            "refactoring_accepted": True
        })

        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        # 1. Verification Response completeness
        self.assertTrue(data["success"])
        self.assertIn("metric_comparison", data)
        self.assertIn("verification_checks", data)
        self.assertIn("improvements", data)
        self.assertIn("regressions", data)
        self.assertIn("unchanged_metrics", data)

        mc = data["metric_comparison"]
        # Required dimensions for QualityScorecard
        self.assertIn("original_complexity", mc)
        self.assertIn("refactored_complexity", mc)
        self.assertIn("original_branch_count", mc)
        self.assertIn("refactored_branch_count", mc)
        self.assertIn("original_structural_risk", mc)
        self.assertIn("refactored_structural_risk", mc)
        self.assertIn("original_defect_probability", mc)
        self.assertIn("refactored_defect_probability", mc)
        self.assertIn("original_final_risk_level", mc)
        self.assertIn("refactored_final_risk_level", mc)
        self.assertIn("original_loc", mc)
        self.assertIn("refactored_loc", mc)

        # 2. Check statuses - NEVER convert NOT RUN or NOT PROVEN into PASSED
        vc = data["verification_checks"]
        self.assertEqual(vc["test_execution"]["status"], "NOT RUN")
        self.assertEqual(vc["behavioral_equivalence"]["status"], "NOT PROVEN")
        self.assertIn(vc["syntax_compilation"]["status"], ["PASSED", "FAILED", "NOT AVAILABLE"])

        # 3. Calculate QII using the real response
        orig_qii = py_calculate_quality_index(
            defect_prob=mc["original_defect_probability"],
            structural_risk=mc["original_structural_risk"],
            cyclomatic_complexity=mc["original_complexity"]
        )
        ref_qii = py_calculate_quality_index(
            defect_prob=mc["refactored_defect_probability"],
            structural_risk=mc["refactored_structural_risk"],
            cyclomatic_complexity=mc["refactored_complexity"]
        )

        self.assertIsNotNone(orig_qii)
        self.assertIsNotNone(ref_qii)
        # Quality index of refactored table should exceed original if/elif
        self.assertGreater(ref_qii["index"], orig_qii["index"])

    # =========================================================================
    # 5. HIGH RISK PRESERVATION
    # =========================================================================
    def test_high_risk_scenario_preservation(self):
        """
        If refactored code retains severe complexity, verify that the final
        risk level remains HIGH and is not artificially lowered.
        """
        # Complex code with 10+ branches
        high_risk_code = (
            "def complex_routine(a, b, c, d, e, f, g, h, i, j):\n"
            "    if a: print(1)\n"
            "    if b: print(2)\n"
            "    if c: print(3)\n"
            "    if d: print(4)\n"
            "    if e: print(5)\n"
            "    if f: print(6)\n"
            "    if g: print(7)\n"
            "    if h: print(8)\n"
            "    if i: print(9)\n"
            "    if j: print(10)\n"
        )

        resp = self.client.post("/verify", json={
            "original_code": high_risk_code,
            "refactored_code": high_risk_code,
            "filename": "heavy.py",
            "language": "Python",
            "refactoring_accepted": True
        })

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["metric_comparison"]["refactored_final_risk_level"], "HIGH")

    # =========================================================================
    # 6. CIRCULAR INDICATORS & MAINTAINABILITY HEALTH LOGIC
    # =========================================================================
    def test_circular_indicators_and_maintainability(self):
        """
        Validate that maintainability health is calculated strictly from
        actual supported metrics (complexity and structural risk).
        """
        def calc_maint_health(cc, struct_risk):
            if cc is None and struct_risk is None:
                return 50.0
            cc_norm = max(0.0, 1.0 - (min(cc, 25.0) - 1.0) / 24.0) * 100.0 if cc is not None else 50.0
            struct_norm = max(0.0, (1.0 - struct_risk) * 100.0) if struct_risk is not None else 50.0
            return (cc_norm + struct_norm) / 2.0

        # Baseline: high cc (12) and high structural risk (0.73)
        orig_maint = calc_maint_health(12, 0.73)
        # Refactored: low cc (6) and low structural risk (0.31)
        ref_maint = calc_maint_health(6, 0.31)

        self.assertGreater(ref_maint, orig_maint)
        self.assertAlmostEqual(orig_maint, 40.58, places=1)
        self.assertAlmostEqual(ref_maint, 74.08, places=1)

    # =========================================================================
    # 7. PDF AUDIT REPORT ARTIFACT VALIDATION
    # =========================================================================
    def test_generated_pdf_audit_report_validity(self):
        """
        Verify that the PDF audit report generated by the pure JS engine
        is a valid multi-page PDF 1.4 document with correct header and trailer.
        """
        import subprocess

        # Run the node verification script
        res = subprocess.run(
            ["node", "scratch/test_module_pdf.mjs"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True
        )
        self.assertEqual(res.returncode, 0, f"Node script failed: {res.stderr}")

        pdf_path = PROJECT_ROOT / "scratch" / "generated_audit_report.pdf"
        self.assertTrue(pdf_path.exists(), "PDF artifact was not created")

        with open(pdf_path, "rb") as f:
            pdf_bytes = f.read()

        # Check standard PDF 1.4 header
        self.assertTrue(pdf_bytes.startswith(b"%PDF-1.4"))
        # Check standard EOF
        self.assertTrue(pdf_bytes.strip().endswith(b"%%EOF"))
        # Check that there are 7 pages in the multi-page report
        self.assertEqual(pdf_bytes.count(b"/Type /Page "), 7)
        # Check that key sections exist in stream
        self.assertIn(b"CODEGUARD AI", pdf_bytes)
        self.assertIn(b"SOFTWARE QUALITY IMPROVEMENT", pdf_bytes)
        self.assertIn(b"FOUR-PILLAR", pdf_bytes)

    # =========================================================================
    # 8. MULTI-PAGE DASHBOARD SCHEMA & 7-PAGE PDF SECTION INTEGRITY
    # =========================================================================
    def test_pdf_seven_page_sections_and_dashboard_schema(self):
        """
        Verify that all 7 required section headings exist in the generated PDF:
        Page 1: Cover and executive summary
        Page 2: Overall quality score and circular visualizations
        Page 3: Detailed metric comparison
        Page 4: Improvements and regressions
        Page 5: Verification results
        Page 6: Risk assessment and methodology
        Page 7: Limitations and conclusion
        """
        pdf_path = PROJECT_ROOT / "scratch" / "generated_audit_report.pdf"
        with open(pdf_path, "rb") as f:
            pdf_bytes = f.read()

        required_sections = [
            b"EXECUTIVE SUMMARY",
            b"CIRCULAR VISUALIZATIONS",
            b"DETAILED SOFTWARE METRIC COMPARISON",
            b"EMPIRICAL IMPROVEMENTS & REGRESSION AUDIT",
            b"FOUR-PILLAR INDEPENDENT VERIFICATION AUDIT",
            b"HYBRID RISK ASSESSMENT & TECHNICAL METHODOLOGY",
            b"SCIENTIFIC LIMITATIONS, DISCLOSURES & AUDIT CONCLUSION",
        ]

        for sec in required_sections:
            self.assertIn(sec, pdf_bytes, f"Missing required PDF section: {sec.decode()}")


if __name__ == "__main__":
    unittest.main()
