
from sqlalchemy import (
    Column,
    BigInteger,
    String,
    Enum,
    TIMESTAMP,
    Boolean,
    DateTime
)
from sqlalchemy.sql import func

from app.database import Base


class User(Base):
    __tablename__ = "users"

    user_id = Column(BigInteger, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    phone = Column(String(15), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)

    role = Column(
        Enum("customer", "partner", "admin"),
        nullable=False,
        default="customer"
    )

    address = Column(String(255), nullable=True)

    email_verified = Column(
        Boolean,
        nullable=False,
        default=False
    )

    email_verified_at = Column(
        DateTime,
        nullable=True
    )

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )
