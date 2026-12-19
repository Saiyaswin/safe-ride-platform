from sqlalchemy import (
    Column,
    BigInteger,
    String,
    Date,
    Boolean,
    Enum,
    TIMESTAMP,
    ForeignKey
)
from sqlalchemy.sql import func

from app.database import Base


class Partner(Base):
    __tablename__ = "partners"

    partner_id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    user_id = Column(
        BigInteger,
        ForeignKey("users.user_id", name="fk_partners_users"),
        nullable=False,
        unique=True
    )

    date_of_birth = Column(
        Date,
        nullable=False
    )

    current_location = Column(
        String(255),
        nullable=False
    )

    license_number = Column(
        String(50),
        unique=True,
        nullable=True
    )

    is_verified = Column(
        Boolean,
        default=False
    )

    is_online = Column(
        Boolean,
        default=False
    )

    is_available = Column(
        Boolean,
        default=False
    )

    status = Column(
        Enum("pending", "active", "suspended"),
        default="pending"
    )

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )
