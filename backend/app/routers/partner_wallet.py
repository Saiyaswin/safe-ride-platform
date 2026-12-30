
from datetime import date, datetime, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.partner import Partner
from app.models.wallet import PartnerWallet, WalletTransaction


router = APIRouter(
    prefix="/partner-wallet",
    tags=["Partners"]
)


# --------------------------------------------------
# HELPER: GET LOGGED-IN PARTNER WALLET
# --------------------------------------------------

def get_partner_wallet(
    current_user: User,
    db: Session
):
    if current_user.role != "partner":
        raise HTTPException(
            status_code=403,
            detail="Only partners can access this wallet"
        )

    partner = db.query(Partner).filter(
        Partner.user_id == current_user.user_id
    ).first()

    if not partner:
        raise HTTPException(
            status_code=404,
            detail="Partner profile not found"
        )

    wallet = db.query(PartnerWallet).filter(
        PartnerWallet.partner_id == partner.partner_id
    ).first()

    if not wallet:
        raise HTTPException(
            status_code=404,
            detail="Wallet not found. Please contact the administrator."
        )

    return wallet


# --------------------------------------------------
# PARTNER: VIEW WALLET BALANCE
# --------------------------------------------------

@router.get("/my-wallet")
def get_my_wallet(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    wallet = get_partner_wallet(current_user, db)

    return {
        "message": "Wallet details retrieved successfully",
        "wallet_id": wallet.wallet_id,
        "partner_id": wallet.partner_id,
        "pending_balance": str(wallet.pending_balance),
        "available_balance": str(wallet.available_balance),
        "total_balance": str(
            wallet.pending_balance + wallet.available_balance
        )
    }


# --------------------------------------------------
# PARTNER: WALLET EARNINGS SUMMARY
# --------------------------------------------------

@router.get("/earnings-summary")
def get_earnings_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    wallet = get_partner_wallet(current_user, db)

    now = datetime.now()

    # Start of today
    today_start = now.replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0
    )

    # Start of current week (Monday)
    week_start = today_start - timedelta(
        days=today_start.weekday()
    )

    # Start of current month
    month_start = today_start.replace(day=1)

    periods = {
        "today": today_start,
        "this_week": week_start,
        "this_month": month_start
    }

    def calculate_summary(start_date):

        transactions = (
            db.query(WalletTransaction)
            .filter(
                WalletTransaction.wallet_id == wallet.wallet_id,
                WalletTransaction.transaction_type == "payment_received",
                WalletTransaction.created_at >= start_date,
                WalletTransaction.created_at <= now
            )
            .all()
        )

        pending_amount = Decimal("0.00")
        completed_amount = Decimal("0.00")

        pending_count = 0
        completed_count = 0

        for transaction in transactions:

            amount = Decimal(str(transaction.amount))

            if transaction.transaction_status == "pending":
                pending_amount += amount
                pending_count += 1

            elif transaction.transaction_status == "completed":
                completed_amount += amount
                completed_count += 1

        return {
            "pending_payment_amount": str(pending_amount),
            "completed_received_amount": str(completed_amount),
            "pending_transaction_count": pending_count,
            "completed_transaction_count": completed_count,
            "total_transaction_count": (
                pending_count + completed_count
            )
        }

    summary = {
        period: calculate_summary(start_date)
        for period, start_date in periods.items()
    }

    return {
        "message": "Wallet transaction summary retrieved successfully",
        "partner_id": wallet.partner_id,
        "currency": "INR",
        "summary": summary
    }


# --------------------------------------------------
# PARTNER: VIEW WALLET TRANSACTION HISTORY
# WITH DATE FILTERING AND PAGINATION
# --------------------------------------------------

@router.get("/transactions")
def get_wallet_transactions(
    start_date: date | None = Query(
        default=None,
        description="Filter transactions from this date (YYYY-MM-DD)"
    ),
    end_date: date | None = Query(
        default=None,
        description="Filter transactions up to this date (YYYY-MM-DD)"
    ),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    wallet = get_partner_wallet(current_user, db)

    # Validate date range
    if start_date and end_date and end_date < start_date:
        raise HTTPException(
            status_code=400,
            detail="End date cannot be earlier than start date"
        )

    query = db.query(WalletTransaction).filter(
        WalletTransaction.wallet_id == wallet.wallet_id
    )

    # Apply start date filter
    if start_date:
        start_datetime = datetime.combine(
            start_date,
            datetime.min.time()
        )

        query = query.filter(
            WalletTransaction.created_at >= start_datetime
        )

    # Apply end date filter (inclusive)
    if end_date:
        end_datetime = datetime.combine(
            end_date + timedelta(days=1),
            datetime.min.time()
        )

        query = query.filter(
            WalletTransaction.created_at < end_datetime
        )

    total_transactions = query.count()

    transactions = (
        query
        .order_by(WalletTransaction.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {
        "message": "Wallet transaction history retrieved successfully",
        "partner_id": wallet.partner_id,
        "total_transactions": total_transactions,
        "page": page,
        "page_size": page_size,
        "start_date": start_date,
        "end_date": end_date,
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
