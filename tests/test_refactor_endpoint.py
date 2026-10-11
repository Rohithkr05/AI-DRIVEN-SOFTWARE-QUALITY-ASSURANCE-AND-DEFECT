"""
CodeGuard AI - Test Suite for FastAPI /refactor Endpoint
Validates Phase 2 implementation:
- Router registration and isolation
- Request schema validation (code, language, filename, risks, actions)
- Integration with refactoring service (Groq mock and local fallback)
- Security constraints (no credential exposure, no path traversal)
- Preservation of existing /analyze, /health, and root endpoints
"""

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient
from backend.main import app


class TestRefactorEndpoint(unittest.TestCase):
    """
    Test suite for POST /refactor endpoint.
    All tests mock the refactoring service or rely on local fallback;
    no external network calls or real API keys are required.
    """

    @classmethod
    def setUpClass(cls):
        """Initialize TestClient once for the entire test class."""
        cls.client = TestClient(app)

    def setUp(self):
        """Standard valid payload for refactor endpoint."""
        self.sample_code = (
            "def calculate_discount(price, customer_type, is_holiday, loyalty_years):\n"
            "    discount = 0.0\n"
            "    if customer_type == 'VIP':\n"
            "        if is_holiday:\n"
            "            if loyalty_years > 5:\n"
            "                discount = 0.35\n"
            "            else:\n"
            "                discount = 0.25\n"
            "        else:\n"
            "            discount = 0.20\n"
            "    return price * (1 - discount)\n"
        )
        self.valid_payload = {
            "code": self.sample_code,
            "filename": "discount_calculator.py",
            "language": "Python",
            "detected_risks": [
                {
                    "severity": "HIGH",
                    "risk": "High Cyclomatic Complexity",
                    "value": 11,
                    "unit": "",
                    "why": "Deeply nested conditions increase defect likelihood."
                }
            ],
            "recommended_actions": [
                {
                    "priority": 1,
                    "action": "Use guard clauses and early returns",
                    "description": "Simplify nested conditions to reduce branching."
                }
            ]
        }

    # ---------------------------------------------------------
    # SCENARIO 1: Successful Groq Refactoring Response
    # ---------------------------------------------------------
    @patch("backend.routers.refactor_router.refactor_code")
    def test_01_successful_groq_refactoring_response(self, mock_refactor):
        """Validate successful Groq refactoring response with 200 OK and expected structure."""
        refactored_sample = (
            "def calculate_discount(price, customer_type, is_holiday, loyalty_years):\n"
            "    if customer_type != 'VIP':\n"
            "        return price\n"
            "    if is_holiday and loyalty_years > 5:\n"
            "        return price * 0.65\n"
            "    return price * 0.75 if is_holiday else price * 0.80\n"
        )
        mock_refactor.return_value = {
            "success": True,
            "refactored_code": refactored_sample,
            "summary_of_changes": [
                "Replaced nested conditions with early guard clauses",
                "Reduced cyclomatic complexity"
            ],
            "provider_used": "groq",
            "fallback_used": False,
            "message": "Code successfully refactored using Groq (llama-3.3-70b-versatile)."
        }

        response = self.client.post("/refactor", json=self.valid_payload)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["success"])
        self.assertEqual(data["filename"], "discount_calculator.py")
        self.assertEqual(data["language"], "Python")
        self.assertEqual(data["provider_used"], "groq")
        self.assertFalse(data["fallback_used"])
        self.assertEqual(data["refactored_code"], refactored_sample)
        self.assertEqual(len(data["summary_of_changes"]), 2)
        self.assertIn("Code successfully refactored", data["message"])
        mock_refactor.assert_called_once()

    # ---------------------------------------------------------
    # SCENARIO 2: Successful Local Fallback Response
    # ---------------------------------------------------------
    @patch("backend.routers.refactor_router.refactor_code")
    def test_02_successful_local_fallback_response(self, mock_refactor):
        """Validate honest fallback reporting when Groq is unavailable or unconfigured."""
        mock_refactor.return_value = {
            "success": True,
            "refactored_code": self.sample_code,
            "summary_of_changes": [
                "Local fallback engaged: GROQ_API_KEY environment variable is not configured.",
                "Original source code preserved without automated changes to guarantee zero behavioral regressions."
            ],
            "provider_used": "local_fallback",
            "fallback_used": True,
            "message": "Refactoring fallback engaged: GROQ_API_KEY environment variable is not configured."
        }

        response = self.client.post("/refactor", json=self.valid_payload)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["success"])
        self.assertEqual(data["filename"], "discount_calculator.py")
        self.assertEqual(data["language"], "Python")
        self.assertEqual(data["provider_used"], "local_fallback")
        self.assertTrue(data["fallback_used"])
        self.assertEqual(data["refactored_code"], self.sample_code)
        # Verify honest reporting: does NOT report successful refactoring
        self.assertNotIn("successfully refactored", data["message"].lower())
        self.assertIn("fallback", data["message"].lower())

    # ---------------------------------------------------------
    # SCENARIO 3: Empty Code Rejection
    # ---------------------------------------------------------
    def test_03_empty_code_rejection(self):
        """Empty or whitespace-only code must be rejected with 400 Bad Request."""
        empty_variants = ["", "   ", "   \n\t  \n"]
        for empty_code in empty_variants:
            payload = dict(self.valid_payload)
            payload["code"] = empty_code
            response = self.client.post("/refactor", json=payload)
            self.assertEqual(response.status_code, 400)
            self.assertIn("cannot be empty", response.json().get("detail", "").lower())

    # ---------------------------------------------------------
    # SCENARIO 4: Unsupported Programming Language Rejection
    # ---------------------------------------------------------
    def test_04_unsupported_programming_language_rejection(self):
        """Unsupported languages must be rejected with 400 Bad Request."""
        unsupported = ["Rust", "Ruby", "Go", "TypeScript", "PHP", "Swift", "Kotlin"]
        for lang in unsupported:
            payload = dict(self.valid_payload)
            payload["language"] = lang
            payload["filename"] = f"example.{lang.lower()}"
            response = self.client.post("/refactor", json=payload)
            self.assertEqual(response.status_code, 400)
            self.assertIn("unsupported programming language", response.json().get("detail", "").lower())

    # ---------------------------------------------------------
    # SCENARIO 5: Filename and Language Mismatch Rejection
    # ---------------------------------------------------------
    def test_05_filename_and_language_mismatch_rejection(self):
        """Mismatched extensions must be rejected with 400 Bad Request."""
        mismatches = [
            ("Python", "example.java"),
            ("Java", "example.py"),
            ("C", "example.cpp"),
            ("C++", "example.c"),
            ("Python", "example.txt"),
            ("Python", "no_extension"),
        ]
        for lang, fname in mismatches:
            payload = dict(self.valid_payload)
            payload["language"] = lang
            payload["filename"] = fname
            response = self.client.post("/refactor", json=payload)
            self.assertEqual(response.status_code, 400)
            self.assertIn("does not match", response.json().get("detail", "").lower())

    def test_05b_supported_language_extension_matches(self):
        """Supported languages and extensions must be accepted."""
        valid_cases = [
            ("Python", "module.py"),
            ("Python", "module.PY"),
            ("Java", "Service.java"),
            ("C", "helper.c"),
            ("C++", "algorithm.cpp"),
            ("C++", "algorithm.cc"),
            ("C++", "algorithm.cxx"),
        ]
        with patch("backend.routers.refactor_router.refactor_code") as mock_refactor:
            mock_refactor.return_value = {
                "success": True,
                "refactored_code": "/* code */",
                "summary_of_changes": ["Preserved"],
                "provider_used": "local_fallback",
                "fallback_used": True,
                "message": "Fallback engaged."
            }
            for lang, fname in valid_cases:
                payload = {
                    "code": "/* sample code */",
                    "filename": fname,
                    "language": lang,
                    "detected_risks": [],
                    "recommended_actions": []
                }
                response = self.client.post("/refactor", json=payload)
                self.assertEqual(response.status_code, 200, f"Failed for {lang} with {fname}")

    # ---------------------------------------------------------
    # SCENARIO 6: Missing Required Fields
    # ---------------------------------------------------------
    def test_06_missing_required_fields(self):
        """Requests missing code, filename, or language must be rejected."""
        required_fields = ["code", "filename", "language"]
        for field in required_fields:
            payload = dict(self.valid_payload)
            del payload[field]
            response = self.client.post("/refactor", json=payload)
            self.assertIn(response.status_code, [400, 422])

    # ---------------------------------------------------------
    # SCENARIO 7: Malformed Request
    # ---------------------------------------------------------
    def test_07_malformed_request(self):
        """Malformed JSON or invalid types must be rejected."""
        # Non-JSON content
        response = self.client.post(
            "/refactor",
            content="this is not a json string",
            headers={"Content-Type": "application/json"}
        )
        self.assertIn(response.status_code, [400, 422])

        # detected_risks is not a list
        bad_risks_payload = dict(self.valid_payload)
        bad_risks_payload["detected_risks"] = "not_a_list"
        response = self.client.post("/refactor", json=bad_risks_payload)
        self.assertIn(response.status_code, [400, 422])

        # recommended_actions is not a list
        bad_actions_payload = dict(self.valid_payload)
        bad_actions_payload["recommended_actions"] = 12345
        response = self.client.post("/refactor", json=bad_actions_payload)
        self.assertIn(response.status_code, [400, 422])

    # ---------------------------------------------------------
    # SCENARIO 8: Refactoring Service Exception
    # ---------------------------------------------------------
    @patch("backend.routers.refactor_router.refactor_code")
    def test_08_refactoring_service_exception(self, mock_refactor):
        """Unexpected service exceptions must return 500 without crashing."""
        mock_refactor.side_effect = RuntimeError("Groq LLM cluster unavailable.")

        response = self.client.post("/refactor", json=self.valid_payload)

        self.assertEqual(response.status_code, 500)
        self.assertIn("Refactoring service failed", response.json().get("detail", ""))

    # ---------------------------------------------------------
    # SCENARIO 9: Existing /analyze Endpoint Remains Registered
    # ---------------------------------------------------------
    def test_09_existing_analyze_endpoint_remains_registered(self):
        """Ensure /analyze, /health, and root routes remain functional and unmodified."""
        # 1. Root route
        root_res = self.client.get("/")
        self.assertEqual(root_res.status_code, 200)
        self.assertEqual(root_res.json().get("status"), "success")

        # 2. Health route
        health_res = self.client.get("/health")
        self.assertEqual(health_res.status_code, 200)
        self.assertEqual(health_res.json().get("status"), "healthy")

        # 3. Analyze route is registered and rejects empty call with 400/422
        analyze_res = self.client.post("/analyze")
        self.assertIn(analyze_res.status_code, [400, 422])

    # ---------------------------------------------------------
    # SCENARIO 10: API Response Does Not Expose API Credentials
    # ---------------------------------------------------------
    @patch.dict(os.environ, {"GROQ_API_KEY": "gsk_super_secret_groq_credential_token_99999"})
    def test_10_api_response_does_not_expose_api_credentials(self):
        """Verify API response never leaks API keys in json body or headers."""
        response = self.client.post("/refactor", json=self.valid_payload)

        # Check raw text
        raw_text = response.text
        self.assertNotIn("gsk_super_secret_groq_credential_token_99999", raw_text)
        self.assertNotIn("GROQ_API_KEY", raw_text)

        # Check response dictionary keys
        if response.status_code == 200:
            data = response.json()
            for forbidden_key in ["api_key", "secret", "token", "groq_api_key"]:
                self.assertNotIn(forbidden_key, data)

        # Check headers
        for h_val in response.headers.values():
            self.assertNotIn("gsk_super_secret_groq_credential_token_99999", h_val)

    # ---------------------------------------------------------
    # ADDITIONAL SECURITY TESTS: Path Traversal & Size Limits
    # ---------------------------------------------------------
    def test_filename_path_traversal_rejection(self):
        """Filenames containing path traversal or directory components must be rejected."""
        traversal_attempts = [
            "../../etc/passwd.py",
            "..\\..\\windows\\system32\\calc.py",
            "/usr/local/bin/test.py",
            "C:\\project\\test.py",
            "subdir/test.py",
            "subdir\\test.py",
        ]
        for bad_filename in traversal_attempts:
            payload = dict(self.valid_payload)
            payload["filename"] = bad_filename
            response = self.client.post("/refactor", json=payload)
            self.assertEqual(response.status_code, 400)
            self.assertIn("directory paths", response.json().get("detail", "").lower())

    def test_oversized_code_payload_rejection(self):
        """Code exceeding maximum allowed length must be rejected with 400 Bad Request."""
        payload = dict(self.valid_payload)
        payload["code"] = "x = 1\n" * 150_000  # > 500,000 characters
        response = self.client.post("/refactor", json=payload)
        self.assertEqual(response.status_code, 400)
        self.assertIn("exceeds maximum allowed size", response.json().get("detail", "").lower())


if __name__ == "__main__":
    unittest.main()
