
from sqlalchemy import (
    Column,
    BigInteger,
    Enum,
    TIMESTAMP,
    ForeignKey,
    UniqueConstraint
)
from sqlalchemy.sql import func

from app.database import Base


class BookingRequest(Base):
    __tablename__ = "booking_requests"

    __table_args__ = (
        UniqueConstraint(
            "booking_id",
            "partner_id",
            name="unique_booking_partner"
        ),
    )

    request_id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    booking_id = Column(
        BigInteger,
        ForeignKey("bookings.booking_id"),
        nullable=False
    )

    partner_id = Column(
        BigInteger,
        ForeignKey("partners.partner_id"),
        nullable=False
    )

    status = Column(
        Enum("pending", "accepted", "rejected"),
        default="pending"
    )

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )
