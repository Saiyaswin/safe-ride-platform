
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from pwdlib import PasswordHash

from app.database import get_db
from app.models.user import User
from app.models.booking import Booking
from app.models.partner import Partner
from app.models.ride import RideDetail
from app.models.parcel import ParcelDetail
from app.models.food_order import FoodOrder, FoodOrderItem
from app.models.restaurant import Restaurant
from app.models.menu_item import MenuItem
from app.models.service import Service
from app.schemas.auth import ChangePasswordRequest
from app.models.payment import Payment
from app.schemas.user import UserRegister, UserResponse, UserProfileUpdate
from app.models.customer_wallet import CustomerWallet

router = APIRouter(prefix="/users", tags=["Users"])

password_hash = PasswordHash.recommended()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    user_data: UserRegister,
    db: Session = Depends(get_db)
):
    # Check whether email or phone already exists
    existing_user = db.query(User).filter(
        (User.email == user_data.email) |
        (User.phone == user_data.phone)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email or phone number already registered"
        )

    # Hash the password
    hashed_password = password_hash.hash(user_data.password)

    # Create new customer
    new_user = User(
        name=user_data.name,
        email=user_data.email,
        phone=user_data.phone,
        password_hash=hashed_password,
        role="customer",
        address=user_data.address
    )

    
    try:
        # Save the customer first to generate user_id
        db.add(new_user)
        db.flush()

        # Automatically create customer wallet
        new_wallet = CustomerWallet(
            user_id=new_user.user_id,
            balance=0.00
        )

        db.add(new_wallet)

        # Save customer and wallet together
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Email or phone number already registered"
        )


    return new_user


from app.core.dependencies import get_current_user

@router.get("/me", response_model=UserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user




@router.get("/my-bookings")
def get_my_bookings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Only customers can view their bookings
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can view bookings"
        )

    bookings = (
        db.query(Booking)
        .filter(Booking.user_id == current_user.user_id)
        .order_by(Booking.created_at.desc())
        .all()
    )

    result = []

    for booking in bookings:

        # Get service name
        service = db.query(Service).filter(
            Service.service_id == booking.service_id
        ).first()

        service_name = service.service_name if service else "Unknown Service"

        # Get partner details
        partner_details = None

        if booking.partner_id is not None:
            partner = db.query(Partner).filter(
                Partner.partner_id == booking.partner_id
            ).first()

            if partner:
                partner_user = db.query(User).filter(
                    User.user_id == partner.user_id
                ).first()

                partner_details = {
                    "partner_id": partner.partner_id,
                    "name": partner_user.name if partner_user else None,
                    "current_location": partner.current_location
                }

        # Prepare service summary
        service_summary = None

        if booking.service_id in [1, 2, 3]:
            ride = db.query(RideDetail).filter(
                RideDetail.booking_id == booking.booking_id
            ).first()

            if ride:
                service_summary = {
                    "ride_type": ride.ride_type,
                    "distance_km": float(ride.distance_km) if ride.distance_km is not None else None
                }

        elif booking.service_id == 4:
            parcel = db.query(ParcelDetail).filter(
                ParcelDetail.booking_id == booking.booking_id
            ).first()

            if parcel:
                service_summary = {
                    "parcel_type": parcel.parcel_type,
                    "weight_kg": float(parcel.weight_kg)
                }

        elif booking.service_id == 5:
            food_order = db.query(FoodOrder).filter(
                FoodOrder.booking_id == booking.booking_id
            ).first()

            if food_order:
                restaurant = db.query(Restaurant).filter(
                    Restaurant.restaurant_id == food_order.restaurant_id
                ).first()

                service_summary = {
                    "restaurant_name": restaurant.name if restaurant else None,
                    "item_count": db.query(FoodOrderItem).filter(
                        FoodOrderItem.food_order_id == food_order.food_order_id
                    ).count(),
                    "subtotal": float(food_order.subtotal)
                }

        result.append({
            "booking_id": booking.booking_id,
            "service_id": booking.service_id,
            "service_name": service_name,
            "service_summary": service_summary,
            "pickup_address": booking.pickup_address,
            "drop_address": booking.drop_address,
            "status": booking.status,
            "total_amount": float(booking.total_amount or 0),
            "partner": partner_details,
            "created_at": booking.created_at,
            "completed_at": booking.completed_at
        })

    return {
        "customer_id": current_user.user_id,
        "customer_name": current_user.name,
        "total_bookings": len(result),
        "bookings": result
    }





@router.get("/my-bookings/{booking_id}")
def get_my_booking_details(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Only customers can view booking details
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can view booking details"
        )

    # Find the booking belonging to this customer
    booking = db.query(Booking).filter(
        Booking.booking_id == booking_id,
        Booking.user_id == current_user.user_id
    ).first()

    if not booking:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    # Find assigned partner details
    partner_details = None

    if booking.partner_id is not None:
        partner = db.query(Partner).filter(
            Partner.partner_id == booking.partner_id
        ).first()

        if partner:
            partner_user = db.query(User).filter(
                User.user_id == partner.user_id
            ).first()

            partner_details = {
                "partner_id": partner.partner_id,
                "name": partner_user.name if partner_user else None,
                "current_location": partner.current_location,
                "is_online": partner.is_online
            }

    # Service-specific booking details
    service_details = None

    # Bike / Auto / Cab Ride
    if booking.service_id in [1, 2, 3]:
        ride = db.query(RideDetail).filter(
            RideDetail.booking_id == booking.booking_id
        ).first()

        if ride:
            service_details = {
                "ride_type": ride.ride_type,
                "passenger_count": ride.passenger_count,
                "distance_km": float(ride.distance_km) if ride.distance_km is not None else None,
                "fare": float(ride.fare) if ride.fare is not None else None
            }

    # Parcel Delivery
    elif booking.service_id == 4:
        parcel = db.query(ParcelDetail).filter(
            ParcelDetail.booking_id == booking.booking_id
        ).first()

        if parcel:
            service_details = {
                "sender_name": parcel.sender_name,
                "sender_phone": parcel.sender_phone,
                "receiver_name": parcel.receiver_name,
                "receiver_phone": parcel.receiver_phone,
                "parcel_type": parcel.parcel_type,
                "description": parcel.description,
                "weight_kg": float(parcel.weight_kg),
                "delivery_notes": parcel.delivery_notes
            }

    # Food Delivery
    elif booking.service_id == 5:
        food_order = db.query(FoodOrder).filter(
            FoodOrder.booking_id == booking.booking_id
        ).first()

        if food_order:
            restaurant = db.query(Restaurant).filter(
                Restaurant.restaurant_id == food_order.restaurant_id
            ).first()

            food_items = db.query(FoodOrderItem, MenuItem).join(
                MenuItem,
                FoodOrderItem.menu_item_id == MenuItem.menu_item_id
            ).filter(
                FoodOrderItem.food_order_id == food_order.food_order_id
            ).all()

            service_details = {
                "restaurant": {
                    "restaurant_id": restaurant.restaurant_id,
                    "name": restaurant.name,
                    "address": restaurant.address
                } if restaurant else None,
                "items": [
                    {
                        "menu_item_id": item.menu_item_id,
                        "name": menu_item.name,
                        "quantity": item.quantity,
                        "unit_price": float(item.unit_price),
                        "item_total": float(item.unit_price * item.quantity)
                    }
                    for item, menu_item in food_items
                ],
                "subtotal": float(food_order.subtotal),
                "tax": float(food_order.tax),
                "delivery_fee": float(food_order.delivery_fee),
                "instructions": food_order.instructions
            }

    return {
        "booking_id": booking.booking_id,
        "customer_id": booking.user_id,
        "service_id": booking.service_id,
        "pickup_address": booking.pickup_address,
        "drop_address": booking.drop_address,
        "booking_status": booking.status,
        "total_amount": float(booking.total_amount or 0),
        "partner": partner_details,
        "service_details": service_details,
        "created_at": booking.created_at,
        "completed_at": booking.completed_at
    }



@router.put("/my-bookings/{booking_id}/cancel")
def cancel_my_booking(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
        # Only customers can cancel bookings
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can cancel bookings"
        )
    # Find booking belonging to the logged-in customer
    booking = db.query(Booking).filter(
        Booking.booking_id == booking_id,
        Booking.user_id == current_user.user_id
    ).first()

    # Check whether booking exists
    if not booking:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    # Only pending bookings can be cancelled
    if booking.status != "pending":
        raise HTTPException(
            status_code=400,
            detail=f"Booking cannot be cancelled because its status is '{booking.status}'"
        )

    # Update booking status
    booking.status = "cancelled"

    db.commit()
    db.refresh(booking)

    return {
        "message": "Booking cancelled successfully",
        "booking_id": booking.booking_id,
        "booking_status": booking.status
    }



@router.get("/my-bookings/{booking_id}/tracking")
def track_my_booking(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
        # Only customers can track bookings
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can track bookings"
        )
    # Find booking belonging to the logged-in customer
    booking = db.query(Booking).filter(
        Booking.booking_id == booking_id,
        Booking.user_id == current_user.user_id
    ).first()

    if not booking:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    # Define booking progress
    progress_steps = [
        {"status": "pending", "label": "Booking Created"},
        {"status": "accepted", "label": "Partner Accepted"},
        {"status": "in_progress", "label": "Service In Progress"},
        {"status": "completed", "label": "Booking Completed"}
    ]

    status_order = ["pending", "accepted", "in_progress", "completed"]

    if booking.status == "cancelled":
        for step in progress_steps:
            step["completed"] = False
            step["current"] = False
    else:
        current_index = status_order.index(booking.status)

        for index, step in enumerate(progress_steps):
            step["completed"] = index < current_index
            step["current"] = index == current_index

    return {
        "booking_id": booking.booking_id,
        "customer_id": booking.user_id,
        "current_status": booking.status,
        "total_amount": float(booking.total_amount or 0),
        "tracking_steps": progress_steps,
        "is_cancelled": booking.status == "cancelled",
        "created_at": booking.created_at,
        "completed_at": booking.completed_at
    }


@router.put("/me/profile", response_model=UserResponse)
def update_my_profile(
    profile_data: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Only customers can update their profile
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can update their profile"
        )

    # Get only fields provided by the customer
    update_data = profile_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No profile information provided"
        )
    
    # Prevent null values for required profile fields
    for field in ("name", "email", "phone"):
        if field in update_data and update_data[field] is None:
            raise HTTPException(
                status_code=422,
                detail=f"{field} cannot be null"
            )


    # Check duplicate email
    if "email" in update_data:
        existing_email = db.query(User).filter(
            User.email == update_data["email"],
            User.user_id != current_user.user_id
        ).first()

        if existing_email:
            raise HTTPException(
                status_code=409,
                detail="Email is already registered"
            )

    # Check duplicate phone
    if "phone" in update_data:
        existing_phone = db.query(User).filter(
            User.phone == update_data["phone"],
            User.user_id != current_user.user_id
        ).first()

        if existing_phone:
            raise HTTPException(
                status_code=409,
                detail="Phone number is already registered"
            )

    # Update customer profile
    for field, value in update_data.items():
        setattr(current_user, field, value)

    db.commit()
    db.refresh(current_user)

    return current_user



@router.put("/me/change-password")
def change_my_password(
    password_data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Only customers can change their password
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can change their password"
        )

    # Verify current password
    if not password_hash.verify(
        password_data.current_password,
        current_user.password_hash
    ):
        raise HTTPException(
            status_code=400,
            detail="Current password is incorrect"
        )

    # Prevent using the same password again
    if password_hash.verify(
        password_data.new_password,
        current_user.password_hash
    ):
        raise HTTPException(
            status_code=400,
            detail="New password must be different from current password"
        )

    # Hash the new password
    current_user.password_hash = password_hash.hash(
        password_data.new_password
    )

    db.commit()

    return {
        "message": "Password changed successfully"
    }



@router.get("/my-payments")
def get_my_payments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Only customers can view their payments
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can view payments"
        )

    # Retrieve payments linked to this customer
    payments = (
        db.query(Payment, Booking, Service)
        .join(Booking, Payment.booking_id == Booking.booking_id)
        .join(Service, Booking.service_id == Service.service_id)
        .filter(Booking.user_id == current_user.user_id)
        .order_by(Payment.created_at.desc())
        .all()
    )

    result = []

    for payment, booking, service in payments:
        result.append({
            "payment_id": payment.payment_id,
            "booking_id": booking.booking_id,
            "service_name": service.service_name,
            "booking_status": booking.status,
            "amount": float(payment.amount),
            "payment_method": payment.payment_method,
            "payment_status": payment.payment_status,
            "transaction_id": payment.transaction_id,
            "paid_at": payment.paid_at,
            "created_at": payment.created_at
        })

    return {
        "customer_id": current_user.user_id,
        "customer_name": current_user.name,
        "total_payments": len(result),
        "payments": result
    }


@router.get("/my-payments/{payment_id}")
def get_my_payment_details(
    payment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Only customers can view payment details
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can view payment details"
        )

    # Find payment belonging to the logged-in customer
    payment_record = (
        db.query(Payment, Booking, Service)
        .join(Booking, Payment.booking_id == Booking.booking_id)
        .join(Service, Booking.service_id == Service.service_id)
        .filter(
            Payment.payment_id == payment_id,
            Booking.user_id == current_user.user_id
        )
        .first()
    )

    if not payment_record:
        raise HTTPException(
            status_code=404,
            detail="Payment not found"
        )

    payment, booking, service = payment_record

    return {
        "payment_id": payment.payment_id,
        "booking_id": booking.booking_id,
        "service_name": service.service_name,
        "booking_status": booking.status,
        "amount": float(payment.amount),
        "payment_method": payment.payment_method,
        "payment_status": payment.payment_status,
        "transaction_id": payment.transaction_id,
        "paid_at": payment.paid_at,
        "created_at": payment.created_at
    }
