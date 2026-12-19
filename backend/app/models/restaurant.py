
from sqlalchemy import (
    Column, BigInteger, String, Boolean, TIMESTAMP
)
from sqlalchemy.sql import func

from app.database import Base


class Restaurant(Base):
    __tablename__ = "restaurants"

    restaurant_id = Column(
        BigInteger, primary_key=True, autoincrement=True
    )

    name = Column(String(150), nullable=False)
    cuisine_type = Column(String(100), nullable=True)
    address = Column(String(255), nullable=False)
    phone = Column(String(15), nullable=False, unique=True)

    is_active = Column(Boolean, default=True)

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )
