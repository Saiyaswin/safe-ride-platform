
from sqlalchemy import (
    Column,
    Integer,
    BigInteger,
    String,
    Boolean,
    TIMESTAMP,
    ForeignKey
)
from sqlalchemy.sql import func

from app.database import Base


class Service(Base):
    __tablename__ = "services"

    service_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    service_name = Column(
        String(100),
        unique=True,
        nullable=False
    )

    description = Column(
        String(255),
        nullable=True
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


class PartnerService(Base):
    __tablename__ = "partner_services"

    partner_id = Column(
        BigInteger,
        ForeignKey("partners.partner_id"),
        primary_key=True
    )

    service_id = Column(
        Integer,
        ForeignKey("services.service_id"),
        primary_key=True
    )

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )
