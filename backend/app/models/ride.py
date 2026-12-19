
from sqlalchemy import (
    Column,
    BigInteger,
    Integer,
    Enum,
    Numeric,
    ForeignKey
)

from app.database import Base


class RideDetail(Base):
    __tablename__ = "ride_details"

    ride_id = Column(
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

    ride_type = Column(
        Enum("bike", "auto", "car"),
        nullable=False
    )

    passenger_count = Column(
    Integer,
    nullable=False,
    default=1
)

    distance_km = Column(
        Numeric(8, 2),
        nullable=True
    )

    fare = Column(
        Numeric(10, 2),
        nullable=False
    )

