
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pwdlib import PasswordHash

from app.database import get_db
from app.models.user import User
from app.models.refresh_token import RefreshToken

from app.schemas.auth import (
    LoginRequest,
    TokenResponse,
    RefreshTokenRequest
)

from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_refresh_token,
    REFRESH_TOKEN_EXPIRE_DAYS
)


router = APIRouter(prefix="/auth", tags=["Authentication"])

password_hash = PasswordHash.recommended()


# ==========================================
# LOGIN
# ==========================================

@router.post("/login", response_model=TokenResponse)
def login(
    login_data: LoginRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.email == login_data.email
    ).first()

    if not user or not password_hash.verify(
        login_data.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )

    # Check email verification
    if user.role in ["customer", "partner"] and not user.email_verified:
        raise HTTPException(
            status_code=403,
            detail="Please verify your email before logging in."
        )

    # Generate access token
    access_token = create_access_token(
        data={
            "sub": str(user.user_id),
            "role": user.role
        }
    )

    # Generate refresh token
    refresh_token = create_refresh_token()

    # Store only the hashed refresh token
    refresh_token_record = RefreshToken(
        user_id=user.user_id,
        token_hash=hash_refresh_token(refresh_token),
        expires_at=(
            datetime.now(timezone.utc).replace(tzinfo=None)
            + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
        )
    )

    db.add(refresh_token_record)
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": 1800
    }


# ==========================================
# REFRESH ACCESS TOKEN
# ==========================================

@router.post("/refresh", response_model=TokenResponse)
def refresh_access_token(
    refresh_data: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    # Hash the incoming refresh token
    token_hash = hash_refresh_token(
        refresh_data.refresh_token
    )

    current_time = datetime.now(timezone.utc).replace(
        tzinfo=None
    )

    # Find active refresh token
    stored_token = (
        db.query(RefreshToken)
        .filter(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > current_time
        )
        .with_for_update()
        .first()
    )

    if not stored_token:
        raise HTTPException(
            status_code=401,
            detail="Invalid, expired or revoked refresh token."
        )

    # Find associated user
    user = db.query(User).filter(
        User.user_id == stored_token.user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="User account not found."
        )

    # Generate new access token
    new_access_token = create_access_token(
        data={
            "sub": str(user.user_id),
            "role": user.role
        }
    )

    # Generate new refresh token
    new_refresh_token = create_refresh_token()

    # Revoke old refresh token
    stored_token.revoked_at = current_time

    # Store new refresh token hash
    new_token_record = RefreshToken(
        user_id=user.user_id,
        token_hash=hash_refresh_token(new_refresh_token),
        expires_at=(
            current_time
            + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
        )
    )

    db.add(new_token_record)
    db.commit()

    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
        "expires_in": 1800
    }

# ==========================================
# LOGOUT
# ==========================================

@router.post("/logout")
def logout(
    logout_data: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    # Hash the incoming refresh token
    token_hash = hash_refresh_token(
        logout_data.refresh_token
    )

    # Find the active refresh token
    stored_token = db.query(RefreshToken).filter(
        RefreshToken.token_hash == token_hash,
        RefreshToken.revoked_at.is_(None)
    ).first()

    if not stored_token:
        raise HTTPException(
            status_code=401,
            detail="Invalid or already revoked refresh token."
        )

    # Revoke the refresh token
    stored_token.revoked_at = (
        datetime.now(timezone.utc).replace(tzinfo=None)
    )

    db.commit()

    return {
        "message": "Logout successful."
    }