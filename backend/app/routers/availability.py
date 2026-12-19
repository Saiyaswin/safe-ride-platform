
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.partner import Partner
from app.models.vehicle import Vehicle
from app.models.booking import Booking
from app.core.dependencies import get_current_user


router = APIRouter(
    prefix="/partners",
    tags=["Partners"]
)


# Helper: Get partner profile
def get_active_partner(
    current_user: User,
    db: Session,
    lock: bool = False,
    require_active: bool = True
):
    if current_user.role != "partner":
        raise HTTPException(
            status_code=403,
            detail="Only partners can manage availability"
        )

    query = db.query(Partner).filter(
        Partner.user_id == current_user.user_id
    )

    if lock:
        query = query.with_for_update()

    partner = query.first()

    if not partner:
        raise HTTPException(
            status_code=404,
            detail="Partner profile not found"
        )

    if require_active and (
        partner.status != "active" or not partner.is_verified
    ):
        raise HTTPException(
            status_code=403,
            detail="Your partner account must be active and verified"
        )

    return partner


# Helper: Check active bookings
def has_active_booking(
    partner_id: int,
    db: Session
):
    return db.query(Booking.booking_id).filter(
        Booking.partner_id == partner_id,
        Booking.status.in_(["accepted", "in_progress"])
    ).first() is not None


# Go Online
@router.put("/go-online")
def go_online(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        partner = get_active_partner(
            current_user,
            db,
            lock=True
        )

        active_vehicle = db.query(Vehicle.vehicle_id).filter(
            Vehicle.partner_id == partner.partner_id,
            Vehicle.is_active.is_(True)
        ).first()

        if not active_vehicle:
            raise HTTPException(
                status_code=400,
                detail="Register at least one active vehicle before going online"
            )

        partner.is_online = True
        partner.is_available = not has_active_booking(
            partner.partner_id,
            db
        )

        db.commit()
        db.refresh(partner)

        return {
            "message": "You are now online",
            "is_online": partner.is_online,
            "is_available": partner.is_available
        }

    except Exception:
        db.rollback()
        raise


# Go Offline
@router.put("/go-offline")
def go_offline(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        partner = get_active_partner(
            current_user,
            db,
            lock=True
        )

        if has_active_booking(partner.partner_id, db):
            raise HTTPException(
                status_code=400,
                detail="Complete or resolve your active booking before going offline"
            )

        partner.is_online = False
        partner.is_available = False

        db.commit()
        db.refresh(partner)

        return {
            "message": "You are now offline",
            "is_online": partner.is_online,
            "is_available": partner.is_available
        }

    except Exception:
        db.rollback()
        raise


# View My Availability Status
@router.get("/my-status")
def get_my_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    partner = get_active_partner(
        current_user,
        db,
        require_active=False
    )

    return {
        "partner_id": partner.partner_id,
        "partner_name": current_user.name,
        "status": partner.status,
        "is_verified": partner.is_verified,
        "is_online": partner.is_online,
        "is_available": partner.is_available,
        "has_active_booking": has_active_booking(
            partner.partner_id,
            db
        )
    }
