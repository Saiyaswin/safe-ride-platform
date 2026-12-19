
from sqlalchemy import (
    Column,
    BigInteger,
    String,
    Text,
    Numeric,
    TIMESTAMP,
    ForeignKey,
    CheckConstraint
)
from sqlalchemy.sql import func

from app.database import Base


class ParcelDetail(Base):
    __tablename__ = "parcel_details"
    __table_args__ = (
        CheckConstraint("weight_kg > 0", name="chk_parcel_weight"),
    )

    parcel_id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    booking_id = Column(
        BigInteger,
        ForeignKey("bookings.booking_id"),
        nullable=False,
        unique=True
    )

    sender_name = Column(String(100), nullable=False)
    sender_phone = Column(String(15), nullable=False)

    receiver_name = Column(String(100), nullable=False)
    receiver_phone = Column(String(15), nullable=False)

    parcel_type = Column(String(50), nullable=False)
    description = Column(String(255), nullable=True)

    weight_kg = Column(
        Numeric(8, 2),
        nullable=False
    )

    delivery_notes = Column(Text, nullable=True)

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )
