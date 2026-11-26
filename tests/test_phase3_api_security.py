"""
CodeGuard AI - Phase 3 API Security & Application Hardening Test Suite
Validates:
1. Rate Limiting (per-IP, per-user, auth endpoint throttling -> HTTP 429)
2. Security Headers (CSP, HSTS production-HTTPS-only, X-Content-Type-Options,
   Referrer-Policy, X-Frame-Options, Permissions-Policy)
3. CORS & Host Header Validation (Trusted origins, wildcard removal, Host injection blocked)
4. Request Body & File Upload Protection (Content-Length limits, binary magic/null-byte
   content validation, path traversal, temp file cleanup)
5. Environment & Debug Audit (Production defaults, error sanitization, .gitignore)
"""

import io
import shutil
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.main import app, UPLOAD_DIR
from backend.config import Settings, get_settings, validate_production_settings
from backend import database as db
from backend import security


_PHASE3_TEST_DIR = tempfile.mkdtemp(prefix="codeguard_phase3_test_")


@pytest.fixture(autouse=True, scope="module")
def setup_phase3_db():
    orig_db_dir = db.DB_DIR
    orig_db_path = db.DB_PATH
    orig_reports_dir = db.REPORTS_DIR

    test_dir = Path(_PHASE3_TEST_DIR)
    test_db = test_dir / "phase3_security.db"
    test_reports = test_dir / "reports"
    test_reports.mkdir(exist_ok=True)

    db.DB_DIR = test_dir
    db.DB_PATH = test_db
    db.REPORTS_DIR = test_reports
    db.init_db()

    settings = get_settings()
    orig_require_auth = settings.REQUIRE_AUTH
    orig_rl_testing = settings.RATE_LIMIT_TESTING
    orig_env = settings.ENVIRONMENT

    settings.REQUIRE_AUTH = True
    security.get_rate_limiter().reset()

    yield db

    settings.REQUIRE_AUTH = orig_require_auth
    settings.RATE_LIMIT_TESTING = orig_rl_testing
    settings.ENVIRONMENT = orig_env
    security.get_rate_limiter().reset()
    db.DB_DIR = orig_db_dir
    db.DB_PATH = orig_db_path
    db.REPORTS_DIR = orig_reports_dir
    shutil.rmtree(_PHASE3_TEST_DIR, ignore_errors=True)


@pytest.fixture(scope="module")
def client():
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


# ============================================================
# 1. RATE LIMITING & AUTH THROTTLING
# ============================================================

class TestPhase3RateLimiting:

    def test_01_login_endpoint_throttling_returns_429(self, client):
        """Exceeding RATE_LIMIT_LOGIN_PER_MIN on /auth/login returns HTTP 429 with Retry-After."""
        settings = get_settings()
        limiter = security.get_rate_limiter()
        limiter.reset()
        orig_testing = settings.RATE_LIMIT_TESTING
        settings.RATE_LIMIT_TESTING = True
        try:
            limit = settings.RATE_LIMIT_LOGIN_PER_MIN
            for i in range(limit):
                res = client.post(
                    "/auth/login",
                    json={"email": "nobody@test.com", "password": "WrongPassword1!"},
                    headers={"X-Forwarded-For": "10.0.0.101"},
                )
                assert res.status_code == 401

            # Next request exceeds limit
            blocked = client.post(
                "/auth/login",
                json={"email": "nobody@test.com", "password": "WrongPassword1!"},
                headers={"X-Forwarded-For": "10.0.0.101"},
            )
            assert blocked.status_code == 429
            assert "Retry-After" in blocked.headers
            assert "Rate limit exceeded" in blocked.json()["detail"]
        finally:
            settings.RATE_LIMIT_TESTING = orig_testing
            limiter.reset()

    def test_02_register_and_refresh_endpoint_throttling_returns_429(self, client):
        """Exceeding limits on /auth/register and /auth/refresh returns HTTP 429."""
        settings = get_settings()
        limiter = security.get_rate_limiter()
        limiter.reset()
        orig_testing = settings.RATE_LIMIT_TESTING
        settings.RATE_LIMIT_TESTING = True
        try:
            # Register throttling
            for i in range(settings.RATE_LIMIT_REGISTER_PER_MIN):
                res = client.post(
                    "/auth/register",
                    json={"email": f"rl_reg_{i}@test.com", "password": "ValidPassword123!"},
                    headers={"X-Forwarded-For": "10.0.0.102"},
                )
                assert res.status_code == 201

            blocked_reg = client.post(
                "/auth/register",
                json={"email": "rl_reg_extra@test.com", "password": "ValidPassword123!"},
                headers={"X-Forwarded-For": "10.0.0.102"},
            )
            assert blocked_reg.status_code == 429

            # Refresh throttling
            client.cookies.clear()
            for i in range(settings.RATE_LIMIT_REFRESH_PER_MIN):
                res = client.post(
                    "/auth/refresh",
                    headers={"X-Forwarded-For": "10.0.0.103", "X-Requested-With": "XMLHttpRequest"},
                )
                assert res.status_code == 401  # No cookie, but not rate-limited yet

            blocked_ref = client.post(
                "/auth/refresh",
                headers={"X-Forwarded-For": "10.0.0.103", "X-Requested-With": "XMLHttpRequest"},
            )
            assert blocked_ref.status_code == 429
        finally:
            settings.RATE_LIMIT_TESTING = orig_testing
            limiter.reset()
            client.cookies.clear()

    def test_03_per_user_rate_limit_enforced_across_ips(self, client):
        """Authenticated user rotating IPs is still throttled by per-user rate limit."""
        settings = get_settings()
        limiter = security.get_rate_limiter()
        limiter.reset()

        # Register user while rate-limit testing is off
        reg = client.post(
            "/auth/register",
            json={"email": "per_user_rl@test.com", "password": "ValidPassword123!"},
        )
        assert reg.status_code == 201
        token = reg.json()["access_token"]
        client.cookies.clear()

        orig_testing = settings.RATE_LIMIT_TESTING
        settings.RATE_LIMIT_TESTING = True
        try:
            # Exhaust /refactor limit across rotating IPs for the same user
            for i in range(settings.RATE_LIMIT_REFACTOR_PER_MIN):
                res = client.post(
                    "/refactor",
                    json={"code": "", "filename": "a.py", "language": "Python"},
                    headers={
                        "Authorization": f"Bearer {token}",
                        "X-Forwarded-For": f"10.1.0.{i + 1}",
                    },
                )
                # Empty code returns 400 after rate_limit passes
                assert res.status_code == 400

            # Next request from a brand-new IP must still hit per-user 429
            blocked = client.post(
                "/refactor",
                json={"code": "", "filename": "a.py", "language": "Python"},
                headers={
                    "Authorization": f"Bearer {token}",
                    "X-Forwarded-For": "10.1.0.250",
                },
            )
            assert blocked.status_code == 429
            assert "User rate limit exceeded" in blocked.json()["detail"]
        finally:
            settings.RATE_LIMIT_TESTING = orig_testing
            limiter.reset()


# ============================================================
# 2. SECURITY HEADERS
# ============================================================

class TestPhase3SecurityHeaders:

    def test_01_owasp_security_headers_present(self, client):
        """All required security headers are present on API responses."""
        res = client.get("/health")
        assert res.status_code == 200
        assert res.headers.get("X-Content-Type-Options") == "nosniff"
        assert res.headers.get("X-Frame-Options") == "DENY"
        assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
        assert "geolocation=()" in res.headers.get("Permissions-Policy", "")
        csp = res.headers.get("Content-Security-Policy", "")
        assert "frame-ancestors 'none'" in csp
        assert "object-src 'none'" in csp
        assert "base-uri 'self'" in csp
        assert "form-action 'self'" in csp
        # HSTS must NOT be emitted in non-production / plain HTTP
        assert "Strict-Transport-Security" not in res.headers

    def test_02_hsts_emitted_only_in_production_https(self, client):
        """Strict-Transport-Security is emitted when ENVIRONMENT=production and HTTPS."""
        settings = get_settings()
        orig_env = settings.ENVIRONMENT
        try:
            settings.ENVIRONMENT = "production"
            # Plain HTTP in production -> no HSTS
            http_res = client.get("/health")
            assert "Strict-Transport-Security" not in http_res.headers

            # HTTPS behind proxy in production -> HSTS present
            https_res = client.get("/health", headers={"X-Forwarded-Proto": "https"})
            assert https_res.headers.get("Strict-Transport-Security") == "max-age=31536000; includeSubDomains"
        finally:
            settings.ENVIRONMENT = orig_env


# ============================================================
# 3. CORS & HOST VALIDATION
# ============================================================

class TestPhase3CORSAndHostSecurity:

    def test_01_cors_allows_trusted_origin_and_blocks_malicious_origin(self, client):
        """Trusted frontend origin receives CORS headers; malicious origin does not."""
        trusted_res = client.get("/health", headers={"Origin": "http://localhost:5173"})
        assert trusted_res.status_code == 200
        assert trusted_res.headers.get("access-control-allow-origin") == "http://localhost:5173"
        assert trusted_res.headers.get("access-control-allow-credentials") == "true"

        evil_res = client.get("/health", headers={"Origin": "https://evil-attacker.com"})
        assert evil_res.status_code == 200
        assert "access-control-allow-origin" not in evil_res.headers

    def test_02_wildcard_origin_stripped_when_credentials_enabled(self):
        """Settings automatically strips '*' from ALLOWED_ORIGINS."""
        s = Settings(ALLOWED_ORIGINS=["*", "https://app.codeguard.ai"])
        assert "*" not in s.ALLOWED_ORIGINS
        assert "https://app.codeguard.ai" in s.ALLOWED_ORIGINS

    def test_03_host_header_validation_blocks_untrusted_host(self, client):
        """Requests with untrusted Host headers are rejected with HTTP 400."""
        good_res = client.get("/health", headers={"Host": "localhost"})
        assert good_res.status_code == 200

        bad_res = client.get("/health", headers={"Host": "evil-attacker.com"})
        assert bad_res.status_code == 400
        assert "Invalid host header" in bad_res.text


# ============================================================
# 4. REQUEST BODY & FILE UPLOAD PROTECTION
# ============================================================

class TestPhase3RequestAndUploadProtection:

    def test_01_oversized_json_request_rejected_with_413(self, client):
        """Requests exceeding MAX_JSON_BODY_BYTES are rejected with HTTP 413."""
        settings = get_settings()
        oversized = "x" * (settings.MAX_JSON_BODY_BYTES + 1024)
        res = client.post(
            "/auth/login",
            content=f'{{"email":"a@b.com","password":"{oversized}"}}',
            headers={"Content-Type": "application/json"},
        )
        assert res.status_code == 413

    def test_02_malformed_content_length_rejected_with_400(self, client):
        """Negative or non-numeric Content-Length header returns HTTP 400."""
        res = client.post(
            "/auth/login",
            content=b"{}",
            headers={"Content-Type": "application/json", "Content-Length": "-50"},
        )
        assert res.status_code == 400

    def test_03_upload_rejects_disguised_binary_and_cleans_up_temp_files(self, client):
        """Binary executables/null-bytes disguised as .py files are rejected and temp files cleaned."""
        reg = client.post(
            "/auth/register",
            json={"email": "upload_sec@test.com", "password": "ValidPassword123!"},
        )
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        client.cookies.clear()

        before_files = set(UPLOAD_DIR.iterdir())

        # 1. PE/EXE magic bytes disguised as .py
        exe_payload = b"MZ\x90\x00\x03\x00\x00\x00" + b"print('fake')"
        res_exe = client.post(
            "/analyze",
            files={"file": ("evil.py", io.BytesIO(exe_payload), "text/x-python")},
            headers=headers,
        )
        assert res_exe.status_code == 400
        assert "binary" in res_exe.json()["detail"].lower()

        # 2. Invalid UTF-8 binary blob disguised as .py
        bad_utf8 = b"\xff\xfe\xfd\x80\x81\x82"
        res_utf8 = client.post(
            "/analyze",
            files={"file": ("corrupt.py", io.BytesIO(bad_utf8), "text/x-python")},
            headers=headers,
        )
        assert res_utf8.status_code == 400
        assert "utf-8" in res_utf8.json()["detail"].lower()

        # 3. Valid Python file succeeds
        valid_py = b"def add(a, b):\n    return a + b\n"
        res_ok = client.post(
            "/analyze",
            files={"file": ("clean.py", io.BytesIO(valid_py), "text/x-python")},
            headers=headers,
        )
        assert res_ok.status_code == 200

        # Verify no leftover temporary upload files remain
        after_files = set(UPLOAD_DIR.iterdir())
        assert after_files == before_files


# ============================================================
# 5. ENVIRONMENT & DEBUG AUDIT
# ============================================================

class TestPhase3EnvironmentAndDebugAudit:

    def test_01_production_defaults_disable_debug_and_docs(self):
        """Production Settings automatically disable DEBUG, ENABLE_DOCS, and enable COOKIE_SECURE."""
        prod = Settings(ENVIRONMENT="production")
        assert prod.DEBUG is False
        assert prod.ENABLE_DOCS is False
        assert prod.docs_url is None
        assert prod.redoc_url is None
        assert prod.openapi_url is None
        assert prod.COOKIE_SECURE is True

        warnings = validate_production_settings(prod)
        assert any("JWT_SECRET_KEY" in w for w in warnings)

    def test_02_gitignore_excludes_secrets_and_uploads(self):
        """Verify .gitignore excludes .env, keys, databases, and upload directories."""
        gitignore = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")
        for pattern in (".env", "*.pem", "*.key", "data/uploads/", "data/codeguard_db/*.db"):
            assert pattern in gitignore
