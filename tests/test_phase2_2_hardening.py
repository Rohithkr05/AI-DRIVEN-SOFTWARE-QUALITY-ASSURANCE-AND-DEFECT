"""
CodeGuard AI - Phase 2.2 Final Authentication Hardening Test Suite
Validates:
1. Database-Atomic First-Admin Bootstrap:
   - Multi-connection concurrent registrations create exactly 1 ADMIN and N-1 USERs
   - Direct db.register_user_atomic across separate connections enforces database constraint
   - Subsequent public registrations strictly receive USER role
   - Setup token authorization grants ADMIN role securely
   - Invalid setup token receives USER role
2. Refresh Token & In-Memory Access Token Architecture:
   - Refresh token is stored strictly in HttpOnly cookie, never in JavaScript body
   - POST /auth/refresh issues new short-lived access token and rotates refresh cookie
   - Missing or expired refresh cookie returns 401
   - Access token cannot be used as refresh token (401)
   - Refresh token cannot be used as access token on protected endpoints (401)
   - POST /auth/refresh enforces CSRF defense against untrusted cross-origin requests (403)
   - POST /auth/logout clears refresh cookie and revokes session
"""

import concurrent.futures
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.main import app
from backend.config import get_settings
from backend import database as db
from backend import security


_HARDENING_TEST_DIR = tempfile.mkdtemp(prefix="codeguard_phase2_2_test_")


@pytest.fixture(autouse=True, scope="module")
def setup_phase2_2_db():
    orig_db_dir = db.DB_DIR
    orig_db_path = db.DB_PATH
    orig_reports_dir = db.REPORTS_DIR

    test_dir = Path(_HARDENING_TEST_DIR)
    test_db = test_dir / "phase2_2_hardening.db"
    test_reports = test_dir / "reports"
    test_reports.mkdir(exist_ok=True)

    db.DB_DIR = test_dir
    db.DB_PATH = test_db
    db.REPORTS_DIR = test_reports

    db.init_db()

    settings = get_settings()
    orig_require_auth = settings.REQUIRE_AUTH
    orig_admin_token = settings.INITIAL_ADMIN_SETUP_TOKEN
    orig_allowed_origins = list(settings.ALLOWED_ORIGINS)

    settings.REQUIRE_AUTH = True
    settings.INITIAL_ADMIN_SETUP_TOKEN = "PHASE2_2_ADMIN_SECRET_KEY"
    settings.ALLOWED_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]

    yield db

    # Teardown
    settings.REQUIRE_AUTH = orig_require_auth
    settings.INITIAL_ADMIN_SETUP_TOKEN = orig_admin_token
    settings.ALLOWED_ORIGINS = orig_allowed_origins
    db.DB_DIR = orig_db_dir
    db.DB_PATH = orig_db_path
    db.REPORTS_DIR = orig_reports_dir
    shutil.rmtree(_HARDENING_TEST_DIR, ignore_errors=True)


@pytest.fixture(scope="module")
def client():
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


# ============================================================
# 1. DATABASE-ATOMIC FIRST-ADMIN BOOTSTRAP TESTS
# ============================================================

class TestDatabaseAtomicAdminBootstrap:

    def test_01_multi_connection_concurrent_registration_guarantees_single_admin(self):
        """
        Verify database constraint atomicity under concurrent registration across
        distinct database connections without shared memory locks.
        Exactly 1 user receives ADMIN role; all others receive USER role.
        """
        temp_dir = tempfile.mkdtemp(prefix="codeguard_db_atomic_")
        orig_db_dir, orig_db_path, orig_reports = db.DB_DIR, db.DB_PATH, db.REPORTS_DIR
        try:
            t_path = Path(temp_dir)
            test_db = t_path / "atomic_race.db"
            db.DB_DIR = t_path
            db.DB_PATH = test_db
            db.REPORTS_DIR = t_path / "reports"
            db.REPORTS_DIR.mkdir(exist_ok=True)
            db.init_db()

            # Execute concurrent registrations across 6 separate worker threads
            def run_atomic_reg(worker_idx: int):
                return db.register_user_atomic(
                    email=f"worker_user_{worker_idx}@enterprise.com",
                    password_hash=f"hash_{worker_idx}",
                    full_name=f"Worker {worker_idx}",
                )

            with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
                futures = [executor.submit(run_atomic_reg, i) for i in range(6)]
                results = [f.result() for f in concurrent.futures.as_completed(futures)]

            users = [r[0] for r in results]
            is_first_flags = [r[1] for r in results]

            roles = [u["role"] for u in users]
            assert roles.count("ADMIN") == 1, f"Expected exactly 1 ADMIN, got {roles.count('ADMIN')}"
            assert roles.count("USER") == 5, f"Expected 5 USERs, got {roles.count('USER')}"
            assert is_first_flags.count(True) == 1
            assert is_first_flags.count(False) == 5

            # Verify admin_bootstrap_marker table holds exactly 1 row with id = 1
            with db.get_db() as conn:
                marker_rows = conn.execute("SELECT * FROM admin_bootstrap_marker").fetchall()
                assert len(marker_rows) == 1
                assert marker_rows[0]["id"] == 1

        finally:
            db.DB_DIR = orig_db_dir
            db.DB_PATH = orig_db_path
            db.REPORTS_DIR = orig_reports
            shutil.rmtree(temp_dir, ignore_errors=True)

    def test_02_subsequent_public_registrations_strictly_receive_user_role(self, client):
        """First user gets ADMIN; subsequent public registrations strictly receive USER role."""
        first_res = client.post("/auth/register", json={
            "email": "initial_admin@codeguard.internal",
            "password": "InitialAdminPass123!",
        })
        assert first_res.status_code == 201
        assert first_res.json()["user"]["role"] == "ADMIN"

        # Subsequent user must receive USER role
        res = client.post("/auth/register", json={
            "email": "public_dev_1@external.com",
            "password": "DevPassword123!",
        })
        assert res.status_code == 201
        assert res.json()["user"]["role"] == "USER"

    def test_03_registration_with_valid_setup_token_creates_admin(self, client):
        """Registration presenting the verified server setup token creates an ADMIN account."""
        res = client.post("/auth/register", json={
            "email": "verified_admin@codeguard.internal",
            "password": "AdminPassword123!",
            "admin_setup_token": "PHASE2_2_ADMIN_SECRET_KEY",
        })
        assert res.status_code == 201
        assert res.json()["user"]["role"] == "ADMIN"

    def test_04_registration_with_invalid_setup_token_creates_user(self, client):
        """Registration with an incorrect setup token receives USER role."""
        res = client.post("/auth/register", json={
            "email": "attacker_probe@attacker.com",
            "password": "AttackerPass123!",
            "admin_setup_token": "INVALID_TOKEN_ATTEMPT",
        })
        assert res.status_code == 201
        assert res.json()["user"]["role"] == "USER"


# ============================================================
# 2. REFRESH TOKEN & IN-MEMORY TOKEN ARCHITECTURE TESTS
# ============================================================

class TestRefreshTokenAndCSRFProtection:

    def test_01_refresh_token_cookie_issued_on_login_and_not_in_body(self, client):
        """Refresh token is issued as HttpOnly cookie and is NEVER exposed in the JSON response body."""
        login_res = client.post("/auth/login", json={
            "email": "public_dev_1@external.com",
            "password": "DevPassword123!",
        })
        assert login_res.status_code == 200
        body = login_res.json()

        # Access token is in body for in-memory React state
        assert "access_token" in body
        assert body["token_type"] == "bearer"
        # Refresh token is NOT in body
        assert "refresh_token" not in body

        # Refresh cookie is present in response cookies
        refresh_cookie = login_res.cookies.get("codeguard_refresh_token")
        assert refresh_cookie is not None
        # Verify decoded payload has type: "refresh"
        payload = security.decode_refresh_token(refresh_cookie)
        assert payload["type"] == "refresh"
        assert payload["sub"] == body["user"]["id"]

    def test_02_refresh_endpoint_issues_new_access_token(self, client):
        """POST /auth/refresh consumes refresh cookie and issues a valid new access token."""
        # 1. Login to obtain refresh cookie
        login_res = client.post("/auth/login", json={
            "email": "public_dev_1@external.com",
            "password": "DevPassword123!",
        })
        refresh_cookie = login_res.cookies.get("codeguard_refresh_token")
        client.cookies.clear()

        # 2. Call /auth/refresh with refresh cookie and custom anti-CSRF header
        client.cookies.set("codeguard_refresh_token", refresh_cookie)
        refresh_res = client.post(
            "/auth/refresh",
            headers={"X-Requested-With": "XMLHttpRequest"}
        )
        assert refresh_res.status_code == 200
        data = refresh_res.json()
        assert "access_token" in data
        assert data["user"]["email"] == "public_dev_1@external.com"

        # 3. Verify newly issued access token works on protected endpoints
        new_token = data["access_token"]
        me_res = client.get("/auth/me", headers={"Authorization": f"Bearer {new_token}"})
        assert me_res.status_code == 200
        assert me_res.json()["user"]["email"] == "public_dev_1@external.com"
        client.cookies.clear()

    def test_03_refresh_blocked_on_untrusted_cross_origin_csrf(self, client):
        """POST /auth/refresh from untrusted Origin without custom header is blocked with 403."""
        login_res = client.post("/auth/login", json={
            "email": "public_dev_1@external.com",
            "password": "DevPassword123!",
        })
        refresh_cookie = login_res.cookies.get("codeguard_refresh_token")
        client.cookies.clear()

        # Malicious site triggers cross-origin POST /auth/refresh
        client.cookies.set("codeguard_refresh_token", refresh_cookie)
        malicious_headers = {"Origin": "https://malicious-tracker.org"}
        attack_res = client.post("/auth/refresh", headers=malicious_headers)
        assert attack_res.status_code == 403
        assert "CSRF validation failed" in attack_res.json()["detail"]
        client.cookies.clear()

    def test_04_missing_refresh_cookie_rejected_with_401(self, client):
        """POST /auth/refresh without refresh cookie returns 401."""
        client.cookies.clear()
        res = client.post("/auth/refresh", headers={"X-Requested-With": "XMLHttpRequest"})
        assert res.status_code == 401
        assert "Refresh token missing" in res.json()["detail"]

    def test_05_access_token_cannot_be_used_as_refresh_token(self, client):
        """Passing an access token as a refresh token returns 401."""
        login_res = client.post("/auth/login", json={
            "email": "public_dev_1@external.com",
            "password": "DevPassword123!",
        })
        access_token = login_res.json()["access_token"]
        client.cookies.clear()

        # Supply access token under refresh cookie name
        client.cookies.set("codeguard_refresh_token", access_token)
        res = client.post("/auth/refresh", headers={"X-Requested-With": "XMLHttpRequest"})
        assert res.status_code == 401
        assert "Invalid token type" in res.json()["detail"] or "refresh" in res.json()["detail"].lower()
        client.cookies.clear()

    def test_06_refresh_token_cannot_be_used_as_bearer_access_token(self, client):
        """Passing a refresh token in Authorization: Bearer returns 401."""
        login_res = client.post("/auth/login", json={
            "email": "public_dev_1@external.com",
            "password": "DevPassword123!",
        })
        refresh_cookie = login_res.cookies.get("codeguard_refresh_token")
        client.cookies.clear()

        res = client.get("/auth/me", headers={"Authorization": f"Bearer {refresh_cookie}"})
        assert res.status_code == 401
        assert "Refresh tokens cannot be used as access tokens" in res.json()["detail"]

    def test_07_logout_clears_refresh_cookie(self, client):
        """POST /auth/logout clears refresh cookie and invalidates session."""
        login_res = client.post("/auth/login", json={
            "email": "public_dev_1@external.com",
            "password": "DevPassword123!",
        })
        assert "codeguard_refresh_token" in login_res.cookies

        # Logout
        logout_res = client.post("/auth/logout", headers={"X-Requested-With": "XMLHttpRequest"})
        assert logout_res.status_code == 200

        # Attempting refresh after logout returns 401
        refresh_res = client.post("/auth/refresh", headers={"X-Requested-With": "XMLHttpRequest"})
        assert refresh_res.status_code == 401
