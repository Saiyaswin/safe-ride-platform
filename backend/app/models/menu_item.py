from sqlalchemy import (
    Column, BigInteger, String, Numeric, Boolean,
    TIMESTAMP, ForeignKey, CheckConstraint
)
from sqlalchemy.sql import func

from app.database import Base


class MenuItem(Base):
    __tablename__ = "menu_items"

    __table_args__ = (
        CheckConstraint("price >= 0", name="chk_menu_item_price"),
    )

    menu_item_id = Column(
        BigInteger, primary_key=True, autoincrement=True
    )

    restaurant_id = Column(
        BigInteger,
        ForeignKey("restaurants.restaurant_id"),
        nullable=False
    )

    name = Column(String(150), nullable=False)
    description = Column(String(255), nullable=True)
    price = Column(Numeric(10, 2), nullable=False)
    is_available = Column(Boolean, default=True)

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )