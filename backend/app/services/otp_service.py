
import secrets
from datetime import datetime, timedelta, timezone

from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.email_otp import EmailOTP
from app.services.email_service import send_email_otp


password_hash = PasswordHash.recommended()

OTP_EXPIRY_MINUTES = 5
OTP_RESEND_COOLDOWN_SECONDS = 60
OTP_MAX_ATTEMPTS = 5


def get_utc_now():
    """Return current UTC time as a naive datetime for MySQL DATETIME."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def generate_otp() -> str:
    """Generate a secure six-digit OTP."""
    return f"{secrets.randbelow(1_000_000):06d}"


def create_and_send_email_otp(
    db: Session,
    user: User,
    purpose: str = "email_verification"
) -> None:
    """Generate, store and email an OTP."""

    now = get_utc_now()

    latest_otp = (
        db.query(EmailOTP)
        .filter(
            EmailOTP.user_id == user.user_id,
            EmailOTP.purpose == purpose,
            EmailOTP.used_at.is_(None)
        )
        .order_by(EmailOTP.created_at.desc())
        .first()
    )

    if latest_otp:
        if latest_otp.created_at:
            elapsed = (now - latest_otp.created_at).total_seconds()

            if elapsed < OTP_RESEND_COOLDOWN_SECONDS:
                raise ValueError(
                    "Please wait before requesting another OTP."
                )

        # Invalidate the previous active OTP.
        latest_otp.used_at = now

    otp = generate_otp()
    hashed_otp = password_hash.hash(otp)

    new_otp = EmailOTP(
        user_id=user.user_id,
        email=user.email,
        otp_hash=hashed_otp,
        purpose=purpose,
        attempts=0,
        expires_at=now + timedelta(minutes=OTP_EXPIRY_MINUTES)
    )

    db.add(new_otp)

    try:
        db.flush()

        if not send_email_otp(user.email, otp):
            raise RuntimeError("Email delivery could not be confirmed.")

        db.commit()

    except Exception:
        db.rollback()
        raise


def verify_email_otp(
    db: Session,
    email: str,
    otp: str,
    purpose: str = "email_verification"
) -> bool:
    """Verify an email OTP and update the user's verification status."""

    now = get_utc_now()

    user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    if not user:
        raise ValueError("Invalid email or OTP.")

    if user.email_verified:
        return True

    otp_record = (
        db.query(EmailOTP)
        .filter(
            EmailOTP.user_id == user.user_id,
            EmailOTP.email == email,
            EmailOTP.purpose == purpose,
            EmailOTP.used_at.is_(None)
        )
        .order_by(EmailOTP.created_at.desc())
        .first()
    )

    if not otp_record:
        raise ValueError("OTP not found. Please request a new OTP.")

    if otp_record.expires_at <= now:
        otp_record.used_at = now
        db.commit()
        raise ValueError("OTP has expired. Please request a new OTP.")

    if otp_record.attempts >= OTP_MAX_ATTEMPTS:
        otp_record.used_at = now
        db.commit()
        raise ValueError("Maximum OTP attempts reached. Request a new OTP.")

    if not password_hash.verify(otp, otp_record.otp_hash):
        otp_record.attempts += 1

        if otp_record.attempts >= OTP_MAX_ATTEMPTS:
            otp_record.used_at = now

        db.commit()
        raise ValueError("Incorrect OTP.")

    otp_record.used_at = now
    user.email_verified = True
    user.email_verified_at = now

    db.commit()

    return True
