
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.customer_wallet import (
    CustomerWallet,
    CustomerWalletTransaction
)


router = APIRouter(
    prefix="/customer-wallet",
    tags=["Customer Wallet"]
)


def get_customer_wallet(
    current_user: User,
    db: Session
):
    # Only customers can access customer wallets
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can access this wallet"
        )

    wallet = db.query(CustomerWallet).filter(
        CustomerWallet.user_id == current_user.user_id
    ).first()

    if not wallet:
        raise HTTPException(
            status_code=404,
            detail="Customer wallet not found"
        )

    return wallet


# View customer wallet balance
@router.get("/my-wallet")
def get_my_wallet(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    wallet = get_customer_wallet(current_user, db)

    return {
        "message": "Customer wallet retrieved successfully",
        "wallet_id": wallet.wallet_id,
        "customer_id": wallet.user_id,
        "balance": str(wallet.balance)
    }


# View customer wallet transaction history
@router.get("/transactions")
def get_wallet_transactions(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    wallet = get_customer_wallet(current_user, db)

    query = db.query(CustomerWalletTransaction).filter(
        CustomerWalletTransaction.wallet_id == wallet.wallet_id
    )

    total_transactions = query.count()

    transactions = (
        query
        .order_by(CustomerWalletTransaction.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {
        "message": "Customer wallet transactions retrieved successfully",
        "total_transactions": total_transactions,
        "page": page,
        "page_size": page_size,
        "transactions": [
            {
                "transaction_id": transaction.transaction_id,
                "booking_id": transaction.booking_id,
                "payment_id": transaction.payment_id,
                "related_transaction_id": transaction.related_transaction_id,
                "transaction_type": transaction.transaction_type,
                "amount": str(transaction.amount),
                "transaction_status": transaction.transaction_status,
                "description": transaction.description,
                "created_at": transaction.created_at
            }
            for transaction in transactions
        ]
    }
