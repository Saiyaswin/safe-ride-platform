
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.partner import Partner
from app.models.booking import Booking


router = APIRouter(
    prefix="/partner-dashboard",
    tags=["Partners"]
)


# Helper: Get active and verified partner
def get_active_partner(
    current_user: User,
    db: Session
):
    if current_user.role != "partner":
        raise HTTPException(
            status_code=403,
            detail="Only partners can access this dashboard"
        )

    partner = db.query(Partner).filter(
        Partner.user_id == current_user.user_id
    ).first()

    if not partner:
        raise HTTPException(
            status_code=404,
            detail="Partner profile not found"
        )

    if partner.status != "active" or not partner.is_verified:
        raise HTTPException(
            status_code=403,
            detail="Your account must be active and verified"
        )

    return partner


# Get Partner Dashboard Overview
@router.get("/overview")
def get_partner_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    partner = get_active_partner(current_user, db)

    # Base query: Only this partner's bookings
    bookings_query = db.query(Booking).filter(
        Booking.partner_id == partner.partner_id
    )

    # Booking statistics
    total_bookings = bookings_query.count()

    pending_bookings = bookings_query.filter(
        Booking.status == "pending"
    ).count()

    accepted_bookings = bookings_query.filter(
        Booking.status == "accepted"
    ).count()

    ongoing_bookings = bookings_query.filter(
        Booking.status == "in_progress"
    ).count()

    completed_bookings = bookings_query.filter(
        Booking.status == "completed"
    ).count()

    cancelled_bookings = bookings_query.filter(
        Booking.status == "cancelled"
    ).count()

    return {
        "message": "Partner dashboard overview retrieved successfully",

        "partner": {
            "partner_id": partner.partner_id,
            "partner_name": current_user.name,
            "account_status": partner.status,
            "is_verified": partner.is_verified,
            "is_online": partner.is_online,
            "is_available": partner.is_available
        },

        "booking_statistics": {
            "total_bookings": total_bookings,
            "pending_bookings": pending_bookings,
            "accepted_bookings": accepted_bookings,
            "ongoing_bookings": ongoing_bookings,
            "completed_bookings": completed_bookings,
            "cancelled_bookings": cancelled_bookings
        }
    }
