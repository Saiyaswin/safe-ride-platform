
from sqlalchemy import (
    Column,
    BigInteger,
    Integer,
    Text,
    TIMESTAMP,
    ForeignKey,
    CheckConstraint
)
from sqlalchemy.sql import func

from app.database import Base


class Rating(Base):
    __tablename__ = "ratings"

    __table_args__ = (
        CheckConstraint("rating BETWEEN 1 AND 5", name="chk_rating_value"),
    )

    rating_id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    booking_id = Column(
        BigInteger,
        ForeignKey("bookings.booking_id"),
        unique=True,
        nullable=False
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

    rating = Column(Integer, nullable=False)

    review = Column(Text, nullable=True)

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )
