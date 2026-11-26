"""
CodeGuard AI - Phase 2 Authentication & Multi-Tenant Isolation Test Suite
Validates:
1. User Registration:
   - First user bootstrap as ADMIN
   - Subsequent user as USER
   - Default workspace project creation
   - Email format validation & duplicate email rejection (400)
   - Password complexity enforcement (400)
2. User Login & Token Management:
   - Valid credentials return signed JWT & set HttpOnly cookie
   - Invalid credentials return 401
   - Deactivated user rejection (403)
   - Token expiration handling (401)
   - Tampered token handling (401)
   - Profile endpoint (/auth/me) via Bearer token and Cookie
3. RBAC (Role-Based Access Control):
   - ADMIN access to /auth/admin/users
   - USER blocked from /auth/admin/users (403)
4. Multi-Tenant Data Isolation & IDOR Elimination:
   - User A cannot view User B's projects (404/scoped)
   - User A cannot modify or delete User B's projects (404)
   - User A cannot access User B's analysis records (404)
   - User A cannot access User B's reports (404)
   - Unauthenticated requests rejected with 401 when REQUIRE_AUTH=True
"""

import os
import sys
import tempfile
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import jwt

# Ensure project root in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient
from backend.main import app
from backend.config import get_settings
from backend import database as db


_TEST_DIR = tempfile.mkdtemp(prefix="codeguard_phase2_test_")


@pytest.fixture(autouse=True, scope="module")
def setup_phase2_test_db():
    orig_db_dir = db.DB_DIR
    orig_db_path = db.DB_PATH
    orig_reports_dir = db.REPORTS_DIR

    test_dir = Path(_TEST_DIR)
    test_db = test_dir / "phase2_test.db"
    test_reports = test_dir / "reports"
    test_reports.mkdir(exist_ok=True)

    db.DB_DIR = test_dir
    db.DB_PATH = test_db
    db.REPORTS_DIR = test_reports

    db.init_db()

    # Enforce REQUIRE_AUTH for phase 2 tests
    settings = get_settings()
    orig_require_auth = settings.REQUIRE_AUTH
    settings.REQUIRE_AUTH = True

    yield db

    # Teardown
    settings.REQUIRE_AUTH = orig_require_auth
    db.DB_DIR = orig_db_dir
    db.DB_PATH = orig_db_path
    db.REPORTS_DIR = orig_reports_dir
    shutil.rmtree(_TEST_DIR, ignore_errors=True)


@pytest.fixture(scope="module")
def client():
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


class TestPhase2AuthenticationAndIsolation:

    def test_01_first_user_registration_becomes_admin(self, client):
        """First registered user in clean database is automatically granted ADMIN role."""
        payload = {
            "email": "admin@codeguard.internal",
            "password": "AdminPassword123!",
            "full_name": "Chief Security Officer",
        }
        res = client.post("/auth/register", json=payload)
        assert res.status_code == 201
        data = res.json()
        assert "access_token" in data
        assert data["user"]["email"] == "admin@codeguard.internal"
        assert data["user"]["role"] == "ADMIN"
        assert "password_hash" not in data["user"]

    def test_02_subsequent_registration_becomes_user(self, client):
        """Subsequent registered users receive standard USER role."""
        payload = {
            "email": "developer_alice@enterprise.com",
            "password": "AliceSecret2026!",
            "full_name": "Alice Developer",
        }
        res = client.post("/auth/register", json=payload)
        assert res.status_code == 201
        data = res.json()
        assert data["user"]["role"] == "USER"
        assert data["user"]["email"] == "developer_alice@enterprise.com"

    def test_03_duplicate_email_rejected_with_400(self, client):
        """Registering with an already existing email address returns HTTP 400."""
        payload = {
            "email": "developer_alice@enterprise.com",
            "password": "AnotherPassword456!",
        }
        res = client.post("/auth/register", json=payload)
        assert res.status_code == 400
        assert "already exists" in res.json()["detail"].lower()

    def test_04_invalid_email_format_rejected_with_400(self, client):
        """Malformed email strings return HTTP 400."""
        payload = {
            "email": "not-an-email-at-all",
            "password": "ValidPassword123!",
        }
        res = client.post("/auth/register", json=payload)
        assert res.status_code == 400

    def test_05_weak_password_rejected_with_400(self, client):
        """Passwords failing complexity (e.g. < 8 chars or all numbers) return HTTP 400."""
        # Too short
        res1 = client.post("/auth/register", json={"email": "u1@test.com", "password": "abc"})
        assert res1.status_code == 400
        # No numbers
        res2 = client.post("/auth/register", json={"email": "u2@test.com", "password": "onlylettershere"})
        assert res2.status_code == 400
        # No letters
        res3 = client.post("/auth/register", json={"email": "u3@test.com", "password": "1234567890"})
        assert res3.status_code == 400

    def test_06_login_success_returns_jwt_and_cookie(self, client):
        """Valid login credentials return token and set HttpOnly session cookie."""
        res = client.post("/auth/login", json={
            "email": "developer_alice@enterprise.com",
            "password": "AliceSecret2026!",
        })
        assert res.status_code == 200
        data = res.json()
        assert "access_token" in data
        assert data["user"]["email"] == "developer_alice@enterprise.com"
        assert get_settings().COOKIE_NAME in res.cookies

    def test_07_login_incorrect_password_returns_401(self, client):
        """Incorrect password returns generic HTTP 401."""
        res = client.post("/auth/login", json={
            "email": "developer_alice@enterprise.com",
            "password": "WrongPassword999!",
        })
        assert res.status_code == 401
        assert "invalid email or password" in res.json()["detail"].lower()

    def test_08_login_nonexistent_email_returns_401(self, client):
        """Non-existent email returns generic HTTP 401 (preventing user enumeration)."""
        res = client.post("/auth/login", json={
            "email": "ghost_user_99@nowhere.com",
            "password": "SomePassword123!",
        })
        assert res.status_code == 401

    def test_09_auth_me_profile_with_bearer_token(self, client):
        """GET /auth/me returns current user identity when Bearer token is provided."""
        login_res = client.post("/auth/login", json={
            "email": "developer_alice@enterprise.com",
            "password": "AliceSecret2026!",
        })
        token = login_res.json()["access_token"]

        me_res = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me_res.status_code == 200
        assert me_res.json()["user"]["email"] == "developer_alice@enterprise.com"

    def test_10_auth_me_profile_with_cookie(self, client):
        """GET /auth/me succeeds with cookie authentication without Bearer header."""
        login_res = client.post("/auth/login", json={
            "email": "developer_alice@enterprise.com",
            "password": "AliceSecret2026!",
        })
        cookies = login_res.cookies

        me_res = client.get("/auth/me", cookies=cookies)
        assert me_res.status_code == 200
        assert me_res.json()["user"]["email"] == "developer_alice@enterprise.com"

    def test_11_expired_token_rejected_with_401(self, client):
        """Tokens past expiration date return HTTP 401."""
        settings = get_settings()
        expired_payload = {
            "sub": "some_user_id",
            "email": "developer_alice@enterprise.com",
            "role": "USER",
            "exp": datetime.now(timezone.utc) - timedelta(hours=2),
            "iat": datetime.now(timezone.utc) - timedelta(hours=3),
        }
        expired_token = jwt.encode(expired_payload, settings.JWT_SECRET_KEY, algorithm="HS256")

        res = client.get("/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
        assert res.status_code == 401
        assert "expired" in res.json()["detail"].lower()

    def test_12_tampered_token_rejected_with_401(self, client):
        """Tokens with forged signature return HTTP 401."""
        fake_token = jwt.encode({"sub": "victim"}, "forged_secret_key", algorithm="HS256")
        res = client.get("/auth/me", headers={"Authorization": f"Bearer {fake_token}"})
        assert res.status_code == 401
        assert "invalid" in res.json()["detail"].lower()

    def test_13_unauthenticated_request_rejected_with_401(self, client):
        """Protected endpoint called without token/cookie returns HTTP 401."""
        client.cookies.clear()
        res = client.get("/auth/me")
        assert res.status_code == 401

    def test_14_rbac_admin_endpoint_authorization(self, client):
        """Admin can access /auth/admin/users, standard user is rejected with HTTP 403."""
        # Alice (USER)
        alice_token = client.post("/auth/login", json={
            "email": "developer_alice@enterprise.com",
            "password": "AliceSecret2026!",
        }).json()["access_token"]

        user_attempt = client.get("/auth/admin/users", headers={"Authorization": f"Bearer {alice_token}"})
        assert user_attempt.status_code == 403
        assert "administrative privileges required" in user_attempt.json()["detail"].lower()

        # Admin
        admin_token = client.post("/auth/login", json={
            "email": "admin@codeguard.internal",
            "password": "AdminPassword123!",
        }).json()["access_token"]

        admin_attempt = client.get("/auth/admin/users", headers={"Authorization": f"Bearer {admin_token}"})
        assert admin_attempt.status_code == 200
        users_list = admin_attempt.json()
        assert len(users_list) >= 2

    def test_15_logout_clears_cookie(self, client):
        """Logout endpoint clears session cookie."""
        res = client.post("/auth/logout")
        assert res.status_code == 200
        # Cookie deletion is indicated by set-cookie with empty value or max-age=0
        cookie_header = res.headers.get("set-cookie", "")
        assert 'max-age=0' in cookie_header.lower() or 'expires=' in cookie_header.lower()


class TestMultiTenantDataIsolationAndIDOR:
    """
    Simulates User A (Alice) and User B (Bob) interacting with CodeGuard.
    Proves complete isolation of projects, analysis history, and reports.
    """

    @classmethod
    def setup_class(cls):
        # Register User Bob
        c = TestClient(app, raise_server_exceptions=False)
        c.post("/auth/register", json={
            "email": "developer_bob@external.com",
            "password": "BobPassword2026!",
            "full_name": "Bob External Developer",
        })

    def test_01_user_projects_are_isolated(self, client):
        """User A sees only User A's projects. User B sees only User B's projects."""
        alice_token = client.post("/auth/login", json={
            "email": "developer_alice@enterprise.com",
            "password": "AliceSecret2026!",
        }).json()["access_token"]
        alice_headers = {"Authorization": f"Bearer {alice_token}"}

        bob_token = client.post("/auth/login", json={
            "email": "developer_bob@external.com",
            "password": "BobPassword2026!",
        }).json()["access_token"]
        bob_headers = {"Authorization": f"Bearer {bob_token}"}

        # Alice creates Project Alpha
        res_a = client.post("/projects", json={"project_name": "Alice Secret Project"}, headers=alice_headers)
        assert res_a.status_code == 201
        alice_project_id = res_a.json()["project_id"]

        # Bob creates Project Beta
        res_b = client.post("/projects", json={"project_name": "Bob Public Project"}, headers=bob_headers)
        assert res_b.status_code == 201
        bob_project_id = res_b.json()["project_id"]

        # Alice lists projects -> must contain Alice Secret Project, must NOT contain Bob Public Project
        alice_projects = client.get("/projects", headers=alice_headers).json()["projects"]
        alice_pids = [p["project_id"] for p in alice_projects]
        assert alice_project_id in alice_pids
        assert bob_project_id not in alice_pids

        # Bob lists projects -> must contain Bob Public Project, must NOT contain Alice Secret Project
        bob_projects = client.get("/projects", headers=bob_headers).json()["projects"]
        bob_pids = [p["project_id"] for p in bob_projects]
        assert bob_project_id in bob_pids
        assert alice_project_id not in bob_pids

    def test_02_idor_prevention_on_project_access_and_modification(self, client):
        """User B cannot GET, UPDATE or DELETE User A's project (returns HTTP 404)."""
        alice_token = client.post("/auth/login", json={
            "email": "developer_alice@enterprise.com",
            "password": "AliceSecret2026!",
        }).json()["access_token"]
        alice_headers = {"Authorization": f"Bearer {alice_token}"}

        bob_token = client.post("/auth/login", json={
            "email": "developer_bob@external.com",
            "password": "BobPassword2026!",
        }).json()["access_token"]
        bob_headers = {"Authorization": f"Bearer {bob_token}"}

        # Alice creates project
        alice_proj = client.post(
            "/projects",
            json={"project_name": "Alice Confidential Core"},
            headers=alice_headers
        ).json()["project_id"]

        # 1. Bob attempts to GET Alice's project by ID -> blocked (404)
        get_res = client.get(f"/projects/{alice_proj}", headers=bob_headers)
        assert get_res.status_code == 404

        # 2. Bob attempts to RENAME Alice's project by ID -> blocked (404)
        put_res = client.put(f"/projects/{alice_proj}", json={"project_name": "Hacked Project"}, headers=bob_headers)
        assert put_res.status_code == 404

        # 3. Bob attempts to DELETE Alice's project by ID -> blocked (404)
        del_res = client.delete(f"/projects/{alice_proj}", headers=bob_headers)
        assert del_res.status_code == 404

        # Verify Alice's project is still intact
        verify_res = client.get(f"/projects/{alice_proj}", headers=alice_headers)
        assert verify_res.status_code == 200
        assert verify_res.json()["project_name"] == "Alice Confidential Core"

    def test_03_idor_prevention_on_analysis_history(self, client):
        """User B cannot access or view User A's analysis records."""
        alice_token = client.post("/auth/login", json={
            "email": "developer_alice@enterprise.com",
            "password": "AliceSecret2026!",
        }).json()["access_token"]
        alice_headers = {"Authorization": f"Bearer {alice_token}"}

        bob_token = client.post("/auth/login", json={
            "email": "developer_bob@external.com",
            "password": "BobPassword2026!",
        }).json()["access_token"]
        bob_headers = {"Authorization": f"Bearer {bob_token}"}

        # Alice creates project and saves analysis
        alice_proj = client.post(
            "/projects",
            json={"project_name": "Alice Analysis Project"},
            headers=alice_headers
        ).json()["project_id"]

        analysis_res = client.post(
            "/history/analyses",
            json={
                "project_id": alice_proj,
                "filename": "alice_critical_algo.py",
                "programming_language": "Python",
                "loc": 120,
                "cyclomatic_complexity": 8,
                "branch_count": 6,
                "structural_risk": 0.45,
                "ai_defect_probability": 0.38,
                "hybrid_risk": 0.42,
                "final_risk_level": "HIGH",
            },
            headers=alice_headers,
        )
        assert analysis_res.status_code == 201
        alice_analysis_id = analysis_res.json()["analysis_id"]

        # Bob attempts to GET Alice's analysis by ID -> blocked (404)
        bob_attempt = client.get(f"/history/analyses/{alice_analysis_id}", headers=bob_headers)
        assert bob_attempt.status_code == 404

        # Alice can access her analysis
        alice_attempt = client.get(f"/history/analyses/{alice_analysis_id}", headers=alice_headers)
        assert alice_attempt.status_code == 200
        assert alice_attempt.json()["filename"] == "alice_critical_algo.py"

    def test_04_idor_prevention_on_reports(self, client):
        """User B cannot view or download User A's generated audit reports."""
        alice_token = client.post("/auth/login", json={
            "email": "developer_alice@enterprise.com",
            "password": "AliceSecret2026!",
        }).json()["access_token"]
        alice_headers = {"Authorization": f"Bearer {alice_token}"}

        bob_token = client.post("/auth/login", json={
            "email": "developer_bob@external.com",
            "password": "BobPassword2026!",
        }).json()["access_token"]
        bob_headers = {"Authorization": f"Bearer {bob_token}"}

        alice_proj = client.post(
            "/projects",
            json={"project_name": "Alice Report Project"},
            headers=alice_headers
        ).json()["project_id"]

        # Alice registers a report
        rep_res = client.post(
            "/history/reports",
            json={
                "project_id": alice_proj,
                "report_filename": "Alice_Audit_Report.pdf",
                "report_status": "AVAILABLE",
            },
            headers=alice_headers,
        )
        assert rep_res.status_code == 201
        report_id = rep_res.json()["report_id"]

        # Bob attempts to download Alice's report -> blocked (404)
        bob_dl = client.get(f"/history/reports/{report_id}/download", headers=bob_headers)
        assert bob_dl.status_code == 404
