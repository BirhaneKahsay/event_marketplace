"""Authentication: register, login, refresh, logout, me.

Refresh-token flow (rotation + reuse detection):
  1. Login issues an access token (JSON body) and a refresh token (httpOnly,
     Secure, SameSite=Strict cookie) belonging to a fresh `family_id`.
  2. /refresh reads the cookie, looks up its hash, and requires the row to
     be un-revoked and unexpired. On success it revokes that row and
     issues a brand-new refresh token in the SAME family.
  3. If a REVOKED token is ever presented again, that's a signal that the
     token was copied — the entire family is revoked, forcing full
     re-login on every device using it.
"""
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.deps import get_current_user
from app.core.rate_limit import login_rate_limiter, refresh_rate_limiter, register_rate_limiter
from app.core.security import create_access_token, generate_refresh_token, hash_password, hash_refresh_token, verify_password
from app.database import get_db
from app.models.refresh_token import RefreshToken
from app.models.tenant_staff import TenantStaff
from app.models.user import User
from app.schemas.auth import AccessTokenResponse, LoginRequest, MePayload, RegisterRequest, StaffMembershipPublic, UserPublic

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()

REFRESH_COOKIE_NAME = "refresh_token"
REFRESH_TOKEN_TTL_DAYS = 7


def _set_refresh_cookie(response: Response, raw_token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=raw_token,
        httponly=True,
        secure=True,
        samesite="strict",
        max_age=REFRESH_TOKEN_TTL_DAYS * 24 * 3600,
        path="/api/v1/auth",
    )


def _issue_token_pair(db: Session, response: Response, user: User, *, family_id: uuid.UUID | None = None) -> AccessTokenResponse:
    access_token = create_access_token(subject=user.id)

    raw_refresh, hashed_refresh = generate_refresh_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hashed_refresh,
            family_id=family_id or uuid.uuid4(),
            expires_at=datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_TTL_DAYS),
        )
    )
    db.commit()
    _set_refresh_cookie(response, raw_refresh)

    return AccessTokenResponse(
        access_token=access_token,
        expires_in_seconds=settings.access_token_expire_minutes * 60,
    )


@router.post("/register", response_model=AccessTokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    register_rate_limiter.check_request(request, extra_key=payload.email)

    existing = db.execute(select(User).where(User.email == payload.email)).scalar_one_or_none()
    if existing is not None:
        # Same error whether the email exists or the password is "wrong"
        # would be ideal, but registration conventionally confirms
        # uniqueness; we still avoid leaking anything beyond that.
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")

    user = User(
        name=payload.name,
        email=payload.email,
        phone=payload.phone,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return _issue_token_pair(db, response, user)


@router.post("/login", response_model=AccessTokenResponse)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    # Checked BEFORE touching the DB so a lockout doesn't cost a query,
    # and so timing differences between "no such user" and "bad password"
    # are minimized.
    login_rate_limiter.check_request(request, extra_key=payload.email)

    user = db.execute(select(User).where(User.email == payload.email)).scalar_one_or_none()

    # Constant-shape failure: run verify_password against a dummy hash
    # when the user doesn't exist, so response timing doesn't reveal
    # account existence.
    dummy_hash = "$2b$12$CwTycUXWue0Thq9StjUM0uJ8i8h9E5MTz6QU5s3vXwK5Q1z3mJ8ke"
    password_ok = verify_password(payload.password, user.hashed_password if user else dummy_hash)

    if user is None or not password_ok:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    login_rate_limiter.reset(payload.email)
    return _issue_token_pair(db, response, user)


@router.post("/refresh", response_model=AccessTokenResponse)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    refresh_rate_limiter.check_request(request)

    raw_token = request.cookies.get(REFRESH_COOKIE_NAME)
    if not raw_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing refresh token")

    token_hash = hash_refresh_token(raw_token)
    record = db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_hash)).scalar_one_or_none()

    if record is None or record.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token invalid or expired")

    if record.revoked:
        # Reuse of a revoked token = suspected theft. Nuke the whole family.
        db.execute(
            RefreshToken.__table__.update()
            .where(RefreshToken.family_id == record.family_id)
            .values(revoked=True)
        )
        db.commit()
        response.delete_cookie(REFRESH_COOKIE_NAME, path="/api/v1/auth")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session revoked, please log in again")

    record.revoked = True
    user = db.execute(select(User).where(User.id == record.user_id)).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    db.commit()
    return _issue_token_pair(db, response, user, family_id=record.family_id)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    raw_token = request.cookies.get(REFRESH_COOKIE_NAME)
    if raw_token:
        token_hash = hash_refresh_token(raw_token)
        db.execute(
            RefreshToken.__table__.update().where(RefreshToken.token_hash == token_hash).values(revoked=True)
        )
        db.commit()
    response.delete_cookie(REFRESH_COOKIE_NAME, path="/api/v1/auth")
    return None


@router.get("/me", response_model=MePayload)
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    memberships = db.execute(
        select(TenantStaff).where(TenantStaff.user_id == user.id).join(TenantStaff.tenant)
    ).scalars().all()

    return MePayload(
        user=UserPublic.model_validate(user),
        staff_memberships=[
            StaffMembershipPublic(
                tenant_id=m.tenant_id,
                organization_name=m.tenant.organization_name,
                staff_role=m.staff_role,
            )
            for m in memberships
        ],
    )
