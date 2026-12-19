
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy.sql import func

from app.database import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.partner import Partner
from app.models.booking import Booking
from app.models.booking_request import BookingRequest
from app.models.service import Service


router = APIRouter(
    prefix="/partner-bookings",
    tags=["Partners"]
)


# --------------------------------------------------
# HELPER: GET ACTIVE AND VERIFIED PARTNER
# --------------------------------------------------

def get_active_partner(current_user: User, db: Session):
    if current_user.role != "partner":
        raise HTTPException(
            status_code=403,
            detail="Only partners can perform this action"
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
            detail="Your partner account is not active or verified. Please wait for admin approval."
        )

    return partner


# --------------------------------------------------
# PARTNER: VIEW MY BOOKING REQUESTS
# --------------------------------------------------

@router.get("/my-requests")
def get_my_booking_requests(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    partner = get_active_partner(current_user, db)

    requests = (
        db.query(BookingRequest, Booking)
        .join(
            Booking,
            BookingRequest.booking_id == Booking.booking_id
        )
        .filter(
            BookingRequest.partner_id == partner.partner_id
        )
        .order_by(BookingRequest.created_at.desc())
        .all()
    )

    result = []

    for booking_request, booking in requests:
        result.append({
            "request_id": booking_request.request_id,
            "booking_id": booking.booking_id,
            "service_id": booking.service_id,
            "pickup_address": booking.pickup_address,
            "drop_address": booking.drop_address,
            "booking_amount": float(booking.total_amount),
            "booking_status": booking.status,
            "request_status": booking_request.status,
            "created_at": booking_request.created_at
        })

    return {
        "partner_id": partner.partner_id,
        "total_requests": len(result),
        "requests": result
    }


# --------------------------------------------------
# PARTNER: VIEW MY ASSIGNED BOOKINGS
# --------------------------------------------------

@router.get("/my-bookings")
def get_my_bookings(
    service: str | None = Query(default=None),
    status: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    partner = get_active_partner(current_user, db)

    query = (
        db.query(Booking, User, Service)
        .join(User, Booking.user_id == User.user_id)
        .join(Service, Booking.service_id == Service.service_id)
        .filter(Booking.partner_id == partner.partner_id)
    )

    # Service filters
    service_filters = {
        "ride": ["Bike Ride", "Auto Ride", "Cab Ride"],
        "parcel": ["Parcel Delivery"],
        "food": ["Food Delivery"]
    }

    if service:
        service_key = service.strip().lower()

        if service_key not in service_filters:
            raise HTTPException(
                status_code=400,
                detail="Invalid service filter. Use ride, parcel or food."
            )

        query = query.filter(
            Service.service_name.in_(service_filters[service_key])
        )

    # Booking status filters
    allowed_statuses = {
        "pending",
        "accepted",
        "in_progress",
        "completed",
        "cancelled"
    }

    if status:
        status_key = status.strip().lower()

        if status_key not in allowed_statuses:
            raise HTTPException(
                status_code=400,
                detail="Invalid booking status."
            )

        query = query.filter(
            Booking.status == status_key
        )

    total_bookings = query.count()

    results = (
        query
        .order_by(Booking.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    bookings = []

    for booking, customer, service_record in results:
        bookings.append({
            "booking_id": booking.booking_id,
            "customer_id": customer.user_id,
            "customer_name": customer.name,
            "service_id": service_record.service_id,
            "service_name": service_record.service_name,
            "pickup_address": booking.pickup_address,
            "drop_address": booking.drop_address,
            "booking_amount": str(booking.total_amount),
            "booking_status": booking.status,
            "scheduled_at": booking.scheduled_at,
            "created_at": booking.created_at,
            "completed_at": booking.completed_at
        })

    return {
        "message": "Partner bookings retrieved successfully",
        "partner_id": partner.partner_id,
        "total_bookings": total_bookings,
        "page": page,
        "page_size": page_size,
        "service_filter": service,
        "status_filter": status,
        "bookings": bookings
    }


# --------------------------------------------------
# PARTNER: ACCEPT BOOKING REQUEST
# --------------------------------------------------

@router.put("/{request_id}/accept")
def accept_booking_request(
    request_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        # Lock partner row first to prevent concurrent acceptance
        partner = (
            db.query(Partner)
            .filter(Partner.user_id == current_user.user_id)
            .with_for_update()
            .first()
        )

        if current_user.role != "partner":
            raise HTTPException(
                status_code=403,
                detail="Only partners can accept bookings"
            )

        if not partner:
            raise HTTPException(
                status_code=404,
                detail="Partner profile not found"
            )

        if partner.status != "active" or not partner.is_verified:
            raise HTTPException(
                status_code=403,
                detail="Your partner account is not active or verified"
            )

        if not partner.is_online or not partner.is_available:
            raise HTTPException(
                status_code=400,
                detail="You must be online and available to accept a booking"
            )

        booking_request = (
            db.query(BookingRequest)
            .filter(
                BookingRequest.request_id == request_id,
                BookingRequest.partner_id == partner.partner_id
            )
            .with_for_update()
            .first()
        )

        if not booking_request:
            raise HTTPException(
                status_code=404,
                detail="Booking request not found"
            )

        if booking_request.status != "pending":
            raise HTTPException(
                status_code=400,
                detail="This request has already been processed"
            )

        booking = (
            db.query(Booking)
            .filter(
                Booking.booking_id == booking_request.booking_id
            )
            .with_for_update()
            .first()
        )

        if not booking:
            raise HTTPException(
                status_code=404,
                detail="Booking not found"
            )

        if booking.status != "pending" or booking.partner_id is not None:
            raise HTTPException(
                status_code=400,
                detail="This booking has already been assigned or processed"
            )

        booking.partner_id = partner.partner_id
        booking.status = "accepted"
        booking_request.status = "accepted"
        partner.is_available = False

        db.commit()
        db.refresh(booking)

        return {
            "message": "Booking accepted successfully",
            "request_id": booking_request.request_id,
            "booking_id": booking.booking_id,
            "partner_id": partner.partner_id,
            "booking_status": booking.status,
            "request_status": booking_request.status,
            "is_online": partner.is_online,
            "is_available": partner.is_available
        }

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# PARTNER: REJECT BOOKING REQUEST
# --------------------------------------------------

@router.put("/{request_id}/reject")
def reject_booking_request(
    request_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    partner = get_active_partner(current_user, db)

    try:
        booking_request = (
            db.query(BookingRequest)
            .filter(
                BookingRequest.request_id == request_id,
                BookingRequest.partner_id == partner.partner_id
            )
            .with_for_update()
            .first()
        )

        if not booking_request:
            raise HTTPException(
                status_code=404,
                detail="Booking request not found"
            )

        if booking_request.status != "pending":
            raise HTTPException(
                status_code=400,
                detail="This request has already been processed"
            )

        booking = (
            db.query(Booking)
            .filter(
                Booking.booking_id == booking_request.booking_id
            )
            .with_for_update()
            .first()
        )

        if not booking:
            raise HTTPException(
                status_code=404,
                detail="Booking not found"
            )

        if booking.status != "pending" or booking.partner_id is not None:
            raise HTTPException(
                status_code=400,
                detail="This booking has already been assigned or processed"
            )

        booking_request.status = "rejected"

        db.commit()

        return {
            "message": "Booking request rejected successfully",
            "request_id": booking_request.request_id,
            "booking_id": booking.booking_id,
            "partner_id": partner.partner_id,
            "request_status": booking_request.status
        }

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# PARTNER: START BOOKING
# --------------------------------------------------

@router.put("/{request_id}/start")
def start_booking(
    request_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        partner = (
            db.query(Partner)
            .filter(Partner.user_id == current_user.user_id)
            .with_for_update()
            .first()
        )

        if current_user.role != "partner":
            raise HTTPException(
                status_code=403,
                detail="Only partners can start bookings"
            )

        if not partner:
            raise HTTPException(
                status_code=404,
                detail="Partner profile not found"
            )

        if partner.status != "active" or not partner.is_verified:
            raise HTTPException(
                status_code=403,
                detail="Your partner account is not active or verified"
            )

        booking_request = (
            db.query(BookingRequest)
            .filter(
                BookingRequest.request_id == request_id,
                BookingRequest.partner_id == partner.partner_id,
                BookingRequest.status == "accepted"
            )
            .with_for_update()
            .first()
        )

        if not booking_request:
            raise HTTPException(
                status_code=404,
                detail="Accepted booking request not found"
            )

        booking = (
            db.query(Booking)
            .filter(
                Booking.booking_id == booking_request.booking_id,
                Booking.partner_id == partner.partner_id
            )
            .with_for_update()
            .first()
        )

        if not booking:
            raise HTTPException(
                status_code=404,
                detail="Assigned booking not found"
            )

        if booking.status != "accepted":
            raise HTTPException(
                status_code=400,
                detail="Only accepted bookings can be started"
            )

        booking.status = "in_progress"
        partner.is_available = False

        db.commit()
        db.refresh(booking)

        return {
            "message": "Booking started successfully",
            "booking_id": booking.booking_id,
            "partner_id": partner.partner_id,
            "booking_status": booking.status,
            "is_available": partner.is_available
        }

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# PARTNER: COMPLETE BOOKING
# --------------------------------------------------

@router.put("/{request_id}/complete")
def complete_booking(
    request_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        partner = (
            db.query(Partner)
            .filter(Partner.user_id == current_user.user_id)
            .with_for_update()
            .first()
        )

        if current_user.role != "partner":
            raise HTTPException(
                status_code=403,
                detail="Only partners can complete bookings"
            )

        if not partner:
            raise HTTPException(
                status_code=404,
                detail="Partner profile not found"
            )

        if partner.status != "active" or not partner.is_verified:
            raise HTTPException(
                status_code=403,
                detail="Your partner account is not active or verified"
            )

        booking_request = (
            db.query(BookingRequest)
            .filter(
                BookingRequest.request_id == request_id,
                BookingRequest.partner_id == partner.partner_id,
                BookingRequest.status == "accepted"
            )
            .with_for_update()
            .first()
        )

        if not booking_request:
            raise HTTPException(
                status_code=404,
                detail="Accepted booking request not found"
            )

        booking = (
            db.query(Booking)
            .filter(
                Booking.booking_id == booking_request.booking_id,
                Booking.partner_id == partner.partner_id
            )
            .with_for_update()
            .first()
        )

        if not booking:
            raise HTTPException(
                status_code=404,
                detail="Assigned booking not found"
            )

        if booking.status != "in_progress":
            raise HTTPException(
                status_code=400,
                detail="Only in-progress bookings can be completed"
            )

        booking.status = "completed"
        booking.completed_at = func.current_timestamp()

        other_active_booking = db.query(Booking).filter(
            Booking.partner_id == partner.partner_id,
            Booking.booking_id != booking.booking_id,
            Booking.status.in_(["accepted", "in_progress"])
        ).first()

        partner.is_available = (
            partner.is_online and other_active_booking is None
        )

        db.commit()
        db.refresh(booking)

        return {
            "message": "Booking completed successfully",
            "booking_id": booking.booking_id,
            "partner_id": partner.partner_id,
            "booking_status": booking.status,
            "completed_at": booking.completed_at,
            "is_online": partner.is_online,
            "is_available": partner.is_available
        }

    except Exception:
        db.rollback()
        raise
