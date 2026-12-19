
from sqlalchemy import (
    Column,
    BigInteger,
    Integer,
    String,
    Enum,
    DateTime,
    Numeric,
    TIMESTAMP,
    ForeignKey
)
from sqlalchemy.sql import func

from app.database import Base


class Booking(Base):
    __tablename__ = "bookings"

    booking_id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    user_id = Column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False
    )

    partner_id = Column(
        BigInteger,
        ForeignKey("partners.partner_id"),
        nullable=True
    )

    service_id = Column(
        Integer,
        ForeignKey("services.service_id"),
        nullable=False
    )

    pickup_address = Column(String(255), nullable=True)
    drop_address = Column(String(255), nullable=True)

    status = Column(
    Enum(
        "pending",
        "accepted",
        "in_progress",
        "completed",
        "cancelled"
    ),
    nullable=False,
    default="pending"
)

    scheduled_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    total_amount = Column(
        Numeric(10, 2),
        default=0.00
    )

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )
