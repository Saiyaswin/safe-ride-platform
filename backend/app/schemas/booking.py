
from pydantic import BaseModel, Field
from typing import Literal


# Ride Booking
class RideBookingCreate(BaseModel):
    service_id: int = Field(ge=1, le=3)

    pickup_address: str = Field(
        min_length=3,
        max_length=255
    )

    drop_address: str = Field(
        min_length=3,
        max_length=255
    )

    ride_type: Literal["bike", "auto", "car"]

    passenger_count: int = Field(
        default=1,
        ge=1,
        le=6
    )

    distance_km: float = Field(
        gt=0,
        le=1000
    )


# General Booking Response
class BookingResponse(BaseModel):
    booking_id: int
    user_id: int
    service_id: int
    pickup_address: str
    drop_address: str
    status: str
    total_amount: float


# Parcel Booking
class ParcelBookingCreate(BaseModel):
    service_id: Literal[4] = 4

    pickup_address: str = Field(
        min_length=3,
        max_length=255
    )

    drop_address: str = Field(
        min_length=3,
        max_length=255
    )

    sender_name: str = Field(
        min_length=2,
        max_length=100
    )

    sender_phone: str = Field(
        min_length=10,
        max_length=15
    )

    receiver_name: str = Field(
        min_length=2,
        max_length=100
    )

    receiver_phone: str = Field(
        min_length=10,
        max_length=15
    )

    parcel_type: str = Field(
        min_length=2,
        max_length=50
    )

    description: str | None = Field(
        default=None,
        max_length=255
    )

    weight_kg: float = Field(
        gt=0,
        le=1000
    )

    delivery_notes: str | None = Field(
        default=None,
        max_length=1000
    )


# Food Order Item
class FoodOrderItemCreate(BaseModel):
    menu_item_id: int = Field(gt=0)

    quantity: int = Field(
        gt=0,
        le=50
    )


# Food Booking
class FoodBookingCreate(BaseModel):
    service_id: Literal[5] = 5

    restaurant_id: int = Field(gt=0)

    drop_address: str = Field(
        min_length=3,
        max_length=255
    )

    items: list[FoodOrderItemCreate] = Field(
        min_length=1,
        max_length=50
    )

    instructions: str | None = Field(
        default=None,
        max_length=1000
    )
