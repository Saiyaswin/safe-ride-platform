
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from pydantic import BaseModel

from app.database import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.booking import Booking
from app.models.payment import Payment
from app.models.notification import Notification


router = APIRouter(
    prefix="/payments",
    tags=["Payments"]
)


class PaymentCreate(BaseModel):
    payment_method: Literal["upi", "cash", "card", "wallet"]


@router.post("/create/{booking_id}")
def create_payment(
    booking_id: int,
    payment_data: PaymentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Only customers can create payments
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can create payments"
        )

    try:
        # Lock the booking to prevent concurrent payment creation
        # and coordinate with booking cancellation.
        booking = db.query(Booking).filter(
            Booking.booking_id == booking_id,
            Booking.user_id == current_user.user_id
        ).with_for_update().first()

        if not booking:
            raise HTTPException(
                status_code=404,
                detail="Booking not found"
            )

        # Prevent payment for cancelled bookings
        if booking.status == "cancelled":
            raise HTTPException(
                status_code=400,
                detail="Cannot create payment for cancelled booking"
            )

        # Prevent duplicate payment records
        existing_payment = db.query(Payment).filter(
            Payment.booking_id == booking_id
        ).first()

        if existing_payment:
            raise HTTPException(
                status_code=409,
                detail="Payment record already exists for this booking"
            )

        # Create pending payment
        new_payment = Payment(
            booking_id=booking.booking_id,
            amount=booking.total_amount,
            payment_method=payment_data.payment_method,
            payment_status="pending"
        )

        db.add(new_payment)
        db.flush()

        # Create payment initiated notification
        notification = Notification(
            user_id=current_user.user_id,
            booking_id=booking.booking_id,
            notification_type="payment_update",
            title="Payment Initiated",
            message=(
                f"Your payment of ₹{new_payment.amount} for booking "
                f"#{booking.booking_id} has been initiated using "
                f"{payment_data.payment_method.upper()}. "
                "The payment is currently pending confirmation."
            ),
            is_read=False
        )

        db.add(notification)

        # Save payment and notification together
        db.commit()
        db.refresh(new_payment)

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Payment record already exists for this booking"
        )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Something went wrong while creating the payment"
        )

    return {
        "message": "Payment record created successfully",
        "payment_id": new_payment.payment_id,
        "booking_id": new_payment.booking_id,
        "amount": float(new_payment.amount),
        "payment_method": new_payment.payment_method,
        "payment_status": new_payment.payment_status,
        "notification_created": True
    }
