
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app.services.otp_service import create_and_send_email_otp
from pwdlib import PasswordHash

from app.database import get_db
from app.models.user import User
from app.models.partner import Partner
from app.models.notification import Notification
from app.schemas.partner import (
    PartnerRegister,
    PartnerProfileUpdate,
    PartnerProfileResponse
)
from app.schemas.auth import ChangePasswordRequest
from app.core.dependencies import get_current_user

router = APIRouter(prefix="/partners", tags=["Partners"])

password_hash = PasswordHash.recommended()


# Helper: Get the logged-in partner profile
def get_partner_profile(current_user: User, db: Session):
    if current_user.role != "partner":
        raise HTTPException(
            status_code=403,
            detail="Only partners can access this resource"
        )

    partner = db.query(Partner).filter(
        Partner.user_id == current_user.user_id
    ).first()

    if not partner:
        raise HTTPException(
            status_code=404,
            detail="Partner profile not found"
        )

    return partner


# Partner Registration

# Partner Registration
@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_partner(
    partner_data: PartnerRegister,
    db: Session = Depends(get_db)
):
    today = date.today()
    age = today.year - partner_data.date_of_birth.year

    if (
        (today.month, today.day)
        < (partner_data.date_of_birth.month,
           partner_data.date_of_birth.day)
    ):
        age -= 1

    if age < 18:
        raise HTTPException(
            status_code=400,
            detail="Partner must be at least 18 years old"
        )

    existing_user = db.query(User).filter(
        (User.email == partner_data.email) |
        (User.phone == partner_data.phone)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email or phone number already registered"
        )

    if partner_data.license_number:
        existing_license = db.query(Partner).filter(
            Partner.license_number == partner_data.license_number
        ).first()

        if existing_license:
            raise HTTPException(
                status_code=409,
                detail="Driving licence already registered"
            )

    try:
        new_user = User(
            name=partner_data.name,
            email=partner_data.email,
            phone=partner_data.phone,
            password_hash=password_hash.hash(
                partner_data.password
            ),
            role="partner",
            address=partner_data.address,
            email_verified=False
        )

        db.add(new_user)
        db.flush()

        new_partner = Partner(
            user_id=new_user.user_id,
            date_of_birth=partner_data.date_of_birth,
            current_location=partner_data.current_location,
            license_number=partner_data.license_number,
            is_verified=False,
            is_online=False,
            is_available=False,
            status="pending"
        )

        db.add(new_partner)

        # Generate and send partner email verification OTP
        create_and_send_email_otp(
            db=db,
            user=new_user
        )

        db.refresh(new_user)
        db.refresh(new_partner)

    except ValueError as error:
        db.rollback()
        raise HTTPException(
            status_code=429,
            detail=str(error)
        )

    except RuntimeError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail=(
                "Unable to send verification email. "
                "Please try again later."
            )
        )

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Email, phone or licence number already registered"
        )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to complete partner registration."
        )

    return {
        "message": (
            "Partner registered successfully. "
            "Please verify your email using the OTP sent to your inbox."
        ),
        "user_id": new_user.user_id,
        "partner_id": new_partner.partner_id,
        "name": new_user.name,
        "email": new_user.email,
        "role": new_user.role,
        "email_verified": new_user.email_verified,
        "status": new_partner.status
    }

# View Partner Profile
@router.get("/me", response_model=PartnerProfileResponse)
def view_partner_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    partner = get_partner_profile(current_user, db)

    return {
        "partner_id": partner.partner_id,
        "user_id": current_user.user_id,
        "name": current_user.name,
        "email": current_user.email,
        "phone": current_user.phone,
        "address": current_user.address,
        "date_of_birth": partner.date_of_birth,
        "current_location": partner.current_location,
        "license_number": partner.license_number,
        "is_verified": partner.is_verified,
        "is_online": partner.is_online,
        "is_available": partner.is_available,
        "status": partner.status
    }


# Update Partner Profile
@router.put("/me", response_model=PartnerProfileResponse)
def update_partner_profile(
    profile_data: PartnerProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    partner = get_partner_profile(current_user, db)

    update_data = profile_data.dict(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="Please provide at least one field to update"
        )

    for field in ("name", "phone", "current_location"):
        if field in update_data and update_data[field] is None:
            raise HTTPException(
                status_code=400,
                detail=f"{field} cannot be empty"
            )

    if (
        "phone" in update_data
        and update_data["phone"] != current_user.phone
    ):
        existing_phone = db.query(User).filter(
            User.phone == update_data["phone"],
            User.user_id != current_user.user_id
        ).first()

        if existing_phone:
            raise HTTPException(
                status_code=409,
                detail="Phone number is already registered"
            )

    try:
        if "name" in update_data:
            current_user.name = update_data["name"]

        if "phone" in update_data:
            current_user.phone = update_data["phone"]

        if "address" in update_data:
            current_user.address = update_data["address"]

        if "current_location" in update_data:
            partner.current_location = update_data["current_location"]

        db.commit()
        db.refresh(current_user)
        db.refresh(partner)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The updated information conflicts with an existing record"
        )

    return {
        "partner_id": partner.partner_id,
        "user_id": current_user.user_id,
        "name": current_user.name,
        "email": current_user.email,
        "phone": current_user.phone,
        "address": current_user.address,
        "date_of_birth": partner.date_of_birth,
        "current_location": partner.current_location,
        "license_number": partner.license_number,
        "is_verified": partner.is_verified,
        "is_online": partner.is_online,
        "is_available": partner.is_available,
        "status": partner.status
    }


# Change Partner Password
@router.put("/me/change-password")
def change_partner_password(
    password_data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "partner":
        raise HTTPException(
            status_code=403,
            detail="Only partners can change their password"
        )

    if not password_hash.verify(
        password_data.current_password,
        current_user.password_hash
    ):
        raise HTTPException(
            status_code=400,
            detail="Current password is incorrect"
        )

    if password_hash.verify(
        password_data.new_password,
        current_user.password_hash
    ):
        raise HTTPException(
            status_code=400,
            detail="New password must be different from current password"
        )

    try:
        current_user.password_hash = password_hash.hash(
            password_data.new_password
        )

        password_notification = Notification(
            user_id=current_user.user_id,
            booking_id=None,
            notification_type="password_changed",
            title="Password Changed Successfully",
            message=(
                "Your partner account password was changed successfully. "
                "If you did not make this change, please contact support."
            )
        )

        db.add(password_notification)
        db.commit()

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to change password. Please try again."
        )

    return {
        "message": "Password changed successfully",
        "notification_created": True
    }
