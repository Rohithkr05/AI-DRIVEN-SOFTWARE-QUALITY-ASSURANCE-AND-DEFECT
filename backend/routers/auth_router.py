"""
CodeGuard AI - Authentication & Identity Router (Phase 2)
Provides endpoints for:
- User registration (with secure password hashing & first-user bootstrap)
- User login (JWT token issuance & secure cookie management)
- User logout (session termination & cookie deletion)
- Profile retrieval (/auth/me)
- Admin user management & legacy record migration
"""

import logging
import re
import secrets
import threading
import uuid
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from backend.config import get_settings
from backend import database as db
from backend.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    get_current_user,
    hash_password,
    rate_limit,
    require_admin,
    validate_email_format,
    validate_password_strength,
    verify_password,
)

settings = get_settings()

logger = logging.getLogger("codeguard.auth")

router = APIRouter(prefix="/auth", tags=["Authentication"])

# Global thread lock ensuring atomic check-and-assign during first-user registration
_registration_lock = threading.Lock()


# ============================================================
# REQUEST & RESPONSE SCHEMAS
# ============================================================

class RegisterRequest(BaseModel):
    email: str = Field(..., description="Valid user email address")
    password: str = Field(..., description="User password (min 8 characters)")
    full_name: Optional[str] = Field(default=None, description="Optional full name or display name")
    admin_setup_token: Optional[str] = Field(default=None, description="Optional setup token to bootstrap admin account")


class LoginRequest(BaseModel):
    email: str = Field(..., description="Registered email address")
    password: str = Field(..., description="User password")


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: Optional[str] = None
    role: str
    is_active: int
    created_at: str


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class AssignLegacyRequest(BaseModel):
    target_user_id: str = Field(..., description="User ID to receive legacy unassigned records")


# ============================================================
# ENDPOINTS
# ============================================================

@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("auth_register", max_requests=settings.RATE_LIMIT_REGISTER_PER_MIN, window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS))],
)
async def register(req: RegisterRequest, response: Response) -> Dict[str, Any]:
    """
    Register a new user account with database-atomic first-admin bootstrap.
    - Validates email format and password complexity.
    - Enforces uniqueness of normalized email address.
    - Atomically grants ADMIN role to the very first registered user across all processes/connections via database constraint.
    - Subsequent public registrants are guaranteed to receive USER role.
    - Creates a default workspace project for the user.
    - Issues a signed JWT access token and sets a secure HttpOnly refresh cookie.
    """
    settings = get_settings()

    # 1. Validation
    email_clean = validate_email_format(req.email)
    validate_password_strength(req.password)

    # 2. Database-atomic registration (multi-process & multi-connection safe)
    pwd_hash = hash_password(req.password)
    try:
        with _registration_lock:
            user, is_first_admin = db.register_user_atomic(
                email=email_clean,
                password_hash=pwd_hash,
                full_name=req.full_name or "",
                admin_setup_token=req.admin_setup_token,
                server_setup_token=settings.INITIAL_ADMIN_SETUP_TOKEN,
            )
            if is_first_admin:
                logger.info(f"Database-atomic first-user bootstrap: created initial ADMIN account ({email_clean})")
            elif user.get("role") == "ADMIN":
                logger.info(f"Admin setup token verified: granted ADMIN role to {email_clean}")
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(ve),
        )

    # 3. Create default project for the new user
    try:
        db.create_project(
            project_id=str(uuid.uuid4()),
            name="Default Workspace",
            description="Initial default workspace",
            user_id=user["id"],
        )
    except Exception as e:
        logger.warning(f"Failed to auto-create default project for user {user['id']}: {e}")

    # 4. Generate short-lived access token and long-lived refresh token
    token = create_access_token(user_id=user["id"], email=user["email"], role=user["role"])
    refresh_token = create_refresh_token(user_id=user["id"], email=user["email"], role=user["role"])

    # 5. Set secure HttpOnly cookies (refresh cookie + legacy cookie)
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.JWT_REFRESH_EXPIRATION_DAYS * 86400,
        path="/",
    )
    response.set_cookie(
        key=settings.COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.JWT_EXPIRATION_MINUTES * 60,
        path="/",
    )

    safe_user = dict(user)
    safe_user.pop("password_hash", None)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": safe_user,
    }


@router.post(
    "/login",
    response_model=AuthTokenResponse,
    dependencies=[Depends(rate_limit("auth_login", max_requests=settings.RATE_LIMIT_LOGIN_PER_MIN, window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS))],
)
async def login(req: LoginRequest, response: Response) -> Dict[str, Any]:
    """
    Authenticate user with email and password.
    - Issues a short-lived signed JWT access token.
    - Sets a secure HttpOnly refresh cookie for web client protection.
    """
    settings = get_settings()

    email_clean = (req.email or "").strip().lower()
    if not email_clean or not req.password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email and password are required.",
        )

    user = db.get_user_by_email(email_clean)
    if not user or not verify_password(req.password, user.get("password_hash", "")):
        # Generic error message to prevent account enumeration
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.get("is_active", 1):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account has been deactivated. Please contact an administrator.",
        )

    token = create_access_token(user_id=user["id"], email=user["email"], role=user["role"])
    refresh_token = create_refresh_token(user_id=user["id"], email=user["email"], role=user["role"])

    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.JWT_REFRESH_EXPIRATION_DAYS * 86400,
        path="/",
    )
    response.set_cookie(
        key=settings.COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.JWT_EXPIRATION_MINUTES * 60,
        path="/",
    )

    safe_user = dict(user)
    safe_user.pop("password_hash", None)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": safe_user,
    }


@router.post(
    "/refresh",
    response_model=AuthTokenResponse,
    dependencies=[Depends(rate_limit("auth_refresh", max_requests=settings.RATE_LIMIT_REFRESH_PER_MIN, window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS))],
)
async def refresh_access_token(request: Request, response: Response) -> Dict[str, Any]:
    """
    Refresh short-lived in-memory access token using HttpOnly refresh cookie.
    Enforces CSRF origin and custom-header defense against cross-site requests.
    """
    settings = get_settings()

    # CSRF protection on refresh endpoint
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
    elif not origin and not referer:
        origin_allowed = True

    if not origin_allowed and not has_custom_header:
        logger.warning(f"CSRF protection triggered: blocked /auth/refresh from untrusted origin '{origin}'")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF validation failed: cross-origin refresh blocked."
        )

    refresh_token = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token missing. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    payload = decode_refresh_token(refresh_token)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token payload.",
            headers={"WWW-Authenticate": "Bearer"}
        )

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

    # Issue new access token and rotate refresh token
    new_access_token = create_access_token(user_id=user["id"], email=user["email"], role=user["role"])
    new_refresh_token = create_refresh_token(user_id=user["id"], email=user["email"], role=user["role"])

    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=new_refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.JWT_REFRESH_EXPIRATION_DAYS * 86400,
        path="/",
    )
    response.set_cookie(
        key=settings.COOKIE_NAME,
        value=new_access_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.JWT_EXPIRATION_MINUTES * 60,
        path="/",
    )

    safe_user = dict(user)
    safe_user.pop("password_hash", None)
    return {
        "access_token": new_access_token,
        "token_type": "bearer",
        "user": safe_user,
    }


@router.post("/logout")
async def logout(request: Request, response: Response) -> Dict[str, str]:
    """
    Log out the current user by revoking active token JTIs server-side
    and clearing both refresh and access cookies.
    """
    import jwt as pyjwt
    settings = get_settings()

    candidate_tokens = [
        request.cookies.get(settings.REFRESH_COOKIE_NAME),
        request.cookies.get(settings.COOKIE_NAME),
    ]
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        candidate_tokens.append(auth_header.split(" ", 1)[1].strip())

    for tok in candidate_tokens:
        if tok:
            try:
                payload = pyjwt.decode(tok, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
                jti = payload.get("jti")
                if jti:
                    db.revoke_token_jti(jti)
            except Exception:
                pass

    response.delete_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/",
    )
    response.delete_cookie(
        key=settings.COOKIE_NAME,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/",
    )
    return {"message": "Successfully logged out."}


@router.get("/me", response_model=Dict[str, Any])
async def get_me(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """
    Retrieve profile details for the currently authenticated user.
    """
    return {"user": current_user}


@router.get("/admin/users", response_model=List[Dict[str, Any]])
async def admin_list_users(
    limit: int = 100,
    offset: int = 0,
    _admin: Dict[str, Any] = Depends(require_admin),
) -> List[Dict[str, Any]]:
    """
    Admin-only endpoint: List all registered accounts.
    """
    return db.list_users(limit=limit, offset=offset)


@router.post("/admin/assign-legacy")
async def admin_assign_legacy(
    req: AssignLegacyRequest,
    _admin: Dict[str, Any] = Depends(require_admin),
) -> Dict[str, Any]:
    """
    Admin-only endpoint: Assign historical unowned records (user_id IS NULL)
    to a designated active user account. Existing assigned records are untouched.
    """
    target = db.get_user_by_id(req.target_user_id)
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Target user '{req.target_user_id}' does not exist.",
        )

    if not target.get("is_active", 1):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Target user '{target['email']}' is deactivated. Cannot assign legacy records to a deactivated account.",
        )

    result = db.assign_legacy_records(req.target_user_id)
    logger.info(
        f"AUDIT: Admin '{_admin.get('email')}' (id: {_admin.get('id')}) assigned unowned legacy records to user '{target.get('email')}' (id: {req.target_user_id}). Updated records: {result}"
    )
    return {
        "status": "success",
        "admin_email": _admin.get("email"),
        "assigned_to": target["email"],
        "target_user_id": req.target_user_id,
        "records_updated": result,
    }
