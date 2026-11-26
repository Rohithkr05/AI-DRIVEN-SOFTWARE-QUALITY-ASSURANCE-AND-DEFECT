"""
CodeGuard AI - Centralized Application Configuration (Phase 1 Remediation)
Provides validated, environment-aware configuration using Pydantic.
"""

import os
import sys
import json
import logging
from functools import lru_cache
from pathlib import Path
from typing import Any, List, Optional, Set
from pydantic import BaseModel, Field, model_validator

# Setup logger for configuration
logger = logging.getLogger("codeguard.config")

# Project root resolution
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load_env_file() -> None:
    """
    Lightweight .env loader without third-party dependencies.
    Loads key=value pairs into os.environ if not already present.
    """
    candidates = [
        PROJECT_ROOT / ".env",
        Path.cwd() / ".env",
        PROJECT_ROOT.parent / ".env",
    ]
    for env_path in candidates:
        if env_path.is_file():
            try:
                for line in env_path.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    k = k.strip()
                    v = v.strip().strip("'\"")
                    if k and k not in os.environ:
                        os.environ[k] = v
                break
            except Exception as e:
                logger.warning(f"Failed to read .env file at {env_path}: {e}")


# Pre-load environment variables from .env
load_env_file()


class Settings(BaseModel):
    """Application settings schema with validation and defaults."""

    # Environment
    ENVIRONMENT: str = Field(
        default_factory=lambda: os.getenv("ENVIRONMENT", "development").lower()
    )
    DEBUG: bool = Field(default=True)

    # Allowed Origins for CORS (wildcard '*' is never permitted with credentials)
    ALLOWED_ORIGINS: List[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5174",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]
    )

    # Trusted Host Headers (Host header injection protection)
    ALLOWED_HOSTS: List[str] = Field(
        default_factory=lambda: [
            "localhost",
            "127.0.0.1",
            "testserver",
        ]
    )

    # Trusted Reverse Proxies (only these direct peers may supply X-Forwarded-For)
    TRUSTED_PROXIES: List[str] = Field(
        default_factory=lambda: [
            "127.0.0.1",
            "::1",
            "testclient",
        ]
    )

    # Request & Upload Security
    MAX_REQUEST_BODY_BYTES: int = Field(default=3 * 1024 * 1024)  # 3 MB global body limit (2 MB upload + overhead)
    MAX_JSON_BODY_BYTES: int = Field(default=2 * 1024 * 1024)     # 2 MB JSON payload limit (supports /verify dual-code payloads)
    MAX_UPLOAD_SIZE_BYTES: int = Field(default=2 * 1024 * 1024)   # 2 MB limit
    UPLOAD_CHUNK_SIZE_BYTES: int = Field(default=64 * 1024)       # 64 KB chunk size
    ALLOWED_EXTENSIONS: Set[str] = Field(
        default_factory=lambda: {
            ".py", ".java", ".c", ".cpp", ".cc", ".cxx",
            ".js", ".jsx", ".mjs", ".cjs",
            ".html", ".htm", ".css"
        }
    )

    # API Documentation (Swagger / ReDoc / OpenAPI)
    ENABLE_DOCS: bool = Field(default=True)

    # Rate Limiting
    ENABLE_RATE_LIMIT: bool = Field(default=True)
    RATE_LIMIT_TESTING: bool = Field(default=False)
    RATE_LIMIT_REFACTOR_PER_MIN: int = Field(default=15)
    RATE_LIMIT_ANALYZE_PER_MIN: int = Field(default=30)
    RATE_LIMIT_VERIFY_PER_MIN: int = Field(default=30)
    RATE_LIMIT_LOGIN_PER_MIN: int = Field(default=10)
    RATE_LIMIT_REGISTER_PER_MIN: int = Field(default=5)
    RATE_LIMIT_REFRESH_PER_MIN: int = Field(default=30)
    RATE_LIMIT_GENERAL_PER_MIN: int = Field(default=120)
    RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60)
    REDIS_URL: str = Field(default_factory=lambda: os.getenv("REDIS_URL", ""))

    # Groq AI Service
    GROQ_API_KEY: str = Field(default_factory=lambda: os.getenv("GROQ_API_KEY", ""))
    GROQ_MODEL: str = Field(default_factory=lambda: os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"))
    GROQ_TIMEOUT: float = Field(default_factory=lambda: float(os.getenv("GROQ_TIMEOUT", "60.0")))

    # Authentication & JWT Security (Phase 2 & Phase 2.2 Hardening)
    JWT_SECRET_KEY: str = Field(
        default_factory=lambda: os.getenv("JWT_SECRET_KEY", "codeguard_ai_super_secure_jwt_secret_key_2026_at_least_32_bytes_long!")
    )
    JWT_ALGORITHM: str = Field(default="HS256")
    JWT_ACCESS_EXPIRATION_MINUTES: int = Field(default=15)  # 15 minutes short-lived in-memory access token
    JWT_REFRESH_EXPIRATION_DAYS: int = Field(default=7)     # 7 days HttpOnly refresh token
    JWT_EXPIRATION_MINUTES: int = Field(default=15)         # Default token expiration
    COOKIE_NAME: str = Field(default="codeguard_token")
    REFRESH_COOKIE_NAME: str = Field(default="codeguard_refresh_token")
    COOKIE_SECURE: bool = Field(default=False)
    COOKIE_SAMESITE: str = Field(default="lax")
    INITIAL_ADMIN_SETUP_TOKEN: str = Field(
        default_factory=lambda: os.getenv("INITIAL_ADMIN_SETUP_TOKEN", "")
    )
    REQUIRE_AUTH: bool = Field(
        default_factory=lambda: os.getenv(
            "REQUIRE_AUTH",
            "true" if os.getenv("ENVIRONMENT", "development").lower() == "production" else "false",
        ).lower() in ("true", "1")
    )

    @model_validator(mode="before")
    @classmethod
    def set_production_defaults(cls, data: Any) -> Any:
        if isinstance(data, dict):
            env = data.get("ENVIRONMENT", os.getenv("ENVIRONMENT", "development")).lower()
            if env == "production":
                if "DEBUG" not in data and "DEBUG" not in os.environ:
                    data["DEBUG"] = False
                if "ENABLE_DOCS" not in data and "ENABLE_DOCS" not in os.environ:
                    data["ENABLE_DOCS"] = False
        return data

    def model_post_init(self, __context) -> None:
        """Derive dynamic defaults based on ENVIRONMENT and enforce CORS/Host safety."""
        # Load custom ALLOWED_ORIGINS from env if provided
        env_origins = os.getenv("ALLOWED_ORIGINS")
        if env_origins:
            try:
                # Support JSON array or comma-separated list
                if env_origins.strip().startswith("["):
                    self.ALLOWED_ORIGINS = json.loads(env_origins)
                else:
                    self.ALLOWED_ORIGINS = [orig.strip() for orig in env_origins.split(",") if orig.strip()]
            except Exception as e:
                logger.error(f"Failed to parse ALLOWED_ORIGINS from env: {e}")

        # Never allow wildcard '*' origin when credentials are enabled
        self.ALLOWED_ORIGINS = [orig for orig in self.ALLOWED_ORIGINS if orig != "*"]

        # Load custom ALLOWED_HOSTS from env if provided
        env_hosts = os.getenv("ALLOWED_HOSTS")
        if env_hosts:
            try:
                if env_hosts.strip().startswith("["):
                    self.ALLOWED_HOSTS = json.loads(env_hosts)
                else:
                    self.ALLOWED_HOSTS = [h.strip() for h in env_hosts.split(",") if h.strip()]
            except Exception as e:
                logger.error(f"Failed to parse ALLOWED_HOSTS from env: {e}")

        if self.ENVIRONMENT == "production" and "COOKIE_SECURE" not in os.environ:
            self.COOKIE_SECURE = True

    @property
    def docs_url(self) -> Optional[str]:
        return "/docs" if self.ENABLE_DOCS else None

    @property
    def redoc_url(self) -> Optional[str]:
        return "/redoc" if self.ENABLE_DOCS else None

    @property
    def openapi_url(self) -> Optional[str]:
        return "/openapi.json" if self.ENABLE_DOCS else None


@lru_cache()
def get_settings() -> Settings:
    """Returns singleton cached settings instance."""
    return Settings()


def validate_production_settings(settings: Optional[Settings] = None) -> List[str]:
    """
    Validates security settings for production readiness.
    Returns list of warning messages (does not crash development).
    """
    if settings is None:
        settings = get_settings()

    warnings = []
    if settings.ENVIRONMENT == "production":
        if settings.DEBUG:
            warnings.append("SECURITY WARNING: DEBUG is enabled in production environment.")
        if settings.ENABLE_DOCS:
            warnings.append("SECURITY NOTICE: Interactive API documentation is enabled in production.")
        if any("localhost" in orig or "127.0.0.1" in orig for orig in settings.ALLOWED_ORIGINS):
            warnings.append("SECURITY WARNING: Localhost origins are present in production ALLOWED_ORIGINS.")
        if not settings.GROQ_API_KEY:
            warnings.append("CONFIGURATION NOTICE: GROQ_API_KEY is not set. Refactoring service will use local fallback.")
        if "codeguard_ai_super_secure_jwt_secret_key_2026" in settings.JWT_SECRET_KEY or len(settings.JWT_SECRET_KEY) < 32:
            warnings.append("SECURITY WARNING: Weak or default JWT_SECRET_KEY in production. Set a >=32-byte secret via environment variable.")
        if not settings.COOKIE_SECURE:
            warnings.append("SECURITY WARNING: COOKIE_SECURE is disabled in production.")
        if "*" in settings.ALLOWED_HOSTS:
            warnings.append("SECURITY WARNING: Wildcard '*' is present in production ALLOWED_HOSTS.")

    return warnings
