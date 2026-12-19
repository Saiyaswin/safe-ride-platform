
from sqlalchemy import (
    Column,
    BigInteger,
    Numeric,
    Enum,
    String,
    TIMESTAMP,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint,
)
from sqlalchemy.sql import func

from app.database import Base


class CustomerWallet(Base):
    __tablename__ = "customer_wallets"

    __table_args__ = (
        CheckConstraint(
            "balance >= 0",
            name="chk_customer_wallet_balance"
        ),
    )

    wallet_id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    user_id = Column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False,
        unique=True
    )

    balance = Column(
        Numeric(12, 2),
        nullable=False,
        default=0,
        server_default="0.00"
    )

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )

    updated_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp()
    )


class CustomerWalletTransaction(Base):
    __tablename__ = "customer_wallet_transactions"

    __table_args__ = (
        CheckConstraint(
            "amount > 0",
            name="chk_customer_wallet_transaction_amount"
        ),
        UniqueConstraint(
            "idempotency_key",
            name="uq_customer_wallet_idempotency"
        ),
        UniqueConstraint(
            "payment_id",
            name="uq_customer_wallet_payment"
        ),
    )

    transaction_id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    wallet_id = Column(
        BigInteger,
        ForeignKey("customer_wallets.wallet_id"),
        nullable=False
    )

    booking_id = Column(
        BigInteger,
        ForeignKey("bookings.booking_id"),
        nullable=True
    )

    payment_id = Column(
        BigInteger,
        ForeignKey("payments.payment_id"),
        nullable=True
    )

    related_transaction_id = Column(
        BigInteger,
        ForeignKey("customer_wallet_transactions.transaction_id"),
        nullable=True
    )

    idempotency_key = Column(
        String(150),
        nullable=False
    )

    transaction_type = Column(
        Enum(
            "top_up",
            "booking_payment",
            "refund"
        ),
        nullable=False
    )

    amount = Column(
        Numeric(12, 2),
        nullable=False
    )

    transaction_status = Column(
        Enum(
            "pending",
            "completed",
            "failed",
            "reversed"
        ),
        nullable=False,
        default="pending",
        server_default="pending"
    )

    description = Column(
        String(255),
        nullable=True
    )

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )
