
from sqlalchemy import (
    Column,
    BigInteger,
    Integer,
    String,
    Enum,
    Boolean,
    TIMESTAMP,
    ForeignKey,
    CheckConstraint
)
from sqlalchemy.sql import func

from app.database import Base


class Vehicle(Base):
    __tablename__ = "vehicles"

    __table_args__ = (
        CheckConstraint(
            "capacity >= 1",
            name="chk_vehicle_capacity"
        ),
    )

    vehicle_id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    partner_id = Column(
        BigInteger,
        ForeignKey("partners.partner_id"),
        nullable=False
    )

    vehicle_type = Column(
        Enum("bike", "auto", "car", "van"),
        nullable=False
    )

    vehicle_rto_number = Column(
        String(20),
        unique=True,
        nullable=False
    )

    vehicle_model = Column(
        String(100),
        nullable=False
    )

    capacity = Column(
        Integer,
        nullable=False,
        default=1,
        server_default="1"
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="1"
    )

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )
