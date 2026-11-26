"""
CodeGuard AI - Phase 4 Infrastructure & Deployment Security Test Suite
Validates:
1. Docker & Reverse Proxy Hardening (non-root user, healthchecks, .dockerignore, Nginx limits)
2. Distributed Rate Limiter (Redis backend + graceful in-memory fallback)
3. Caching Controls (no-store on auth/sensitive endpoints)
4. Circuit Breaker (Groq AI fast-fail, recovery, sanitized error messages)
5. CI/CD & Production Environment Validation
"""

import shutil
import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.main import app
from backend.config import Settings, get_settings, validate_production_settings
from backend import database as db
from backend import security
from src.refactoring.llm_service import (
    GroqCircuitBreaker,
    get_groq_circuit_breaker,
    refactor_code,
)


_PHASE4_TEST_DIR = tempfile.mkdtemp(prefix="codeguard_phase4_test_")


@pytest.fixture(autouse=True, scope="module")
def setup_phase4_db():
    orig_db_dir = db.DB_DIR
    orig_db_path = db.DB_PATH
    orig_reports_dir = db.REPORTS_DIR

    test_dir = Path(_PHASE4_TEST_DIR)
    db.DB_DIR = test_dir
    db.DB_PATH = test_dir / "phase4_infra.db"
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
    shutil.rmtree(_PHASE4_TEST_DIR, ignore_errors=True)


@pytest.fixture(scope="module")
def client():
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


# ============================================================
# 1. DOCKER & NGINX CONFIGURATION VALIDATION
# ============================================================

class TestDockerAndNginxHardening:

    def test_01_backend_dockerfile_non_root_and_healthcheck(self):
        dockerfile = (PROJECT_ROOT / "backend" / "Dockerfile").read_text(encoding="utf-8")
        assert "USER codeguard" in dockerfile
        assert "HEALTHCHECK" in dockerfile
        assert "GROQ_API_KEY=" not in dockerfile
        assert "JWT_SECRET_KEY=" not in dockerfile

    def test_02_frontend_dockerfile_multistage_and_healthcheck(self):
        dockerfile = (PROJECT_ROOT / "frontend" / "Dockerfile").read_text(encoding="utf-8")
        assert "AS build" in dockerfile
        assert "nginx:1.27-alpine" in dockerfile
        assert "HEALTHCHECK" in dockerfile

    def test_03_dockerignore_excludes_secrets_and_data(self):
        dockerignore = (PROJECT_ROOT / ".dockerignore").read_text(encoding="utf-8")
        for entry in (".env", ".git/", "venv/", "node_modules/", "data/", "*.db"):
            assert entry in dockerignore

    def test_04_nginx_reverse_proxy_security_controls(self):
        nginx_conf = (PROJECT_ROOT / "nginx" / "nginx.conf").read_text(encoding="utf-8")
        assert "server_tokens off;" in nginx_conf
        assert "client_max_body_size 3m;" in nginx_conf
        assert "proxy_set_header X-Forwarded-Proto $scheme;" in nginx_conf
        assert "proxy_set_header X-Real-IP $remote_addr;" in nginx_conf
        assert "proxy_no_cache 1;" in nginx_conf
        assert "ssl_protocols" in nginx_conf

    def test_05_docker_compose_hardened_services(self):
        compose = (PROJECT_ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        assert "no-new-privileges:true" in compose
        assert "redis:7-alpine" in compose
        assert "env_file:" in compose


# ============================================================
# 2. DISTRIBUTED RATE LIMITER (REDIS + IN-MEMORY FALLBACK)
# ============================================================

class TestDistributedRateLimiter:

    def test_01_redis_rate_limiter_enforces_limits_via_pipeline(self):
        mock_redis = MagicMock()
        mock_pipe = MagicMock()
        mock_redis.pipeline.return_value = mock_pipe
        # Simulate 0 existing requests, then 2 existing requests (at max=2)
        mock_pipe.execute.side_effect = [
            [0, 0], None,   # 1st request: check=0, zadd
            [0, 1], None,   # 2nd request: check=1, zadd
            [0, 2],         # 3rd request: check=2 -> blocked
        ]
        mock_redis.zrange.return_value = [("member1", 1000.0)]

        limiter = security.SlidingWindowRateLimiter(redis_client=mock_redis)
        assert limiter.check_rate_limit("ip:1.2.3.4:login", max_requests=2, window_seconds=60)[0] is True
        assert limiter.check_rate_limit("ip:1.2.3.4:login", max_requests=2, window_seconds=60)[0] is True
        allowed, retry_after = limiter.check_rate_limit("ip:1.2.3.4:login", max_requests=2, window_seconds=60)
        assert allowed is False
        assert retry_after >= 1

    def test_02_redis_failure_falls_back_gracefully_to_in_memory(self):
        broken_redis = MagicMock()
        broken_redis.pipeline.side_effect = ConnectionError("Redis connection refused")

        limiter = security.SlidingWindowRateLimiter(redis_client=broken_redis)
        assert limiter.check_rate_limit("ip:9.9.9.9:test", max_requests=2, window_seconds=60)[0] is True
        assert limiter.check_rate_limit("ip:9.9.9.9:test", max_requests=2, window_seconds=60)[0] is True
        allowed, _ = limiter.check_rate_limit("ip:9.9.9.9:test", max_requests=2, window_seconds=60)
        assert allowed is False


# ============================================================
# 3. CACHING HEADERS
# ============================================================

class TestCachingSecurity:

    def test_01_sensitive_endpoints_never_cached_publicly(self, client):
        reg = client.post(
            "/auth/register",
            json={"email": "cache_test@test.com", "password": "ValidPassword123!"},
        )
        assert "no-store" in reg.headers.get("Cache-Control", "")
        assert "private" in reg.headers.get("Cache-Control", "")
        assert reg.headers.get("Pragma") == "no-cache"

        token = reg.json()["access_token"]
        client.cookies.clear()

        proj_res = client.get("/projects", headers={"Authorization": f"Bearer {token}"})
        assert proj_res.status_code == 200
        assert "no-store" in proj_res.headers.get("Cache-Control", "")
        assert "private" in proj_res.headers.get("Cache-Control", "")


# ============================================================
# 4. GROQ AI CIRCUIT BREAKER
# ============================================================

class TestGroqCircuitBreaker:

    def test_01_circuit_breaker_opens_and_recovers(self):
        cb = GroqCircuitBreaker(failure_threshold=3, recovery_timeout=0.05)
        assert cb.state == "CLOSED"
        assert cb.allow_request() is True

        cb.record_failure()
        cb.record_failure()
        assert cb.state == "CLOSED"
        cb.record_failure()
        assert cb.state == "OPEN"
        assert cb.allow_request() is False

        import time
        time.sleep(0.06)
        assert cb.state == "HALF_OPEN"
        assert cb.allow_request() is True
        cb.record_success()
        assert cb.state == "CLOSED"

    def test_02_refactor_code_fails_fast_when_circuit_open_and_masks_errors(self):
        cb = get_groq_circuit_breaker()
        cb.reset()
        try:
            with patch("src.refactoring.llm_service.call_groq_api", side_effect=ConnectionError("https://internal-proxy:secret")) as mock_call:
                for _ in range(3):
                    res = refactor_code("def f():\n    return 1\n", "Python", api_key="gsk_test_key")
                    assert res["fallback_used"] is True
                    assert "internal-proxy" not in res["message"]
                    assert "gsk_test_key" not in res["message"]

                assert mock_call.call_count == 3
                assert cb.state == "OPEN"

                # 4th call must fail fast without calling call_groq_api
                res_fast = refactor_code("def f():\n    return 1\n", "Python", api_key="gsk_test_key")
                assert res_fast["fallback_used"] is True
                assert "circuit breaker open" in res_fast["message"].lower()
                assert mock_call.call_count == 3
        finally:
            cb.reset()


# ============================================================
# 5. CI/CD & PRODUCTION ENVIRONMENT VALIDATION
# ============================================================

class TestCICDAndEnvironmentConfig:

    def test_01_ci_workflow_present_with_security_checks(self):
        ci_file = PROJECT_ROOT / ".github" / "workflows" / "ci-security.yml"
        assert ci_file.is_file()
        content = ci_file.read_text(encoding="utf-8")
        assert "pytest tests" in content
        assert "npm run build" in content
        assert "pip-audit" in content
        assert "gitleaks" in content

    def test_02_production_settings_validate_weak_secrets_without_printing_values(self):
        prod = Settings(
            ENVIRONMENT="production",
            JWT_SECRET_KEY="short_secret",
            ALLOWED_HOSTS=["*"],
        )
        # Production auto-enforces COOKIE_SECURE=True when not overridden by env
        assert prod.COOKIE_SECURE is True
        # Simulate explicit insecure override
        prod.COOKIE_SECURE = False
        warnings = validate_production_settings(prod)
        joined = "\n".join(warnings)
        assert "JWT_SECRET_KEY" in joined
        assert "ALLOWED_HOSTS" in joined
        assert "COOKIE_SECURE" in joined
        assert "short_secret" not in joined
