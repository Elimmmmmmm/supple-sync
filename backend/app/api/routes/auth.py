"""인증 라우트: signup / login / refresh / logout."""

from datetime import UTC, datetime, timedelta
from hashlib import sha256

import jwt
from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy import select

from app.core.config import settings
from app.core.deps import DbSession
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import AuthSession, User, UserProfile
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RefreshRequest,
    SignupRequest,
    SignupResponse,
    TokenPair,
    UserPublic,
)

router = APIRouter()


def _hash_refresh(token: str) -> str:
    return sha256(token.encode()).hexdigest()


@router.post(
    "/signup",
    response_model=SignupResponse,
    status_code=status.HTTP_201_CREATED,
)
def signup(payload: SignupRequest, db: DbSession) -> SignupResponse:
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "EMAIL_TAKEN", "message": "이미 가입된 이메일입니다."},
        )
    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        status="active",  # Phase 1은 이메일 확인 보류
    )
    db.add(user)
    db.flush()
    db.add(UserProfile(user_id=user.id))
    db.commit()
    return SignupResponse(
        user_id=user.id,
        email=user.email,
        requires_verification=False,  # Phase 4에서 True로 변경
    )


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, request: Request, db: DbSession) -> LoginResponse:
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "INVALID_CREDENTIALS",
                "message": "이메일 또는 비밀번호가 올바르지 않습니다.",
            },
        )
    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "USER_INACTIVE", "message": "사용 불가 계정입니다."},
        )
    access = create_access_token(user.id)
    refresh, jti = create_refresh_token(user.id)
    db.add(
        AuthSession(
            user_id=user.id,
            jti=jti,
            refresh_token_hash=_hash_refresh(refresh),
            user_agent=request.headers.get("user-agent"),
            ip_inet=request.client.host if request.client else None,
            expires_at=datetime.now(UTC)
            + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
    )
    db.commit()
    return LoginResponse(
        access_token=access,
        refresh_token=refresh,
        user=UserPublic.model_validate(user),
    )


@router.post("/refresh", response_model=TokenPair)
def refresh(payload: RefreshRequest, request: Request, db: DbSession) -> TokenPair:
    try:
        decoded = decode_token(payload.refresh_token)
    except jwt.InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_REFRESH", "message": "리프레시 토큰이 유효하지 않습니다."},
        ) from e

    if decoded.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "WRONG_TOKEN_TYPE", "message": "잘못된 토큰 종류입니다."},
        )
    jti = decoded.get("jti")
    user_id = int(decoded["sub"])

    session = db.scalar(select(AuthSession).where(AuthSession.jti == jti))
    if (
        session is None
        or session.revoked_at is not None
        or session.refresh_token_hash != _hash_refresh(payload.refresh_token)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_REFRESH", "message": "리프레시 토큰이 유효하지 않습니다."},
        )

    # rotate: 기존 세션 폐기, 새 발급
    session.revoked_at = datetime.now(UTC)
    new_access = create_access_token(user_id)
    new_refresh, new_jti = create_refresh_token(user_id)
    db.add(
        AuthSession(
            user_id=user_id,
            jti=new_jti,
            refresh_token_hash=_hash_refresh(new_refresh),
            user_agent=request.headers.get("user-agent"),
            ip_inet=request.client.host if request.client else None,
            expires_at=datetime.now(UTC)
            + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
    )
    db.commit()
    return TokenPair(access_token=new_access, refresh_token=new_refresh)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(payload: RefreshRequest, db: DbSession) -> None:
    try:
        decoded = decode_token(payload.refresh_token)
        jti = decoded.get("jti")
    except jwt.InvalidTokenError:
        return  # 어차피 못 쓰는 토큰. 조용히 성공 처리
    session = db.scalar(select(AuthSession).where(AuthSession.jti == jti))
    if session and session.revoked_at is None:
        session.revoked_at = datetime.now(UTC)
        db.commit()
