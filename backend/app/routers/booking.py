
from decimal import Decimal, ROUND_HALF_UP

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.booking import Booking
from app.models.ride import RideDetail
from app.models.parcel import ParcelDetail
from app.models.food_order import FoodOrder, FoodOrderItem
from app.models.restaurant import Restaurant
from app.models.menu_item import MenuItem
from app.models.service import Service
from app.models.booking_request import BookingRequest
from app.models.partner import Partner
from app.models.notification import Notification

from app.schemas.booking import (
    RideBookingCreate,
    ParcelBookingCreate,
    FoodBookingCreate,
    BookingResponse
)


router = APIRouter(prefix="/bookings", tags=["Bookings"])


# --------------------------------------------------
# CREATE RIDE BOOKING
# --------------------------------------------------

@router.post(
    "/ride",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED
)
def create_ride_booking(
    booking_data: RideBookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only customers can create ride bookings"
        )

    service_mapping = {
        "bike": 1,
        "auto": 2,
        "car": 3
    }

    expected_service_id = service_mapping[booking_data.ride_type]

    active_service = db.query(Service).filter(
        Service.service_id == booking_data.service_id,
        Service.is_active == True
    ).first()

    if not active_service:
        raise HTTPException(
            status_code=400,
            detail="Selected ride service is currently unavailable"
        )

    if booking_data.service_id != expected_service_id:
        raise HTTPException(
            status_code=400,
            detail="Service ID does not match the selected ride type"
        )

    fare_rates = {
        "bike": 10,
        "auto": 15,
        "car": 20
    }

    distance = Decimal(str(booking_data.distance_km))
    rate = Decimal(str(fare_rates[booking_data.ride_type]))

    fare = (distance * rate).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    new_booking = Booking(
        user_id=current_user.user_id,
        service_id=booking_data.service_id,
        pickup_address=booking_data.pickup_address,
        drop_address=booking_data.drop_address,
        status="pending",
        total_amount=round(fare, 2)
    )

    try:
        db.add(new_booking)
        db.flush()

        new_ride = RideDetail(
            booking_id=new_booking.booking_id,
            ride_type=booking_data.ride_type,
            passenger_count=booking_data.passenger_count,
            distance_km=booking_data.distance_km,
            fare=round(fare, 2)
        )

        db.add(new_ride)
        db.commit()
        db.refresh(new_booking)

    except Exception:
        db.rollback()
        raise

    return {
        "booking_id": new_booking.booking_id,
        "user_id": new_booking.user_id,
        "service_id": new_booking.service_id,
        "pickup_address": new_booking.pickup_address,
        "drop_address": new_booking.drop_address,
        "status": new_booking.status,
        "total_amount": float(new_booking.total_amount)
    }


# --------------------------------------------------
# CREATE PARCEL BOOKING
# --------------------------------------------------

@router.post(
    "/parcel",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED
)
def create_parcel_booking(
    booking_data: ParcelBookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only customers can create parcel bookings"
        )

    active_service = db.query(Service).filter(
        Service.service_id == booking_data.service_id,
        Service.is_active == True
    ).first()

    if not active_service:
        raise HTTPException(
            status_code=400,
            detail="Parcel delivery service is currently unavailable"
        )

    weight = Decimal(str(booking_data.weight_kg))
    base_fare = Decimal("40.00")
    rate_per_kg = Decimal("10.00")

    fare = (base_fare + (weight * rate_per_kg)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    new_booking = Booking(
        user_id=current_user.user_id,
        service_id=booking_data.service_id,
        pickup_address=booking_data.pickup_address,
        drop_address=booking_data.drop_address,
        status="pending",
        total_amount=round(fare, 2)
    )

    try:
        db.add(new_booking)
        db.flush()

        new_parcel = ParcelDetail(
            booking_id=new_booking.booking_id,
            sender_name=booking_data.sender_name,
            sender_phone=booking_data.sender_phone,
            receiver_name=booking_data.receiver_name,
            receiver_phone=booking_data.receiver_phone,
            parcel_type=booking_data.parcel_type,
            description=booking_data.description,
            weight_kg=booking_data.weight_kg,
            delivery_notes=booking_data.delivery_notes
        )

        db.add(new_parcel)
        db.commit()
        db.refresh(new_booking)

    except Exception:
        db.rollback()
        raise

    return {
        "booking_id": new_booking.booking_id,
        "user_id": new_booking.user_id,
        "service_id": new_booking.service_id,
        "pickup_address": new_booking.pickup_address,
        "drop_address": new_booking.drop_address,
        "status": new_booking.status,
        "total_amount": float(new_booking.total_amount)
    }


# --------------------------------------------------
# CREATE FOOD BOOKING
# --------------------------------------------------

@router.post(
    "/food",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED
)
def create_food_booking(
    booking_data: FoodBookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only customers can create food bookings"
        )

    active_service = db.query(Service).filter(
        Service.service_id == booking_data.service_id,
        Service.is_active == True
    ).first()

    if not active_service:
        raise HTTPException(
            status_code=400,
            detail="Food delivery service is currently unavailable"
        )

    restaurant = db.query(Restaurant).filter(
        Restaurant.restaurant_id == booking_data.restaurant_id,
        Restaurant.is_active == True
    ).first()

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found or inactive"
        )

    subtotal = Decimal("0.00")
    order_items = []

    for item in booking_data.items:
        menu_item = db.query(MenuItem).filter(
            MenuItem.menu_item_id == item.menu_item_id,
            MenuItem.restaurant_id == booking_data.restaurant_id,
            MenuItem.is_available == True
        ).first()

        if not menu_item:
            raise HTTPException(
                status_code=404,
                detail=f"Menu item {item.menu_item_id} not found or unavailable"
            )

        item_price = Decimal(str(menu_item.price))
        item_total = item_price * item.quantity
        subtotal += item_total

        order_items.append({
            "menu_item_id": menu_item.menu_item_id,
            "quantity": item.quantity,
            "unit_price": item_price
        })

    subtotal = subtotal.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    tax = (subtotal * Decimal("0.05")).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    delivery_fee = Decimal("30.00")
    total_amount = subtotal + tax + delivery_fee

    new_booking = Booking(
        user_id=current_user.user_id,
        service_id=booking_data.service_id,
        pickup_address=restaurant.address,
        drop_address=booking_data.drop_address,
        status="pending",
        total_amount=total_amount
    )

    try:
        db.add(new_booking)
        db.flush()

        new_food_order = FoodOrder(
            booking_id=new_booking.booking_id,
            restaurant_id=restaurant.restaurant_id,
            subtotal=subtotal,
            tax=tax,
            delivery_fee=delivery_fee,
            instructions=booking_data.instructions
        )

        db.add(new_food_order)
        db.flush()

        for item in order_items:
            new_item = FoodOrderItem(
                food_order_id=new_food_order.food_order_id,
                menu_item_id=item["menu_item_id"],
                quantity=item["quantity"],
                unit_price=item["unit_price"]
            )

            db.add(new_item)

        db.commit()
        db.refresh(new_booking)

    except Exception:
        db.rollback()
        raise

    return {
        "booking_id": new_booking.booking_id,
        "user_id": new_booking.user_id,
        "service_id": new_booking.service_id,
        "pickup_address": new_booking.pickup_address,
        "drop_address": new_booking.drop_address,
        "status": new_booking.status,
        "total_amount": float(new_booking.total_amount)
    }


# --------------------------------------------------
# CUSTOMER: CANCEL BOOKING
# --------------------------------------------------

@router.put("/my-bookings/{booking_id}/cancel")
def cancel_my_booking(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can cancel bookings"
        )

    try:
        # Lock the customer's booking
        booking = (
            db.query(Booking)
            .filter(
                Booking.booking_id == booking_id,
                Booking.user_id == current_user.user_id
            )
            .with_for_update()
            .first()
        )

        if not booking:
            raise HTTPException(
                status_code=404,
                detail="Booking not found"
            )

        # Cancellation is allowed only before partner acceptance
        if booking.status != "pending" or booking.partner_id is not None:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Only pending bookings that have not been assigned "
                    "to a partner can be cancelled"
                )
            )

        # Lock pending booking requests after locking the booking.
        # Do not lock Partner rows here; user_id is read separately.
        pending_requests = (
            db.query(BookingRequest)
            .filter(
                BookingRequest.booking_id == booking.booking_id,
                BookingRequest.status == "pending"
            )
            .order_by(BookingRequest.request_id)
            .with_for_update()
            .all()
        )

        partner_ids = [request.partner_id for request in pending_requests]
        partners_by_id = {}

        if partner_ids:
            partners = db.query(Partner).filter(
                Partner.partner_id.in_(partner_ids)
            ).all()
            partners_by_id = {
                partner.partner_id: partner for partner in partners
            }

        # Cancel the booking
        booking.status = "cancelled"

        # Close pending requests and notify those partners
        partner_notifications_created = 0

        for booking_request in pending_requests:
            booking_request.status = "rejected"
            partner = partners_by_id.get(booking_request.partner_id)

            if not partner:
                continue

            partner_notification = Notification(
                user_id=partner.user_id,
                booking_id=booking.booking_id,
                notification_type="booking_cancelled",
                title="Booking Cancelled",
                message=(
                    f"Booking #{booking.booking_id} has been cancelled "
                    "by the customer. This request is no longer available."
                ),
                is_read=False
            )

            db.add(partner_notification)
            partner_notifications_created += 1

        # Notify the customer about the cancellation
        customer_notification = Notification(
            user_id=current_user.user_id,
            booking_id=booking.booking_id,
            notification_type="booking_cancelled",
            title="Booking Cancelled Successfully",
            message=(
                f"Your booking #{booking.booking_id} has been "
                "cancelled successfully."
            ),
            is_read=False
        )

        db.add(customer_notification)

        # Save booking, request updates and notifications together
        db.commit()
        db.refresh(booking)

        return {
            "message": "Booking cancelled successfully",
            "booking_id": booking.booking_id,
            "booking_status": booking.status,
            "customer_notification_created": True,
            "partner_notifications_created": partner_notifications_created
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise
