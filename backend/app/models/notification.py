
from sqlalchemy import (
    Column,
    BigInteger,
    String,
    Enum,
    Boolean,
    TIMESTAMP,
    ForeignKey,
    func
)

from app.database import Base


class Notification(Base):
    __tablename__ = "notifications"

    notification_id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    user_id = Column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    booking_id = Column(
        BigInteger,
        ForeignKey("bookings.booking_id"),
        nullable=True
    )

    notification_type = Column(
        Enum(
            "booking_request",
            "booking_accepted",
            "booking_cancelled",
            "booking_completed",
            "payment_update",
            "account_approved",
            "account_suspended",
            "rating_received",
            "password_changed",
            name="notification_type"
        ),
        nullable=False
    )

    title = Column(
        String(150),
        nullable=False
    )

    message = Column(
        String(500),
        nullable=False
    )

    is_read = Column(
        Boolean,
        nullable=False,
        default=False
    )

    created_at = Column(
        TIMESTAMP,
        nullable=False,
        server_default=func.current_timestamp()
    )
