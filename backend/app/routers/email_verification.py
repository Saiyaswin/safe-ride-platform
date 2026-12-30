
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.email_otp import (
    VerifyEmailOTPRequest,
    ResendEmailOTPRequest
)
from app.services.otp_service import (
    create_and_send_email_otp,
    verify_email_otp
)

router = APIRouter(
    prefix="/email-otp",
    tags=["Email Verification"]
)


@router.post("/verify")
def verify_email(
    data: VerifyEmailOTPRequest,
    db: Session = Depends(get_db)
):
    try:
        verify_email_otp(
            db=db,
            email=data.email,
            otp=data.otp
        )

        return {
            "message": "Email verified successfully."
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@router.post("/resend")
def resend_email_otp(
    data: ResendEmailOTPRequest,
    db: Session = Depends(get_db)
):
    user = (
        db.query(User)
        .filter(User.email == data.email)
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="Account not found."
        )

    if user.email_verified:
        raise HTTPException(
            status_code=400,
            detail="Email is already verified."
        )

    try:
        create_and_send_email_otp(
            db=db,
            user=user
        )

        return {
            "message": "A new verification OTP has been sent."
        }

    except ValueError as error:
        raise HTTPException(
            status_code=429,
            detail=str(error)
        )

    except RuntimeError:
        raise HTTPException(
            status_code=503,
            detail="Unable to send OTP right now. Please try again later."
        )
