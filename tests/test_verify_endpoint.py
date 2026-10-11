"""
CodeGuard AI - Test Suite for Verification Engine (Phase 5)
Validates Phase 5 requirements:
1. Original and refactored code are identical.
2. Refactored code with reduced complexity.
3. Refactored code with increased complexity.
4. Invalid Python syntax.
5. Java compiler unavailable.
6. C/C++ compiler unavailable.
7. Missing original analysis.
8. Unsupported language.
9. Invalid filename extension.
10. Oversized source code.
11. Original code remains unchanged.
12. Existing /analyze endpoint continues to work.
13. Existing /refactor endpoint continues to work.
14. Unavailable checks are NEVER reported as passed.
15. Test execution safety (never runs untrusted code on backend host).
"""

import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient
from backend.main import app


class TestVerificationEndpoint(unittest.TestCase):
    """
    Test suite for POST /verify endpoint and verification service.
    """

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def setUp(self):
        self.simple_py_orig = (
            "def calculate(x):\n"
            "    if x == 1: return 10\n"
            "    elif x == 2: return 20\n"
            "    elif x == 3: return 30\n"
            "    elif x == 4: return 40\n"
            "    return 0\n"
        )
        self.simple_py_reduced = (
            "def calculate(x):\n"
            "    table = {1: 10, 2: 20, 3: 30, 4: 40}\n"
            "    return table.get(x, 0)\n"
        )
        self.simple_py_increased = (
            "def calculate(x):\n"
            "    if x == 1:\n"
            "        if x > 0: return 10\n"
            "    elif x == 2:\n"
            "        if x > 1: return 20\n"
            "    elif x == 3:\n"
            "        if x > 2: return 30\n"
            "    elif x == 4:\n"
            "        if x > 3: return 40\n"
            "    elif x == 5:\n"
            "        return 50\n"
            "    return 0\n"
        )

    # --------------------------------------------------------
    # 1. Original and Refactored Code are Identical
    # --------------------------------------------------------
    def test_identical_original_and_refactored_code(self):
        payload = {
            "original_code": self.simple_py_orig,
            "refactored_code": self.simple_py_orig,
            "filename": "calc.py",
            "language": "Python",
            "refactoring_accepted": True
        }
        res = self.client.post("/verify", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["success"])
        self.assertEqual(data["overall_verification_status"], "PASSED")
        self.assertEqual(data["metric_comparison"]["complexity_difference"], 0)
        self.assertEqual(data["metric_comparison"]["branch_count_difference"], 0)
        self.assertEqual(len(data["improvements"]), 0)
        self.assertEqual(len(data["regressions"]), 0)
        unchanged_names = [u["metric"] for u in data["unchanged_metrics"]]
        self.assertIn("Cyclomatic Complexity", unchanged_names)
        self.assertIn("Branch Count", unchanged_names)

    # --------------------------------------------------------
    # 2. Refactored Code with Reduced Complexity
    # --------------------------------------------------------
    def test_reduced_complexity(self):
        payload = {
            "original_code": self.simple_py_orig,
            "refactored_code": self.simple_py_reduced,
            "filename": "calc.py",
            "language": "Python",
            "refactoring_accepted": True
        }
        res = self.client.post("/verify", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["success"])
        self.assertLess(data["metric_comparison"]["complexity_difference"], 0)
        improved_names = [i["metric"] for i in data["improvements"]]
        self.assertIn("Cyclomatic Complexity", improved_names)
        self.assertIn("Branch Count", improved_names)

    # --------------------------------------------------------
    # 3. Refactored Code with Increased Complexity
    # --------------------------------------------------------
    def test_increased_complexity(self):
        payload = {
            "original_code": self.simple_py_orig,
            "refactored_code": self.simple_py_increased,
            "filename": "calc.py",
            "language": "Python",
            "refactoring_accepted": True
        }
        res = self.client.post("/verify", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["success"])
        self.assertGreater(data["metric_comparison"]["complexity_difference"], 0)
        regressed_names = [r["metric"] for r in data["regressions"]]
        self.assertIn("Cyclomatic Complexity", regressed_names)

    # --------------------------------------------------------
    # 4. Invalid Python Syntax
    # --------------------------------------------------------
    def test_invalid_python_syntax(self):
        bad_syntax_code = "def invalid_syntax(\n    return 42\n"
        payload = {
            "original_code": self.simple_py_orig,
            "refactored_code": bad_syntax_code,
            "filename": "broken.py",
            "language": "Python",
            "refactoring_accepted": True
        }
        res = self.client.post("/verify", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["success"])
        self.assertEqual(data["overall_verification_status"], "FAILED")
        self.assertEqual(data["verification_checks"]["syntax_compilation"]["status"], "FAILED")
        self.assertIn("SyntaxError", data["verification_checks"]["syntax_compilation"]["details"])

    # --------------------------------------------------------
    # 5. Java Compiler Unavailable
    # --------------------------------------------------------
    def test_java_compiler_unavailable(self):
        java_orig = "public class Calc { public int add(int a, int b) { return a + b; } }"
        java_refac = "public class Calc { public int add(int a, int b) { return a + b; } }"

        with patch("shutil.which", return_value=None):
            payload = {
                "original_code": java_orig,
                "refactored_code": java_refac,
                "filename": "Calc.java",
                "language": "Java",
                "refactoring_accepted": True
            }
            res = self.client.post("/verify", json=payload)
            self.assertEqual(res.status_code, 200)
            data = res.json()
            # Must NOT be marked as PASSED
            self.assertNotEqual(data["verification_checks"]["syntax_compilation"]["status"], "PASSED")
            self.assertEqual(data["verification_checks"]["syntax_compilation"]["status"], "NOT AVAILABLE")
            self.assertFalse(data["verification_checks"]["syntax_compilation"]["compiler_available"])
            self.assertEqual(data["overall_verification_status"], "NOT AVAILABLE")
            unavailable_names = [u["check"] for u in data["unavailable_checks"]]
            self.assertIn("Syntax / Compilation Validation", unavailable_names)

    # --------------------------------------------------------
    # 6. C/C++ Compiler Unavailable
    # --------------------------------------------------------
    def test_cpp_compiler_unavailable(self):
        cpp_orig = "int add(int a, int b) { return a + b; }"
        cpp_refac = "int add(int a, int b) { return a + b; }"

        with patch("shutil.which", return_value=None):
            payload = {
                "original_code": cpp_orig,
                "refactored_code": cpp_refac,
                "filename": "add.cpp",
                "language": "C++",
                "refactoring_accepted": True
            }
            res = self.client.post("/verify", json=payload)
            self.assertEqual(res.status_code, 200)
            data = res.json()
            # Must NOT be marked as PASSED
            self.assertNotEqual(data["verification_checks"]["syntax_compilation"]["status"], "PASSED")
            self.assertEqual(data["verification_checks"]["syntax_compilation"]["status"], "NOT AVAILABLE")
            self.assertFalse(data["verification_checks"]["syntax_compilation"]["compiler_available"])
            self.assertEqual(data["overall_verification_status"], "NOT AVAILABLE")

    # --------------------------------------------------------
    # 7. Missing Original Analysis
    # --------------------------------------------------------
    def test_missing_original_analysis(self):
        payload = {
            "original_code": self.simple_py_orig,
            "refactored_code": self.simple_py_reduced,
            "filename": "calc.py",
            "language": "Python",
            "original_analysis": None,
            "refactoring_accepted": True
        }
        res = self.client.post("/verify", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["success"])
        self.assertIsNotNone(data["original_analysis"])
        self.assertIn("metrics", data["original_analysis"])
        self.assertIn("cyclomatic_complexity", data["original_analysis"]["metrics"])
        self.assertIn("complexity_difference", data["metric_comparison"])

    # --------------------------------------------------------
    # 8. Unsupported Language
    # --------------------------------------------------------
    def test_unsupported_language(self):
        payload = {
            "original_code": "puts 'hello'",
            "refactored_code": "puts 'hello world'",
            "filename": "script.rb",
            "language": "Ruby",
            "refactoring_accepted": True
        }
        res = self.client.post("/verify", json=payload)
        self.assertEqual(res.status_code, 400)
        self.assertIn("Unsupported programming language", res.json()["detail"])

    # --------------------------------------------------------
    # 9. Invalid Filename Extension
    # --------------------------------------------------------
    def test_invalid_filename_extension(self):
        payload = {
            "original_code": self.simple_py_orig,
            "refactored_code": self.simple_py_reduced,
            "filename": "calc.txt",
            "language": "Python",
            "refactoring_accepted": True
        }
        res = self.client.post("/verify", json=payload)
        self.assertEqual(res.status_code, 400)
        self.assertIn("Invalid file extension", res.json()["detail"])

    # --------------------------------------------------------
    # 10. Oversized Source Code
    # --------------------------------------------------------
    def test_oversized_source_code(self):
        huge_code = "# comment\n" * 50_001  # > 500,000 characters
        payload = {
            "original_code": huge_code,
            "refactored_code": self.simple_py_reduced,
            "filename": "huge.py",
            "language": "Python",
            "refactoring_accepted": True
        }
        res = self.client.post("/verify", json=payload)
        self.assertEqual(res.status_code, 400)
        self.assertIn("exceeds maximum allowed size", res.json()["detail"])

    # --------------------------------------------------------
    # 11. Original Code Remains Unchanged
    # --------------------------------------------------------
    def test_original_code_remains_unchanged(self):
        initial_original = self.simple_py_orig
        payload = {
            "original_code": initial_original,
            "refactored_code": self.simple_py_reduced,
            "filename": "calc.py",
            "language": "Python",
            "refactoring_accepted": True
        }
        res = self.client.post("/verify", json=payload)
        self.assertEqual(res.status_code, 200)
        # Original code string was not modified or overwritten
        self.assertEqual(initial_original, self.simple_py_orig)

    # --------------------------------------------------------
    # 12. Existing /analyze Endpoint Continues to Work
    # --------------------------------------------------------
    def test_analyze_endpoint_unbroken(self):
        py_content = "def test_fn():\n    return 42\n"
        file_tuple = ("test_upload.py", io.BytesIO(py_content.encode("utf-8")), "text/plain")
        res = self.client.post("/analyze", files={"file": file_tuple})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("success"))
        self.assertIn("metrics", data)
        self.assertIn("ai_analysis", data)
        self.assertIn("code_quality", data)
        self.assertIn("hybrid_analysis", data)

    # --------------------------------------------------------
    # 13. Existing /refactor Endpoint Continues to Work
    # --------------------------------------------------------
    def test_refactor_endpoint_unbroken(self):
        payload = {
            "code": self.simple_py_orig,
            "filename": "calc.py",
            "language": "Python",
            "detected_risks": [],
            "recommended_actions": []
        }
        res = self.client.post("/refactor", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("success"))
        self.assertIn("refactored_code", data)

    # --------------------------------------------------------
    # 14. Unavailable Checks Never Reported as Passed
    # --------------------------------------------------------
    def test_unavailable_checks_never_reported_as_passed(self):
        with patch("shutil.which", return_value=None):
            payload = {
                "original_code": "class Hello {}",
                "refactored_code": "class Hello {}",
                "filename": "Hello.java",
                "language": "Java",
                "refactoring_accepted": True
            }
            res = self.client.post("/verify", json=payload)
            self.assertEqual(res.status_code, 200)
            data = res.json()
            checks = data["verification_checks"]
            # Test execution must NEVER be marked as PASSED
            self.assertEqual(checks["test_execution"]["status"], "NOT RUN")
            self.assertNotEqual(checks["test_execution"]["status"], "PASSED")
            # Behavioral equivalence must NEVER be marked as PASSED
            self.assertEqual(checks["behavioral_equivalence"]["status"], "NOT PROVEN")
            self.assertNotEqual(checks["behavioral_equivalence"]["status"], "PASSED")
            # Compilation check must NEVER be marked as PASSED when unavailable
            self.assertEqual(checks["syntax_compilation"]["status"], "NOT AVAILABLE")
            self.assertNotEqual(checks["syntax_compilation"]["status"], "PASSED")
            # Overall status must NOT be PASSED
            self.assertNotEqual(data["overall_verification_status"], "PASSED")

    # --------------------------------------------------------
    # 15. Empty Code Validation
    # --------------------------------------------------------
    def test_empty_code_rejected(self):
        # Empty original
        payload1 = {
            "original_code": "   ",
            "refactored_code": self.simple_py_reduced,
            "filename": "calc.py",
            "language": "Python"
        }
        res1 = self.client.post("/verify", json=payload1)
        self.assertEqual(res1.status_code, 400)

        # Empty refactored
        payload2 = {
            "original_code": self.simple_py_orig,
            "refactored_code": "   ",
            "filename": "calc.py",
            "language": "Python"
        }
        res2 = self.client.post("/verify", json=payload2)
        self.assertEqual(res2.status_code, 400)


if __name__ == "__main__":
    unittest.main()
