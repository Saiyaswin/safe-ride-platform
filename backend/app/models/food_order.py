
from sqlalchemy import (
    Column,
    BigInteger,
    Integer,
    Numeric,
    Text,
    TIMESTAMP,
    ForeignKey,
    CheckConstraint
)
from sqlalchemy.sql import func

from app.database import Base


class FoodOrder(Base):
    __tablename__ = "food_orders"

    __table_args__ = (
        CheckConstraint("subtotal >= 0", name="chk_food_subtotal"),
        CheckConstraint("tax >= 0", name="chk_food_tax"),
        CheckConstraint("delivery_fee >= 0", name="chk_food_delivery_fee"),
    )

    food_order_id = Column(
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

    restaurant_id = Column(
        BigInteger,
        ForeignKey("restaurants.restaurant_id"),
        nullable=False
    )

    subtotal = Column(
        Numeric(10, 2),
        nullable=False,
        default=0.00
    )

    tax = Column(
        Numeric(10, 2),
        nullable=False,
        default=0.00
    )

    delivery_fee = Column(
        Numeric(10, 2),
        nullable=False,
        default=0.00
    )

    instructions = Column(Text, nullable=True)

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )


class FoodOrderItem(Base):
    __tablename__ = "food_order_items"

    __table_args__ = (
        CheckConstraint("quantity > 0", name="chk_food_item_quantity"),
        CheckConstraint("unit_price >= 0", name="chk_food_item_price"),
    )

    food_order_item_id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    food_order_id = Column(
        BigInteger,
        ForeignKey("food_orders.food_order_id"),
        nullable=False
    )

    menu_item_id = Column(
        BigInteger,
        ForeignKey("menu_items.menu_item_id"),
        nullable=False
    )

    quantity = Column(Integer, nullable=False)

    unit_price = Column(Numeric(10, 2), nullable=False)

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )
