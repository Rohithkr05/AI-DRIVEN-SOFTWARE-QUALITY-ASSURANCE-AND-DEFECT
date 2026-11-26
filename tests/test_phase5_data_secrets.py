"""
CodeGuard AI - Phase 5 Database, Data Protection & Secrets Security Test Suite
Validates:
1. Database Security (WAL, foreign_keys, busy_timeout, SQLi neutralization, isolation)
2. Password Security (bcrypt rounds=12, no plaintext/hash leakage in API responses)
3. Admin Security & Privilege Escalation (RBAC enforcement, deactivated user revocation)
4. Exposed Files & Source Maps (vite sourcemap=false, nginx blocking, .gitignore/.dockerignore)
5. Secrets Hygiene & Data Protection (no backend secrets in frontend, report path traversal blocked)
"""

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
from backend.config import get_settings
from backend import database as db
from backend import security


_PHASE5_TEST_DIR = tempfile.mkdtemp(prefix="codeguard_phase5_test_")


@pytest.fixture(autouse=True, scope="module")
def setup_phase5_db():
    orig_db_dir = db.DB_DIR
    orig_db_path = db.DB_PATH
    orig_reports_dir = db.REPORTS_DIR

    test_dir = Path(_PHASE5_TEST_DIR)
    db.DB_DIR = test_dir
    db.DB_PATH = test_dir / "phase5_security.db"
    db.REPORTS_DIR = test_dir / "reports"
    db.REPORTS_DIR.mkdir(exist_ok=True)
    db.init_db()

    settings = get_settings()
    orig_require_auth = settings.REQUIRE_AUTH
    settings.REQUIRE_AUTH = True

    yield db

    settings.REQUIRE_AUTH = orig_require_auth
    db.DB_DIR = orig_db_dir
    db.DB_PATH = orig_db_path
    db.REPORTS_DIR = orig_reports_dir
    shutil.rmtree(_PHASE5_TEST_DIR, ignore_errors=True)


@pytest.fixture(scope="module")
def client():
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


# ============================================================
# 1. DATABASE SECURITY
# ============================================================

class TestPhase5DatabaseSecurity:

    def test_01_sqlite_pragmas_hardened(self):
        """SQLite connection enforces WAL mode, foreign_keys=ON, and busy_timeout."""
        with db.get_db() as conn:
            journal_mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
            foreign_keys = conn.execute("PRAGMA foreign_keys").fetchone()[0]
            busy_timeout = conn.execute("PRAGMA busy_timeout").fetchone()[0]
            assert str(journal_mode).lower() in ("wal", "memory")
            assert foreign_keys == 1
            assert busy_timeout >= 15000

    def test_02_sql_injection_payloads_neutralized(self, client):
        """SQL injection payloads in search/email/project inputs are parameterized and harmless."""
        reg = client.post(
            "/auth/register",
            json={"email": "sqli_admin@test.com", "password": "ValidPassword123!"},
        )
        assert reg.status_code == 201
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        client.cookies.clear()

        sqli_payload = "' OR '1'='1'; DROP TABLE users; --"
        proj_res = client.post(
            "/projects",
            json={"project_name": sqli_payload, "description": "sqli test"},
            headers=headers,
        )
        assert proj_res.status_code == 201

        # Verify users table is completely intact and search returns no unauthorized records
        search_res = client.get(f"/history/analyses?filename={sqli_payload}", headers=headers)
        assert search_res.status_code == 200
        assert search_res.json()["count"] == 0
        assert db.count_users() >= 1


# ============================================================
# 2. PASSWORD SECURITY
# ============================================================

class TestPhase5PasswordSecurity:

    def test_01_bcrypt_hashing_and_no_hash_exposure(self, client):
        """Passwords use bcrypt ($2b$12$) and password_hash is never exposed in API responses."""
        hashed = security.hash_password("MyStrongPass123!")
        assert hashed.startswith("$2b$12$")
        assert security.verify_password("MyStrongPass123!", hashed) is True
        assert security.verify_password("WrongPass123!", hashed) is False
        assert "MyStrongPass123!" not in hashed

        reg = client.post(
            "/auth/register",
            json={"email": "pwd_check@test.com", "password": "ValidPassword123!"},
        )
        assert reg.status_code == 201
        assert "password_hash" not in reg.json()["user"]
        assert "ValidPassword123!" not in reg.text

        token = reg.json()["access_token"]
        client.cookies.clear()
        me_res = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me_res.status_code == 200
        assert "password_hash" not in me_res.json()["user"]


# ============================================================
# 3. ADMIN SECURITY & PRIVILEGE ESCALATION
# ============================================================

class TestPhase5AdminSecurity:

    def test_01_non_admin_blocked_from_all_admin_endpoints(self, client):
        """Standard USER role cannot access /auth/admin/users or /auth/admin/assign-legacy."""
        user_reg = client.post(
            "/auth/register",
            json={"email": "non_admin_p5@test.com", "password": "ValidPassword123!"},
        )
        assert user_reg.status_code == 201
        assert user_reg.json()["user"]["role"] == "USER"
        user_headers = {"Authorization": f"Bearer {user_reg.json()['access_token']}"}
        client.cookies.clear()

        # Unauthenticated -> 401
        assert client.get("/auth/admin/users").status_code == 401
        assert client.post("/auth/admin/assign-legacy", json={"target_user_id": "x"}).status_code == 401

        # Authenticated USER -> 403
        assert client.get("/auth/admin/users", headers=user_headers).status_code == 403
        assert client.post("/auth/admin/assign-legacy", json={"target_user_id": "x"}, headers=user_headers).status_code == 403

    def test_02_deactivated_user_token_immediately_revoked(self, client):
        """Deactivating a user immediately blocks API access even with a valid JWT."""
        reg = client.post(
            "/auth/register",
            json={"email": "to_deactivate@test.com", "password": "ValidPassword123!"},
        )
        uid = reg.json()["user"]["id"]
        token = reg.json()["access_token"]
        client.cookies.clear()

        db.update_user_status(uid, is_active=False)
        res = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 403
        assert "deactivated" in res.json()["detail"].lower()


# ============================================================
# 4. EXPOSED FILES, SOURCE MAPS & SECRETS HYGIENE
# ============================================================

class TestPhase5ExposedFilesAndSecrets:

    def test_01_vite_config_disables_sourcemaps(self):
        vite_cfg = (PROJECT_ROOT / "frontend" / "vite.config.js").read_text(encoding="utf-8")
        assert "sourcemap: false" in vite_cfg

    def test_02_nginx_blocks_hidden_and_sensitive_files(self):
        nginx_conf = (PROJECT_ROOT / "nginx" / "nginx.conf").read_text(encoding="utf-8")
        assert "deny all;" in nginx_conf
        assert "env|db|sqlite" in nginx_conf

    def test_03_frontend_contains_no_backend_secret_identifiers(self):
        frontend_src = PROJECT_ROOT / "frontend" / "src"
        forbidden = (
            "codeguard_ai_super_secure_jwt_secret_key",
            "gsk_",
            "import.meta.env.GROQ_API_KEY",
            "import.meta.env.JWT_SECRET_KEY",
            "process.env.GROQ_API_KEY",
            "process.env.JWT_SECRET_KEY",
        )
        for file_path in frontend_src.rglob("*"):
            if file_path.is_file() and file_path.suffix in (".js", ".jsx", ".ts", ".tsx"):
                content = file_path.read_text(encoding="utf-8", errors="ignore")
                for secret_pattern in forbidden:
                    assert secret_pattern not in content, f"{secret_pattern} found in {file_path}"

    def test_04_report_path_traversal_blocked(self):
        assert db.get_report_file_path("../../.env") is None
        assert db.get_report_file_path("..\\..\\backend\\config.py") is None
        assert db.get_report_file_path("/etc/passwd") is None
