"""
CodeGuard AI - Phase 2.1 Authentication & Multi-Tenant Security Review Test Suite
Validates the 4 core review areas:
1. Token Storage & CSRF Protection:
   - Malicious cross-origin state-changing cookie requests blocked (403)
   - Trusted-origin state-changing cookie requests permitted
   - Anti-CSRF custom header (X-Requested-With / X-CSRF-Token) permitted
   - Bearer token authentication bypasses CSRF checks (ambient credentials not used)
2. Admin Bootstrap & Race Conditions:
   - Concurrent simultaneous registrations on clean DB create exactly 1 ADMIN and 1 USER
   - Unauthorized public registration without token gets USER role
   - Invalid setup token gets USER role (not ADMIN)
   - Valid setup token successfully grants ADMIN role via constant-time comparison
3. Database Scoping & IDOR Prevention:
   - Direct database method scoping across all entities (projects, analyses, refactorings, verifications, reports, recommendations)
   - API endpoints enforce multi-tenant isolation and reject cross-user access with 404
4. Legacy Data Assignment:
   - Non-admin blocked from /auth/admin/assign-legacy with 403
   - Assignment to non-existent user returns 404
   - Assignment to deactivated user returns 400
   - Admin assignment successfully migrates unowned records (user_id IS NULL)
   - Records already owned by other users (user_id IS NOT NULL) are NEVER transferred
"""

import concurrent.futures
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict

import pytest
from fastapi.testclient import TestClient

# Ensure project root in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.main import app
from backend.config import get_settings
from backend import database as db
from backend import security


_REVIEW_TEST_DIR = tempfile.mkdtemp(prefix="codeguard_phase2_1_review_")


@pytest.fixture(autouse=True, scope="module")
def setup_review_test_db():
    orig_db_dir = db.DB_DIR
    orig_db_path = db.DB_PATH
    orig_reports_dir = db.REPORTS_DIR

    test_dir = Path(_REVIEW_TEST_DIR)
    test_db = test_dir / "phase2_1_review.db"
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
    settings.INITIAL_ADMIN_SETUP_TOKEN = "TEST_SECRET_ADMIN_TOKEN_99"
    settings.ALLOWED_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]

    yield db

    # Teardown
    settings.REQUIRE_AUTH = orig_require_auth
    settings.INITIAL_ADMIN_SETUP_TOKEN = orig_admin_token
    settings.ALLOWED_ORIGINS = orig_allowed_origins
    db.DB_DIR = orig_db_dir
    db.DB_PATH = orig_db_path
    db.REPORTS_DIR = orig_reports_dir
    shutil.rmtree(_REVIEW_TEST_DIR, ignore_errors=True)


@pytest.fixture(scope="module")
def client():
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


# ============================================================
# AREA 1: TOKEN STORAGE & CSRF PROTECTION
# ============================================================

class TestArea1TokenStorageAndCSRF:

    def test_01_cookie_auth_state_changing_blocked_on_untrusted_origin(self, client):
        """Cross-site state-changing request with cookie and malicious Origin is rejected with 403."""
        # 1. Register/Login user to obtain valid cookie
        reg_res = client.post("/auth/register", json={
            "email": "csrf_victim@enterprise.com",
            "password": "VictimPassword123!",
        })
        assert reg_res.status_code == 201
        cookie_val = reg_res.cookies.get("codeguard_token")
        assert cookie_val is not None

        # 2. Simulate cross-site attack: Browser includes ambient cookie, but Origin is untrusted
        client.cookies.set("codeguard_token", cookie_val)
        malicious_headers = {
            "Origin": "https://evil-attacker-site.com",
            "Content-Type": "application/json",
        }
        attack_res = client.post(
            "/projects",
            json={"project_name": "Forged Project"},
            headers=malicious_headers,
        )
        assert attack_res.status_code == 403
        assert "CSRF validation failed" in attack_res.json()["detail"]
        client.cookies.clear()

    def test_02_cookie_auth_allowed_on_trusted_origin(self, client):
        """State-changing request with cookie and trusted Origin (e.g. localhost:5173) succeeds."""
        login_res = client.post("/auth/login", json={
            "email": "csrf_victim@enterprise.com",
            "password": "VictimPassword123!",
        })
        assert login_res.status_code == 200
        cookie_val = login_res.cookies.get("codeguard_token")

        client.cookies.set("codeguard_token", cookie_val)
        trusted_headers = {
            "Origin": "http://localhost:5173",
            "Content-Type": "application/json",
        }
        res = client.post(
            "/projects",
            json={"project_name": "Legitimate Project"},
            headers=trusted_headers,
        )
        assert res.status_code == 201
        client.cookies.clear()

    def test_03_cookie_auth_allowed_with_custom_anti_csrf_header(self, client):
        """State-changing request with cookie and X-Requested-With header succeeds."""
        login_res = client.post("/auth/login", json={
            "email": "csrf_victim@enterprise.com",
            "password": "VictimPassword123!",
        })
        cookie_val = login_res.cookies.get("codeguard_token")

        client.cookies.set("codeguard_token", cookie_val)
        custom_headers = {
            "X-Requested-With": "XMLHttpRequest",
            "Content-Type": "application/json",
        }
        res = client.post(
            "/projects",
            json={"project_name": "Header Protected Project"},
            headers=custom_headers,
        )
        assert res.status_code == 201
        client.cookies.clear()

    def test_04_bearer_auth_not_subject_to_csrf_checks(self, client):
        """Bearer token authentication does not rely on ambient credentials, so Origin is not restricted."""
        login_res = client.post("/auth/login", json={
            "email": "csrf_victim@enterprise.com",
            "password": "VictimPassword123!",
        })
        token = login_res.json()["access_token"]
        client.cookies.clear()

        # External client with custom Origin using Bearer token
        headers = {
            "Authorization": f"Bearer {token}",
            "Origin": "https://external-api-client.org",
            "Content-Type": "application/json",
        }
        res = client.post(
            "/projects",
            json={"project_name": "Bearer Project"},
            headers=headers,
        )
        assert res.status_code == 201


# ============================================================
# AREA 2: ADMIN BOOTSTRAP & RACE CONDITIONS
# ============================================================

class TestArea2AdminBootstrapAndConcurrency:

    def test_01_concurrent_first_user_registration_race_condition(self):
        """
        Simulate concurrent first-user registrations against a fresh database.
        Ensures thread safety and atomicity: exactly 1 becomes ADMIN, others become USER.
        """
        temp_dir = tempfile.mkdtemp(prefix="codeguard_race_test_")
        orig_db_dir, orig_db_path, orig_reports = db.DB_DIR, db.DB_PATH, db.REPORTS_DIR
        try:
            t_path = Path(temp_dir)
            db.DB_DIR = t_path
            db.DB_PATH = t_path / "race_test.db"
            db.REPORTS_DIR = t_path / "reports"
            db.REPORTS_DIR.mkdir(exist_ok=True)
            db.init_db()

            assert db.count_users() == 0

            results = []

            def register_worker(user_idx: int):
                with TestClient(app, raise_server_exceptions=False) as c:
                    return c.post("/auth/register", json={
                        "email": f"concurrent_user_{user_idx}@test.com",
                        "password": f"SecurePassword{user_idx}!",
                    })

            # Fire 4 simultaneous registration requests concurrently
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
                futures = [executor.submit(register_worker, i) for i in range(4)]
                for f in concurrent.futures.as_completed(futures):
                    res = f.result()
                    assert res.status_code == 201
                    results.append(res.json()["user"])

            roles = [r["role"] for r in results]
            admin_count = roles.count("ADMIN")
            user_count = roles.count("USER")

            # Exactly one initial user must receive ADMIN; remaining 3 must receive USER
            assert admin_count == 1, f"Expected exactly 1 ADMIN, found {admin_count}"
            assert user_count == 3, f"Expected 3 USERs, found {user_count}"

        finally:
            db.DB_DIR = orig_db_dir
            db.DB_PATH = orig_db_path
            db.REPORTS_DIR = orig_reports
            shutil.rmtree(temp_dir, ignore_errors=True)

    def test_02_invalid_setup_token_gets_user_role(self, client):
        """Registration with an incorrect setup token is granted USER role, not ADMIN."""
        res = client.post("/auth/register", json={
            "email": "hacker_wannabe@attacker.com",
            "password": "HackerPassword123!",
            "admin_setup_token": "WRONG_TOKEN_GUESS",
        })
        assert res.status_code == 201
        assert res.json()["user"]["role"] == "USER"

    def test_03_valid_setup_token_gets_admin_role(self, client):
        """Registration with the verified setup token is granted ADMIN role."""
        res = client.post("/auth/register", json={
            "email": "authorized_admin@codeguard.internal",
            "password": "AuthorizedPassword123!",
            "admin_setup_token": "TEST_SECRET_ADMIN_TOKEN_99",
        })
        assert res.status_code == 201
        assert res.json()["user"]["role"] == "ADMIN"


# ============================================================
# AREA 3: DATABASE OWNERSHIP & MULTI-TENANT ISOLATION
# ============================================================

class TestArea3DatabaseOwnershipAndScoping:

    def test_01_direct_db_method_scoping(self):
        """Test database methods directly with user_id parameter scoping."""
        # Create two distinct test users
        u1 = db.create_user("db_user_1@test.com", "hash1", "User One", "USER")
        u2 = db.create_user("db_user_2@test.com", "hash2", "User Two", "USER")
        u1_id = u1["id"]
        u2_id = u2["id"]

        # User 1 creates project
        p1 = db.create_project("proj-u1-1", "User 1 Project", "Description", user_id=u1_id)
        assert p1["user_id"] == u1_id

        # User 2 attempting to get User 1 project returns None
        assert db.get_project("proj-u1-1", user_id=u2_id) is None
        # User 1 can get own project
        assert db.get_project("proj-u1-1", user_id=u1_id) is not None

        # User 2 attempting to update User 1 project returns None and does not change it
        upd = db.update_project("proj-u1-1", name="Hijacked", user_id=u2_id)
        assert upd is None
        assert db.get_project("proj-u1-1", user_id=u1_id)["project_name"] == "User 1 Project"

        # User 2 attempting to delete User 1 project returns False
        assert db.delete_project("proj-u1-1", user_id=u2_id) is False
        assert db.get_project("proj-u1-1", user_id=u1_id) is not None

        # Analysis scoping
        a1 = db.save_analysis(
            analysis_id="anal-u1-1",
            project_id="proj-u1-1",
            filename="user1_code.py",
            programming_language="Python",
            file_hash="hash123",
            loc=50.0,
            cyclomatic_complexity=5.0,
            branch_count=3.0,
            structural_risk=0.2,
            ai_defect_probability=0.1,
            hybrid_risk=0.15,
            final_risk_level="LOW",
            analysis_status="COMPLETED",
            raw_metrics={},
            raw_analysis={},
            user_id=u1_id,
        )
        assert a1["user_id"] == u1_id
        assert db.get_analysis("anal-u1-1", user_id=u2_id) is None
        assert db.get_analysis("anal-u1-1", user_id=u1_id) is not None

        # Refactoring scoping
        r1 = db.save_refactoring(
            refactoring_id="refac-u1-1",
            analysis_id="anal-u1-1",
            project_id="proj-u1-1",
            provider_used="LOCAL",
            accepted_or_rejected="ACCEPTED",
            summary_of_changes=["Split complex function"],
            verification_status="PASSED",
            user_id=u1_id,
        )
        assert db.get_refactoring("refac-u1-1", user_id=u2_id) is None
        assert db.get_refactoring("refac-u1-1", user_id=u1_id) is not None

        # Verification scoping
        v1 = db.save_verification(
            verification_id="verif-u1-1",
            analysis_id="anal-u1-1",
            project_id="proj-u1-1",
            before_metrics={},
            after_metrics={},
            verification_status="PASSED",
            syntax_status="PASSED",
            automated_test_status="NOT AVAILABLE",
            behavioural_equivalence_status="PROVEN",
            user_id=u1_id,
        )
        assert db.get_verification("verif-u1-1", user_id=u2_id) is None
        assert db.get_verification("verif-u1-1", user_id=u1_id) is not None

        # Report scoping
        rep1 = db.save_report(
            report_id="rep-u1-1",
            project_id="proj-u1-1",
            analysis_id="anal-u1-1",
            report_filename="u1_report.pdf",
            user_id=u1_id,
        )
        assert db.get_report("rep-u1-1", user_id=u2_id) is None
        assert db.get_report("rep-u1-1", user_id=u1_id) is not None

        # Recommendation scoping
        rec1 = db.save_recommendation(
            recommendation_id="rec-u1-1",
            project_id="proj-u1-1",
            analysis_id="anal-u1-1",
            title="Refactor God Function",
            description="Reduce complexity",
            detected_issue="High CC",
            evidence={},
            severity="HIGH",
            priority="HIGH",
            suggested_action="Split function",
            expected_benefit="Maintainability",
            verification_method="Static Analysis",
            user_id=u1_id,
        )
        assert db.get_recommendation("rec-u1-1", user_id=u2_id) is None
        assert db.get_recommendation("rec-u1-1", user_id=u1_id) is not None

    def test_02_cross_user_api_access_blocked(self, client):
        """Cross-user API operations on projects, analyses, and recommendations return 404."""
        # Log in User 1
        u1_res = client.post("/auth/register", json={
            "email": "user_a_scoped@test.com",
            "password": "Password123!",
        })
        u1_token = u1_res.json()["access_token"]
        u1_headers = {"Authorization": f"Bearer {u1_token}"}

        # Log in User 2
        u2_res = client.post("/auth/register", json={
            "email": "user_b_scoped@test.com",
            "password": "Password123!",
        })
        u2_token = u2_res.json()["access_token"]
        u2_headers = {"Authorization": f"Bearer {u2_token}"}

        # User A creates a project
        p_res = client.post(
            "/projects",
            json={"project_name": "User A Sensitive Project"},
            headers=u1_headers,
        )
        assert p_res.status_code == 201
        p_id = p_res.json()["project_id"]

        # User B attempts to view User A's project -> 404
        assert client.get(f"/projects/{p_id}", headers=u2_headers).status_code == 404

        # User B attempts to rename User A's project -> 404
        assert client.put(f"/projects/{p_id}", json={"project_name": "Hacked"}, headers=u2_headers).status_code == 404

        # User B attempts to delete User A's project -> 404
        assert client.delete(f"/projects/{p_id}", headers=u2_headers).status_code == 404

        # User B attempts to view User A's project trends -> 404
        assert client.get(f"/history/trends/{p_id}", headers=u2_headers).status_code == 404

        # User B attempts to view User A's project recommendations -> 404
        assert client.get(f"/recommendations/project/{p_id}", headers=u2_headers).status_code == 404


# ============================================================
# AREA 4: LEGACY DATA ASSIGNMENT
# ============================================================

class TestArea4LegacyDataAssignment:

    def test_01_unauthorized_user_blocked_from_assign_legacy(self, client):
        """Standard USER role receives 403 on /auth/admin/assign-legacy."""
        user_res = client.post("/auth/register", json={
            "email": "standard_dev_legacy@test.com",
            "password": "DevPassword123!",
        })
        token = user_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        res = client.post("/auth/admin/assign-legacy", json={"target_user_id": "dummy-id"}, headers=headers)
        assert res.status_code == 403
        assert "Administrative privileges required" in res.json()["detail"]

    def test_02_assign_legacy_to_nonexistent_user_returns_404(self, client):
        """Admin attempting to assign legacy records to a non-existent user receives 404."""
        admin_res = client.post("/auth/register", json={
            "email": "admin_legacy_mgr@test.com",
            "password": "AdminPassword123!",
            "admin_setup_token": "TEST_SECRET_ADMIN_TOKEN_99",
        })
        admin_token = admin_res.json()["access_token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        res = client.post(
            "/auth/admin/assign-legacy",
            json={"target_user_id": "non-existent-user-uuid"},
            headers=admin_headers,
        )
        assert res.status_code == 404
        assert "does not exist" in res.json()["detail"]

    def test_03_assign_legacy_to_deactivated_user_returns_400(self, client):
        """Admin attempting to assign legacy records to a deactivated user receives 400."""
        # Create and deactivate target user
        target = db.create_user("deactivated_target@test.com", "hash", "Deactivated", "USER")
        db.update_user_status(target["id"], is_active=False)

        # Login admin
        admin_res = client.post("/auth/login", json={
            "email": "admin_legacy_mgr@test.com",
            "password": "AdminPassword123!",
        })
        admin_token = admin_res.json()["access_token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        res = client.post(
            "/auth/admin/assign-legacy",
            json={"target_user_id": target["id"]},
            headers=admin_headers,
        )
        assert res.status_code == 400
        assert "is deactivated" in res.json()["detail"]

    def test_04_admin_assign_legacy_success_and_preserves_existing_ownership(self, client):
        """
        Valid admin assignment transfers unowned records (user_id IS NULL)
        while records already owned by another user (user_id IS NOT NULL) are NEVER transferred.
        """
        # Create active target user
        target_user = db.create_user("active_target@test.com", "hash", "Target", "USER")
        target_id = target_user["id"]

        # Create distinct third-party user who owns records
        other_user = db.create_user("other_owner@test.com", "hash", "Owner", "USER")
        other_id = other_user["id"]

        # Insert 1 unowned legacy project (user_id = None)
        legacy_proj = db.create_project("legacy-p1", "Unowned Legacy Project", "Legacy", user_id=None)
        assert legacy_proj["user_id"] is None

        # Insert 1 project owned by other_user (user_id = other_id)
        owned_proj = db.create_project("owned-p2", "Other User Project", "Owned", user_id=other_id)
        assert owned_proj["user_id"] == other_id

        # Admin triggers legacy assignment
        admin_res = client.post("/auth/login", json={
            "email": "admin_legacy_mgr@test.com",
            "password": "AdminPassword123!",
        })
        admin_headers = {"Authorization": f"Bearer {admin_res.json()['access_token']}"}

        res = client.post(
            "/auth/admin/assign-legacy",
            json={"target_user_id": target_id},
            headers=admin_headers,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "success"
        assert data["assigned_to"] == "active_target@test.com"

        # Verify: legacy project is now owned by target_user
        updated_legacy = db.get_project("legacy-p1", user_id=target_id)
        assert updated_legacy is not None
        assert updated_legacy["user_id"] == target_id

        # Verify: other_user project was NOT modified or transferred!
        untouched_proj = db.get_project("owned-p2", user_id=other_id)
        assert untouched_proj is not None
        assert untouched_proj["user_id"] == other_id
        # Target user CANNOT access other_user project
        assert db.get_project("owned-p2", user_id=target_id) is None
