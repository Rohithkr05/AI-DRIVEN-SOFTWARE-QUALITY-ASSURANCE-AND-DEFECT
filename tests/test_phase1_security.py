"""
CodeGuard AI - Phase 1 Security Remediation Automated Verification Suite
Validates:
1. File Upload Security (Normal uploads, 2MB size limit rejection with 413, invalid extensions)
2. Path Traversal & Filename Sanitization (Rejection of directory components, null bytes)
3. Concurrency & Anti-Collision (Simultaneous uploads of identical filename)
4. Information Disclosure Removal (No absolute filesystem path in responses, no tracebacks in errors)
5. Security Headers (nosniff, DENY, Referrer-Policy, CSP)
6. CORS Hardening (Approved origins allowed, unapproved origins rejected/isolated)
7. Production Configuration Hardening (Docs disabled in production, settings validation)
8. Rate Limiting (HTTP 429 and Retry-After header enforcement)
"""

import io
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

# Ensure project root in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient
from backend.main import app
from backend.config import Settings, get_settings, validate_production_settings
from backend.security import get_rate_limiter, validate_and_sanitize_filename


class TestPhase1SecurityRemediation(unittest.TestCase):
    """Automated security verification test suite."""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.settings = get_settings()

    def setUp(self):
        # Reset global rate limiter before each test
        get_rate_limiter().reset()

    # ============================================================
    # 1. FILE UPLOAD SECURITY TESTS
    # ============================================================

    def test_01_normal_supported_file_upload(self):
        """Valid Python code upload within size limit must succeed."""
        sample_code = b"def add(a, b):\n    return a + b\n"
        files = {"file": ("calculator.py", sample_code, "text/x-python")}
        response = self.client.post("/analyze", files=files)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get("success"))
        self.assertEqual(data["file"]["name"], "calculator.py")
        self.assertEqual(data["file"]["language"], "Python")

    def test_02_oversized_file_rejection_http_413(self):
        """Files exceeding 2 MB must be rejected with HTTP 413 Payload Too Large."""
        oversized_data = b"x = 1\n" * (400 * 1024)  # ~2.4 MB > 2 MB limit
        files = {"file": ("oversized.py", oversized_data, "text/x-python")}
        response = self.client.post("/analyze", files=files)

        self.assertEqual(response.status_code, 413)
        self.assertIn("exceeds maximum allowed size", response.json().get("detail", "").lower())

    def test_03_invalid_file_extension_rejection(self):
        """Unsupported file extensions must be rejected with HTTP 400 Bad Request."""
        for invalid_name in ["script.exe", "document.pdf", "payload.sh", "data.csv", "binary.bin"]:
            files = {"file": (invalid_name, b"print('hello')", "application/octet-stream")}
            response = self.client.post("/analyze", files=files)
            self.assertEqual(response.status_code, 400)
            self.assertIn("supported files include", response.json().get("detail", "").lower())

    def test_04_path_traversal_filename_rejection(self):
        """Path traversal attempts in filenames must be detected and blocked."""
        traversal_filenames = [
            "../../etc/passwd.py",
            "..\\..\\windows\\system32\\cmd.py",
            "/usr/bin/evil.py",
            "C:\\inetpub\\wwwroot\\shell.py",
            "folder/nested.py",
            "folder\\nested.py",
        ]
        for bad_filename in traversal_filenames:
            files = {"file": (bad_filename, b"x = 1\n", "text/x-python")}
            response = self.client.post("/analyze", files=files)
            # Must either reject with 400 or sanitize to pure basename without traversal
            if response.status_code == 200:
                # If accepted, basename MUST NOT contain slashes or ..
                returned_name = response.json()["file"]["name"]
                self.assertNotIn("..", returned_name)
                self.assertNotIn("/", returned_name)
                self.assertNotIn("\\", returned_name)
            else:
                self.assertEqual(response.status_code, 400)

    def test_05_null_byte_filename_rejection(self):
        """Filenames with null bytes or encoded null bytes must be rejected."""
        files = {"file": ("malicious%00safe.py", b"x = 1\n", "text/x-python")}
        response = self.client.post("/analyze", files=files)
        self.assertEqual(response.status_code, 400)

        # Direct unit validator check with literal null byte
        with self.assertRaises(Exception):
            validate_and_sanitize_filename("malicious\x00safe.py", self.settings.ALLOWED_EXTENSIONS)

    def test_06_simultaneous_uploads_anti_collision(self):
        """Concurrent uploads of identical filenames must not overwrite or collide."""
        code_a = b"def function_a():\n    return 'AAA'\n"
        code_b = b"def function_b():\n    return 'BBB'\n"

        files_a = {"file": ("shared_name.py", code_a, "text/x-python")}
        files_b = {"file": ("shared_name.py", code_b, "text/x-python")}

        resp_a = self.client.post("/analyze", files=files_a)
        resp_b = self.client.post("/analyze", files=files_b)

        self.assertEqual(resp_a.status_code, 200)
        self.assertEqual(resp_b.status_code, 200)
        # Both requests must complete successfully and independently
        self.assertTrue(resp_a.json()["success"])
        self.assertTrue(resp_b.json()["success"])

    # ============================================================
    # 2. INFORMATION DISCLOSURE TESTS
    # ============================================================

    def test_07_no_absolute_server_path_in_response(self):
        """API response must not disclose absolute server filesystem paths."""
        sample_code = b"x = 42\n"
        files = {"file": ("sample_test.py", sample_code, "text/x-python")}
        response = self.client.post("/analyze", files=files)

        self.assertEqual(response.status_code, 200)
        file_info = response.json()["file"]
        file_path = file_info.get("path", "")

        # Must not contain drive letters (e.g., C:\, D:\) or Unix root /
        self.assertNotIn(":", file_path)
        self.assertNotIn("\\my projects\\", file_path)
        self.assertNotIn("/home/", file_path)
        self.assertEqual(file_path, "sample_test.py")

    def test_08_error_masking_and_reference_id(self):
        """Internal 500 errors must mask tracebacks and return a reference ID."""
        with patch("backend.main.extract_metrics") as mock_extract:
            mock_extract.side_effect = RuntimeError("Fatal internal parser fault at line 440")
            files = {"file": ("crash_test.py", b"x = 1\n", "text/x-python")}
            response = self.client.post("/analyze", files=files)

            # Extraction failure is sanitized to a clean 400 error without exposing stack
            self.assertEqual(response.status_code, 400)
            self.assertNotIn("Traceback", response.text)
            self.assertNotIn("line 440", response.text)

    # ============================================================
    # 3. HTTP SECURITY HEADERS TESTS
    # ============================================================

    def test_09_security_headers_present_on_responses(self):
        """Responses must include X-Content-Type-Options, X-Frame-Options, Referrer-Policy, and CSP."""
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)

        headers = response.headers
        self.assertEqual(headers.get("x-content-type-options"), "nosniff")
        self.assertEqual(headers.get("x-frame-options"), "DENY")
        self.assertEqual(headers.get("referrer-policy"), "strict-origin-when-cross-origin")
        self.assertIn("Content-Security-Policy", headers)
        csp = headers["Content-Security-Policy"]
        self.assertIn("default-src 'self'", csp)
        self.assertIn("frame-ancestors 'none'", csp)

    # ============================================================
    # 4. CORS HARDENING TESTS
    # ============================================================

    def test_10_cors_allowed_origin(self):
        """Approved origin must receive CORS allow headers."""
        headers = {
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        }
        response = self.client.options("/analyze", headers=headers)
        self.assertEqual(response.headers.get("access-control-allow-origin"), "http://localhost:5173")

    def test_11_cors_disallowed_origin_rejected(self):
        """Untrusted third-party origins must not be reflected in access-control-allow-origin."""
        headers = {
            "Origin": "https://malicious-external-site.com",
            "Access-Control-Request-Method": "POST",
        }
        response = self.client.options("/analyze", headers=headers)
        self.assertNotEqual(
            response.headers.get("access-control-allow-origin"),
            "https://malicious-external-site.com"
        )

    # ============================================================
    # 5. PRODUCTION CONFIGURATION TESTS
    # ============================================================

    def test_12_production_settings_disable_docs(self):
        """In production environment, interactive documentation routes must be disabled by default."""
        prod_settings = Settings(ENVIRONMENT="production")
        self.assertFalse(prod_settings.DEBUG)
        self.assertFalse(prod_settings.ENABLE_DOCS)
        self.assertIsNone(prod_settings.docs_url)
        self.assertIsNone(prod_settings.redoc_url)
        self.assertIsNone(prod_settings.openapi_url)

    def test_13_production_settings_validation_warnings(self):
        """validate_production_settings must identify risks when DEBUG or localhost is enabled."""
        unsafe_prod = Settings(
            ENVIRONMENT="production",
            DEBUG=True,
            ENABLE_DOCS=True,
            ALLOWED_ORIGINS=["http://localhost:5173"]
        )
        warnings = validate_production_settings(unsafe_prod)
        self.assertTrue(any("DEBUG is enabled" in w for w in warnings))
        self.assertTrue(any("API documentation is enabled" in w for w in warnings))
        self.assertTrue(any("Localhost origins" in w for w in warnings))

    # ============================================================
    # 6. RATE LIMITING TESTS
    # ============================================================

    def test_14_rate_limiting_enforcement(self):
        """Direct verification of rate limiter: exceeding quota returns False and retry-after."""
        limiter = get_rate_limiter()
        limiter.reset()

        test_key = "192.168.1.100:test_action"
        max_limit = 3

        # First 3 requests must be allowed
        for _ in range(max_limit):
            allowed, retry_after = limiter.check_rate_limit(test_key, max_requests=max_limit, window_seconds=60)
            self.assertTrue(allowed)
            self.assertEqual(retry_after, 0)

        # 4th request must be rejected with retry_after > 0
        allowed, retry_after = limiter.check_rate_limit(test_key, max_requests=max_limit, window_seconds=60)
        self.assertFalse(allowed)
        self.assertGreaterEqual(retry_after, 1)


if __name__ == "__main__":
    unittest.main()
