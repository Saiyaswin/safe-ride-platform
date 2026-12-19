
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.booking import Booking
from app.models.partner import Partner
from app.models.vehicle import Vehicle
from app.models.service import PartnerService, Service
from app.models.booking_request import BookingRequest



router = APIRouter(
    prefix="/assignments",
    tags=["Partner Assignment"]
)


# Find eligible partners for a booking
@router.get("/bookings/{booking_id}/eligible-partners")
def get_eligible_partners(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # Only admin can view eligible partners
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only admin can view eligible partners"
        )

    # Find the booking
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

    # Check whether the requested service is active
    service = db.query(Service).filter(
        Service.service_id == booking.service_id,
        Service.is_active == True
    ).first()

    if not service:
        raise HTTPException(
            status_code=400,
            detail="Requested service is not active"
        )

    # Vehicle eligibility based on booking service
    vehicle_rules = {
        1: ["bike"],
        2: ["auto"],
        3: ["car"],
        4: ["bike", "auto", "car", "van"],
        5: ["bike", "auto"]
    }

    allowed_vehicles = vehicle_rules.get(booking.service_id)

    if not allowed_vehicles:
        raise HTTPException(
            status_code=400,
            detail="No vehicle rules configured for this service"
        )

    # Find partners who satisfy all eligibility conditions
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
            Partner.is_verified == True,
            Partner.is_online == True,
            Partner.is_available == True,
            Vehicle.is_active == True,
            Vehicle.vehicle_type.in_(allowed_vehicles)
        )
        .all()
    )

    # Prepare response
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



@router.post("/bookings/{booking_id}/send-requests")
def send_booking_requests(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Only admin can send booking requests
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only admin can send booking requests"
        )

    # Find the booking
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
            detail="Only pending bookings can receive requests"
        )

    # Check whether the service is active
    service = db.query(Service).filter(
        Service.service_id == booking.service_id,
        Service.is_active == True
    ).first()

    if not service:
        raise HTTPException(
            status_code=400,
            detail="Requested service is not active"
        )

    # Allowed vehicles for each service
    vehicle_rules = {
        1: ["bike"],
        2: ["auto"],
        3: ["car"],
        4: ["bike", "auto", "car", "van"],
        5: ["bike", "auto"]
    }

    allowed_vehicles = vehicle_rules.get(booking.service_id)

    if not allowed_vehicles:
        raise HTTPException(
            status_code=400,
            detail="No vehicle rules configured for this service"
        )

    # Find eligible partners and their vehicles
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
            Partner.is_verified == True,
            Partner.is_online == True,
            Partner.is_available == True,
            Vehicle.is_active == True,
            Vehicle.vehicle_type.in_(allowed_vehicles)
        )
        .all()
    )

    # Get unique eligible partner IDs
    eligible_partner_ids = {
        partner.partner_id
        for partner, vehicle in results
    }

    # Check which partners already received this booking
    existing_requests = db.query(BookingRequest.partner_id).filter(
        BookingRequest.booking_id == booking_id
    ).all()

    existing_partner_ids = {
        row[0] for row in existing_requests
    }

    # Create requests only for partners who haven't received one
    new_requests = []

    try:
        for partner_id in eligible_partner_ids:
            if partner_id not in existing_partner_ids:
                new_requests.append(
                    BookingRequest(
                        booking_id=booking_id,
                        partner_id=partner_id,
                        status="pending"
                    )
                )

        if new_requests:
            db.add_all(new_requests)
            db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Booking requests processed successfully",
        "booking_id": booking_id,
        "service_name": service.service_name,
        "eligible_partner_count": len(eligible_partner_ids),
        "new_requests_created": len(new_requests),
        "already_received_count": len(existing_partner_ids)
    }
