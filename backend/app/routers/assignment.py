
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.database import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.booking import Booking
from app.models.partner import Partner
from app.models.vehicle import Vehicle
from app.models.service import PartnerService, Service
from app.models.booking_request import BookingRequest
from app.models.notification import Notification


router = APIRouter(
    prefix="/assignments",
    tags=["Partner Assignment"]
)


# Vehicle eligibility rules for each service
VEHICLE_RULES = {
    1: ["bike"],
    2: ["auto"],
    3: ["car"],
    4: ["bike", "auto", "car", "van"],
    5: ["bike", "auto"]
}


def get_eligible_partner_results(
    booking: Booking,
    db: Session
):
    service = db.query(Service).filter(
        Service.service_id == booking.service_id,
        Service.is_active.is_(True)
    ).first()

    if not service:
        raise HTTPException(
            status_code=400,
            detail="Requested service is not active"
        )

    allowed_vehicles = VEHICLE_RULES.get(booking.service_id)

    if not allowed_vehicles:
        raise HTTPException(
            status_code=400,
            detail="No vehicle rules configured for this service"
        )

    results = (
        db.query(Partner, Vehicle)
        .join(
            PartnerService,
            Partner.partner_id == PartnerService.partner_id
        )
        .join(
            Vehicle,
            Partner.partner_id == Vehicle.partner_id
        )
        .filter(
            PartnerService.service_id == booking.service_id,
            Partner.status == "active",
            Partner.is_verified.is_(True),
            Partner.is_online.is_(True),
            Partner.is_available.is_(True),
            Vehicle.is_active.is_(True),
            Vehicle.vehicle_type.in_(allowed_vehicles)
        )
        .order_by(
            Partner.partner_id,
            Vehicle.vehicle_id
        )
        .all()
    )

    return service, results


# Find eligible partners for a booking
@router.get("/bookings/{booking_id}/eligible-partners")
def get_eligible_partners(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only admin can view eligible partners"
        )

    booking = db.query(Booking).filter(
        Booking.booking_id == booking_id
    ).first()

    if not booking:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    if booking.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="Only pending bookings can be assigned"
        )

    service, results = get_eligible_partner_results(
        booking,
        db
    )

    eligible_partners = []
    seen_partners = set()

    for partner, vehicle in results:
        if partner.partner_id in seen_partners:
            continue

        seen_partners.add(partner.partner_id)

        eligible_partners.append({
            "partner_id": partner.partner_id,
            "current_location": partner.current_location,
            "vehicle_id": vehicle.vehicle_id,
            "vehicle_type": vehicle.vehicle_type,
            "vehicle_model": vehicle.vehicle_model
        })

    return {
        "booking_id": booking.booking_id,
        "service_id": booking.service_id,
        "service_name": service.service_name,
        "eligible_partner_count": len(eligible_partners),
        "eligible_partners": eligible_partners
    }


# Send booking requests to eligible partners
@router.post("/bookings/{booking_id}/send-requests")
def send_booking_requests(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only admin can send booking requests"
        )

    try:
        # Lock booking first.
        # This coordinates with cancellation and other assignment requests.
        booking = db.query(Booking).filter(
            Booking.booking_id == booking_id
        ).with_for_update().first()

        if not booking:
            raise HTTPException(
                status_code=404,
                detail="Booking not found"
            )

        if booking.status != "pending":
            raise HTTPException(
                status_code=400,
                detail="Only pending bookings can receive requests"
            )

        service, results = get_eligible_partner_results(
            booking,
            db
        )

        # Keep one entry per eligible partner.
        eligible_partners = {}

        for partner, vehicle in results:
            eligible_partners[partner.partner_id] = partner.user_id

        eligible_partner_ids = set(eligible_partners.keys())

        # Lock existing requests in a consistent order.
        existing_requests = (
            db.query(BookingRequest)
            .filter(
                BookingRequest.booking_id == booking_id
            )
            .order_by(BookingRequest.request_id)
            .with_for_update()
            .all()
        )

        existing_partner_ids = {
            request.partner_id for request in existing_requests
        }

        new_requests = []
        new_notifications = []

        for partner_id in eligible_partner_ids:

            if partner_id not in existing_partner_ids:

                new_requests.append(
                    BookingRequest(
                        booking_id=booking_id,
                        partner_id=partner_id,
                        status="pending"
                    )
                )

                new_notifications.append(
                    Notification(
                        user_id=eligible_partners[partner_id],
                        booking_id=booking_id,
                        notification_type="booking_request",
                        title="New Booking Request",
                        message=(
                            f"You have received a new "
                            f"{service.service_name} booking request. "
                            f"Booking ID: {booking_id}. "
                            f"Please check your booking requests."
                        ),
                        is_read=False
                    )
                )

        if new_requests:
            db.add_all(new_requests)
            db.add_all(new_notifications)
            db.flush()

        # Commit requests and notifications together.
        db.commit()

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A booking request already exists or conflicts with another operation"
        )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Something went wrong while processing booking requests"
        )

    return {
        "message": "Booking requests processed successfully",
        "booking_id": booking_id,
        "service_name": service.service_name,
        "eligible_partner_count": len(eligible_partner_ids),
        "new_requests_created": len(new_requests),
        "notifications_created": len(new_notifications),
        "already_received_count": len(existing_partner_ids)
    }
