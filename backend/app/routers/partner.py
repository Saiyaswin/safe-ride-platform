
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from pwdlib import PasswordHash

from app.database import get_db
from app.models.user import User
from app.models.partner import Partner
from app.schemas.partner import (
    PartnerRegister,
    PartnerProfileUpdate,
    PartnerProfileResponse
)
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
@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_partner(
    partner_data: PartnerRegister,
    db: Session = Depends(get_db)
):
    # Check minimum age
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

    # Check duplicate email or phone
    existing_user = db.query(User).filter(
        (User.email == partner_data.email) |
        (User.phone == partner_data.phone)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email or phone number already registered"
        )

    # Check duplicate driving licence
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
        # Create user account
        new_user = User(
            name=partner_data.name,
            email=partner_data.email,
            phone=partner_data.phone,
            password_hash=password_hash.hash(
                partner_data.password
            ),
            role="partner",
            address=partner_data.address
        )

        db.add(new_user)
        db.flush()

        # Create partner profile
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
        db.commit()

        db.refresh(new_user)
        db.refresh(new_partner)

        return {
            "message": "Partner registered successfully",
            "user_id": new_user.user_id,
            "partner_id": new_partner.partner_id,
            "name": new_user.name,
            "role": new_user.role,
            "status": new_partner.status
        }

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Email, phone or licence number already registered"
        )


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

    # Prevent null values for required fields
    for field in ("name", "phone", "current_location"):
        if field in update_data and update_data[field] is None:
            raise HTTPException(
                status_code=400,
                detail=f"{field} cannot be empty"
            )

    # Check duplicate phone number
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
        # Update user information
        if "name" in update_data:
            current_user.name = update_data["name"]

        if "phone" in update_data:
            current_user.phone = update_data["phone"]

        if "address" in update_data:
            current_user.address = update_data["address"]

        # Update partner information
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
