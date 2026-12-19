
from sqlalchemy import (
    Column,
    BigInteger,
    Numeric,
    Enum,
    String,
    DateTime,
    TIMESTAMP,
    ForeignKey,
    CheckConstraint
)
from sqlalchemy.sql import func

from app.database import Base


class Payment(Base):
    __tablename__ = "payments"

    __table_args__ = (
        CheckConstraint("amount >= 0", name="chk_payment_amount"),
    )

    payment_id = Column(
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

    amount = Column(
        Numeric(10, 2),
        nullable=False
    )

    payment_method = Column(
        Enum("upi", "cash", "card", "wallet"),
        nullable=False
    )

    payment_status = Column(
        Enum("pending", "successful", "failed", "refunded"),
        default="pending"
    )

    transaction_id = Column(
        String(150),
        unique=True,
        nullable=True
    )

    paid_at = Column(
        DateTime,
        nullable=True
    )

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )
