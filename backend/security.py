"""
CodeGuard AI - Security Services & Middleware (Phase 1 Remediation)
Implements:
1. HTTP Security Headers Middleware (OWASP recommended)
2. Thread-Safe Sliding Window Rate Limiter (Denial of Service & Wallet protection)
3. Safe Error Masking & Reference ID Generator (Information disclosure protection)
4. Strict Filename & Path Traversal Validation (File upload security)
"""

import logging
import os
import re
import threading
import time
import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

import bcrypt
import jwt
from fastapi import HTTPException, Request, status, Depends
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from backend.config import get_settings

# Setup dedicated security logger
logger = logging.getLogger("codeguard.security")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [CodeGuard Security] %(message)s"
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)


# ============================================================
# 1. HTTP SECURITY HEADERS MIDDLEWARE
# ============================================================

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Appends OWASP-recommended security headers to all HTTP responses.
    Configured to ensure full compatibility with Vite, React, and local development.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        settings = get_settings()
        response: Response = await call_next(request)

        # Prevent MIME type sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"

        # Prevent clickjacking / framing
        response.headers["X-Frame-Options"] = "DENY"

        # Control referrer information sent in requests
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Restrict powerful browser features
        response.headers["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=(), payment=(), usb=()"
        )

        # Content Security Policy (compatible with React, Vite dev HMR, inline styles/SVGs)
        if settings.ENVIRONMENT == "production":
            connect_src = "'self'"
        else:
            connect_src = "'self' http://localhost:* http://127.0.0.1:* ws://localhost:* ws://127.0.0.1:*"

        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob:; "
            "font-src 'self' data:; "
            f"connect-src {connect_src}; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "form-action 'self'; "
            "frame-ancestors 'none';"
        )

        # Strict Transport Security (HSTS) - emit ONLY in production over HTTPS
        is_https = (
            request.url.scheme == "https"
            or request.headers.get("x-forwarded-proto") == "https"
        )
        if settings.ENVIRONMENT == "production" and is_https:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

        # Cache-Control: never cache authentication or user-specific API responses publicly
        is_sensitive_path = request.url.path.startswith((
            "/auth", "/projects", "/history", "/recommendations",
            "/analyze", "/refactor", "/verify",
        ))
        has_auth_creds = bool(
            request.headers.get("authorization")
            or settings.REFRESH_COOKIE_NAME in request.cookies
            or settings.COOKIE_NAME in request.cookies
        )
        if is_sensitive_path or has_auth_creds:
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
            response.headers["Pragma"] = "no-cache"
        elif request.url.path in ("/", "/health"):
            response.headers.setdefault("Cache-Control", "no-cache")

        return response


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """
    Enforces maximum request body size limits globally before route handlers execute.
    Protects against oversized JSON payloads and memory exhaustion attacks.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        settings = get_settings()
        is_upload = request.url.path.startswith("/analyze")
        max_bytes = settings.MAX_REQUEST_BODY_BYTES if is_upload else settings.MAX_JSON_BODY_BYTES

        content_length_hdr = request.headers.get("content-length")
        if content_length_hdr is not None:
            try:
                content_length = int(content_length_hdr)
                if content_length < 0:
                    return Response(
                        content='{"detail":"Invalid Content-Length header."}',
                        status_code=status.HTTP_400_BAD_REQUEST,
                        media_type="application/json",
                    )
            except ValueError:
                return Response(
                    content='{"detail":"Malformed Content-Length header."}',
                    status_code=status.HTTP_400_BAD_REQUEST,
                    media_type="application/json",
                )

            if content_length > max_bytes:
                return Response(
                    content=f'{{"detail":"Request payload exceeds maximum allowed size ({max_bytes} bytes)."}}',
                    status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                    media_type="application/json",
                )

        return await call_next(request)


# ============================================================
# 2. SLIDING WINDOW RATE LIMITER
# ============================================================

class SlidingWindowRateLimiter:
    """
    Thread-safe sliding window rate limiter with optional Redis distributed backend
    for multi-worker deployments and automatic in-memory fallback.
    """

    def __init__(self, redis_client: Optional[Any] = None):
        self._history: Dict[str, List[float]] = defaultdict(list)
        self._lock = threading.Lock()
        self._redis_client = redis_client
        self._redis_initialized = redis_client is not None

    def _get_redis(self) -> Optional[Any]:
        if self._redis_initialized:
            return self._redis_client
        self._redis_initialized = True
        settings = get_settings()
        redis_url = getattr(settings, "REDIS_URL", "").strip()
        if not redis_url:
            return None
        try:
            import redis  # Optional dependency for multi-worker distributed rate limiting
            self._redis_client = redis.Redis.from_url(redis_url, socket_connect_timeout=1, socket_timeout=1)
            self._redis_client.ping()
            logger.info("Distributed Redis rate limiter connected.")
        except Exception as exc:
            logger.warning(f"Redis rate limiter unavailable ({type(exc).__name__}); using in-memory fallback.")
            self._redis_client = None
        return self._redis_client

    def check_rate_limit(
        self,
        identifier: str,
        max_requests: int,
        window_seconds: int = 60
    ) -> Tuple[bool, int]:
        """
        Check if request is permitted under rate limit.
        Uses Redis sorted-set sliding window if configured, otherwise in-memory fallback.
        Returns: (is_allowed: bool, retry_after_seconds: int)
        """
        r = self._get_redis()
        if r is not None:
            try:
                now = time.time()
                cutoff = now - window_seconds
                redis_key = f"codeguard:rl:{identifier}"
                pipe = r.pipeline()
                pipe.zremrangebyscore(redis_key, 0, cutoff)
                pipe.zcard(redis_key)
                _, current_count = pipe.execute()
                if int(current_count) >= max_requests:
                    oldest = r.zrange(redis_key, 0, 0, withscores=True)
                    oldest_ts = oldest[0][1] if oldest else now
                    retry_after = max(1, int(oldest_ts + window_seconds - now))
                    return False, retry_after
                member = f"{now}:{uuid.uuid4().hex[:8]}"
                pipe2 = r.pipeline()
                pipe2.zadd(redis_key, {member: now})
                pipe2.expire(redis_key, window_seconds + 5)
                pipe2.execute()
                return True, 0
            except Exception as exc:
                logger.warning(f"Redis rate-limit error ({type(exc).__name__}); falling back to in-memory limiter.")

        now = time.time()
        cutoff = now - window_seconds

        with self._lock:
            timestamps = self._history[identifier]
            valid_timestamps = [t for t in timestamps if t > cutoff]

            if len(valid_timestamps) >= max_requests:
                oldest_in_window = valid_timestamps[0]
                retry_after = max(1, int(oldest_in_window + window_seconds - now))
                self._history[identifier] = valid_timestamps
                return False, retry_after

            valid_timestamps.append(now)
            self._history[identifier] = valid_timestamps
            return True, 0

    def reset(self, identifier: Optional[str] = None):
        """Reset rate limit history for a key or completely."""
        with self._lock:
            if identifier:
                self._history.pop(identifier, None)
            else:
                self._history.clear()


# Global rate limiter instance
_global_limiter = SlidingWindowRateLimiter()


def get_rate_limiter() -> SlidingWindowRateLimiter:
    return _global_limiter


def _extract_user_id_for_rate_limit(request: Request, settings: Any) -> Optional[str]:
    """Best-effort extraction of authenticated user ID for per-user rate limiting without raising."""
    token: Optional[str] = None
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1].strip()
    elif settings.COOKIE_NAME in request.cookies:
        token = request.cookies.get(settings.COOKIE_NAME)

    if not token:
        return None
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload.get("sub")
    except Exception:
        return None


def rate_limit(endpoint_name: str, max_requests: int, window_seconds: int = 60):
    """
    FastAPI dependency factory enforcing both per-IP and per-user rate limits per endpoint.
    Returns HTTP 429 with Retry-After header if either limit is exceeded.
    """
    async def dependency(request: Request):
        settings = get_settings()

        if not settings.ENABLE_RATE_LIMIT:
            return

        # Resolve client identifier (only trust X-Forwarded-For from configured trusted proxies)
        direct_ip = request.client.host if request.client else "127.0.0.1"
        client_ip = direct_ip
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded and direct_ip in getattr(settings, "TRUSTED_PROXIES", ["127.0.0.1", "::1", "testclient"]):
            client_ip = forwarded.split(",")[0].strip()

        # In testing mode (via TestClient), bypass unless RATE_LIMIT_TESTING is explicitly enabled
        if direct_ip == "testclient" and not settings.RATE_LIMIT_TESTING:
            return

        # 1. Per-IP check
        ip_key = f"ip:{client_ip}:{endpoint_name}"
        allowed_ip, retry_after_ip = _global_limiter.check_rate_limit(
            identifier=ip_key,
            max_requests=max_requests,
            window_seconds=window_seconds
        )
        if not allowed_ip:
            logger.warning(
                f"Rate limit exceeded (IP): client={client_ip} endpoint={endpoint_name} retry_after={retry_after_ip}s"
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Too many requests to /{endpoint_name}. Please retry after {retry_after_ip} seconds.",
                headers={"Retry-After": str(retry_after_ip)}
            )

        # 2. Per-user check (when authenticated)
        user_id = _extract_user_id_for_rate_limit(request, settings)
        if user_id:
            user_key = f"user:{user_id}:{endpoint_name}"
            allowed_user, retry_after_user = _global_limiter.check_rate_limit(
                identifier=user_key,
                max_requests=max_requests,
                window_seconds=window_seconds
            )
            if not allowed_user:
                logger.warning(
                    f"Rate limit exceeded (User): user={user_id} endpoint={endpoint_name} retry_after={retry_after_user}s"
                )
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"User rate limit exceeded for /{endpoint_name}. Please retry after {retry_after_user} seconds.",
                    headers={"Retry-After": str(retry_after_user)}
                )

    return dependency


# ============================================================
# 3. SAFE ERROR HANDLING & REFERENCE ID GENERATOR
# ============================================================

def generate_reference_id() -> str:
    """Generates an 8-character unique alphanumeric error reference ID."""
    return uuid.uuid4().hex[:8]


def log_and_mask_exception(
    exc: Exception,
    context_message: str,
    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
) -> HTTPException:
    """
    Logs full exception and traceback internally with a reference ID.
    Returns a sanitized HTTPException that never discloses internal paths or stack traces.
    """
    ref_id = generate_reference_id()
    logger.error(
        f"INTERNAL ERROR [Ref ID: {ref_id}] while {context_message}: {exc}",
        exc_info=True
    )
    safe_detail = f"{context_message}. Reference ID: {ref_id}"
    return HTTPException(status_code=status_code, detail=safe_detail)


# ============================================================
# 4. FILENAME & PATH TRAVERSAL SANITIZATION
# ============================================================

def validate_and_sanitize_filename(
    raw_filename: Optional[str],
    allowed_extensions: Set[str]
) -> str:
    """
    Validates and sanitizes uploaded filenames:
    - Rejects empty, null, or oversized names (> 255 chars)
    - Rejects path traversal sequences (.. / \\ \0)
    - Rejects unsupported extensions
    - Returns clean basename
    """
    if not raw_filename or not raw_filename.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename cannot be empty."
        )

    clean_raw = raw_filename.strip()

    # Reject null bytes and control characters
    if "\x00" in clean_raw or any(ord(c) < 32 for c in clean_raw):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename contains invalid or malicious characters."
        )

    # Length check
    if len(clean_raw) > 255:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename exceeds maximum allowed length of 255 characters."
        )

    # Path traversal detection
    if ".." in clean_raw or "/" in clean_raw or "\\" in clean_raw:
        # Check if basename eliminates traversal or if it was an active traversal attempt
        base = Path(clean_raw).name
        if ".." in base or not base:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Path traversal detected in filename."
            )
        clean_raw = base

    # Extension validation
    ext = Path(clean_raw).suffix.lower()
    if not ext or ext not in allowed_extensions:
        allowed_list = ", ".join(sorted(allowed_extensions))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'. Allowed extensions: {allowed_list}"
        )

    # Sanitize characters to standard safe set
    sanitized = re.sub(r"[^a-zA-Z0-9_.-]", "_", clean_raw)
    if not sanitized or sanitized.startswith("."):
        sanitized = f"upload_{uuid.uuid4().hex[:6]}{ext}"

    return sanitized


_BINARY_MAGIC_SIGNATURES = (
    b"MZ",                  # Windows PE / EXE / DLL
    b"\x7fELF",             # Linux ELF executable
    b"PK\x03\x04",          # ZIP / JAR / DOCX archive
    b"%PDF",                # PDF document
    b"\x89PNG\r\n\x1a\n",   # PNG image
    b"\xff\xd8\xff",        # JPEG image
    b"GIF87a",              # GIF image
    b"GIF89a",              # GIF image
)


def validate_source_file_content(content_bytes: bytes) -> str:
    """
    Validates that uploaded file content is genuine text source code rather than
    a disguised binary executable, archive, or image.
    Returns decoded UTF-8 text or raises HTTP 400.
    """
    if not content_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file cannot be empty."
        )

    if b"\x00" in content_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Binary content detected: null bytes are not permitted in source code uploads."
        )

    for sig in _BINARY_MAGIC_SIGNATURES:
        if content_bytes.startswith(sig):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid file content: binary or archive files are not permitted."
            )

    try:
        return content_bytes.decode("utf-8")
    except UnicodeDecodeError:
        # Reject arbitrary binary blobs that fail UTF-8 decoding
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file encoding: uploaded source code must be valid UTF-8 text."
        )


# ============================================================
# 5. PASSWORD HASHING, JWT AUTHENTICATION & ACCESS CONTROL
# ============================================================

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")


def validate_email_format(raw_email: Optional[str]) -> str:
    """Validates and normalizes user email."""
    if not raw_email or not raw_email.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email address is required."
        )
    email = raw_email.strip().lower()
    if len(email) > 254 or not EMAIL_REGEX.match(email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid email address format."
        )
    return email


def validate_password_strength(password: Optional[str]) -> None:
    """Enforces minimum secure password criteria."""
    if not password or len(password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 8 characters long."
        )
    if len(password) > 128:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must not exceed 128 characters."
        )
    if not any(c.isalpha() for c in password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one letter."
        )
    if not any(c.isdigit() for c in password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one number."
        )


def hash_password(plain_password: str) -> str:
    """Hash password using maintained bcrypt with automatic salt."""
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify plain password against bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8")
        )
    except Exception:
        return False


def create_access_token(
    user_id: str,
    email: str,
    role: str = "USER",
    expires_delta: Optional[timedelta] = None
) -> str:
    """Generate short-lived signed JWT access token held only in client memory."""
    settings = get_settings()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        exp_minutes = getattr(settings, "JWT_ACCESS_EXPIRATION_MINUTES", settings.JWT_EXPIRATION_MINUTES)
        expire = datetime.now(timezone.utc) + timedelta(minutes=exp_minutes)

    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "type": "access",
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "jti": uuid.uuid4().hex
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(
    user_id: str,
    email: str,
    role: str = "USER",
    expires_delta: Optional[timedelta] = None
) -> str:
    """Generate long-lived signed JWT refresh token stored strictly in HttpOnly cookie."""
    settings = get_settings()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(days=settings.JWT_REFRESH_EXPIRATION_DAYS)

    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "type": "refresh",
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "jti": uuid.uuid4().hex
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> Dict[str, Any]:
    """Validate and decode JWT access token. Rejects refresh tokens."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        if payload.get("type") == "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh tokens cannot be used as access tokens.",
                headers={"WWW-Authenticate": "Bearer"}
            )
        from backend import database as db
        if db.is_token_revoked(payload.get("jti")):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication token has been revoked. Please log in again.",
                headers={"WWW-Authenticate": "Bearer"}
            )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"}
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
            headers={"WWW-Authenticate": "Bearer"}
        )


def decode_refresh_token(token: str) -> Dict[str, Any]:
    """Validate and decode JWT refresh token. Requires type == 'refresh'."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type: expected refresh token.",
            )
        from backend import database as db
        if db.is_token_revoked(payload.get("jti")):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token has been revoked. Please log in again.",
            )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired. Please log in again.",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token.",
        )


async def get_current_user(request: Request) -> Dict[str, Any]:
    """
    FastAPI dependency: Resolves authenticated user identity from:
    1. Authorization: Bearer <token> header
    2. Secure HttpOnly cookie fallback
    Verifies user existence and active status in database.
    """
    settings = get_settings()
    token: Optional[str] = None

    is_cookie_auth = False
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1].strip()

    if not token:
        token = request.cookies.get(settings.COOKIE_NAME)
        if token:
            is_cookie_auth = True

    if not token:
        if settings.REQUIRE_AUTH:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required. Please log in.",
                headers={"WWW-Authenticate": "Bearer"}
            )
        return {
            "id": None,
            "email": "anonymous@codeguard.local",
            "role": "ANONYMOUS",
            "is_active": 1,
        }

    # CSRF Defense: When authenticated via ambient cookie on state-changing methods,
    # enforce that the Origin / Referer matches trusted origins or a custom header is present.
    if is_cookie_auth and request.method in ("POST", "PUT", "PATCH", "DELETE"):
        origin = request.headers.get("origin") or ""
        referer = request.headers.get("referer") or ""
        has_custom_header = bool(
            request.headers.get("x-requested-with")
            or request.headers.get("x-csrf-token")
        )
        origin_allowed = False
        if origin:
            origin_allowed = origin in settings.ALLOWED_ORIGINS or (
                settings.ENVIRONMENT != "production"
                and bool(re.match(r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$", origin))
            )
        elif referer:
            origin_allowed = any(referer.startswith(allowed) for allowed in settings.ALLOWED_ORIGINS) or (
                settings.ENVIRONMENT != "production"
                and bool(re.match(r"^https?://(localhost|127\.0\.0\.1)(:\d+)?", referer))
            )
        # Allow requests with no Origin/Referer in local tests if not explicitly forbidden
        elif not origin and not referer:
            origin_allowed = True

        if not origin_allowed and not has_custom_header:
            logger.warning(f"CSRF protection triggered: blocked state-changing {request.method} from untrusted origin '{origin}'")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF validation failed: cross-origin state-changing request blocked."
            )

    payload = decode_access_token(token)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    from backend import database as db
    user = db.get_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account no longer exists or session has been revoked.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if not user.get("is_active", 1):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account has been deactivated."
        )

    # Return safe user dictionary without password hash
    safe_user = dict(user)
    safe_user.pop("password_hash", None)
    return safe_user


async def require_admin(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """FastAPI dependency: Requires authenticated user to have ADMIN role."""
    if current_user.get("role") != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrative privileges required to perform this action."
        )
    return current_user

