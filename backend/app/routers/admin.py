
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.database import get_db
from app.models.user import User
from app.models.partner import Partner
from app.models.wallet import PartnerWallet
from app.models.notification import Notification
from app.core.dependencies import get_current_user
from app.schemas.admin import PartnerApproval, PartnerStatusUpdate


router = APIRouter(
    prefix="/admin",
    tags=["Admin"]
)


def verify_admin(current_user: User):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only administrators can perform this action"
        )


# --------------------------------------------------
# VIEW ALL PENDING PARTNER APPLICATIONS
# --------------------------------------------------

@router.get("/pending-partners")
def get_pending_partners(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    verify_admin(current_user)

    pending_partners = (
        db.query(Partner, User)
        .join(User, Partner.user_id == User.user_id)
        .filter(Partner.status == "pending")
        .all()
    )

    return {
        "total_pending": len(pending_partners),
        "partners": [
            {
                "partner_id": partner.partner_id,
                "user_id": user.user_id,
                "name": user.name,
                "email": user.email,
                "phone": user.phone,
                "date_of_birth": partner.date_of_birth,
                "current_location": partner.current_location,
                "license_number": partner.license_number,
                "status": partner.status,
                "is_verified": partner.is_verified
            }
            for partner, user in pending_partners
        ]
    }


# --------------------------------------------------
# APPROVE PARTNER AND CREATE WALLET
# --------------------------------------------------

@router.put("/partners/{partner_id}/approve")
def approve_partner(
    partner_id: int,
    approval_data: PartnerApproval,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    verify_admin(current_user)

    try:
        partner = (
            db.query(Partner)
            .filter(Partner.partner_id == partner_id)
            .with_for_update()
            .first()
        )

        if not partner:
            raise HTTPException(
                status_code=404,
                detail="Partner not found"
            )

        if not approval_data.is_approved:
            raise HTTPException(
                status_code=400,
                detail="Use the suspension endpoint to suspend a partner"
            )

        if partner.status == "suspended":
            raise HTTPException(
                status_code=400,
                detail="Suspended partner cannot be approved directly"
            )

        # Check whether this is a new approval
        newly_approved = not (
            partner.status == "active" and partner.is_verified
        )

        partner.is_verified = True
        partner.status = "active"

        # Check whether the partner already has a wallet
        wallet = (
            db.query(PartnerWallet)
            .filter(PartnerWallet.partner_id == partner.partner_id)
            .first()
        )

        # Create wallet only if one does not exist
        if not wallet:
            wallet = PartnerWallet(
                partner_id=partner.partner_id,
                pending_balance=0,
                available_balance=0
            )
            db.add(wallet)
            db.flush()

        # Create approval notification only for a new approval
        if newly_approved:
            notification = Notification(
                user_id=partner.user_id,
                notification_type="account_approved",
                title="Partner Account Approved",
                message=(
                    "Congratulations! Your partner account has been "
                    "approved. You can now access your partner "
                    "dashboard and start using the platform."
                ),
                is_read=False
            )

            db.add(notification)

        # Save approval, wallet and notification together
        db.commit()
        db.refresh(partner)
        db.refresh(wallet)

        return {
            "message": "Partner approved successfully and wallet is ready",
            "partner_id": partner.partner_id,
            "is_verified": partner.is_verified,
            "status": partner.status,
            "wallet_id": wallet.wallet_id,
            "pending_balance": str(wallet.pending_balance),
            "available_balance": str(wallet.available_balance),
            "notification_created": newly_approved
        }

    except HTTPException:
        db.rollback()
        raise

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not approve partner or create wallet"
        )


# --------------------------------------------------
# SUSPEND PARTNER
# --------------------------------------------------

@router.put("/partners/{partner_id}/status")
def update_partner_status(
    partner_id: int,
    status_data: PartnerStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    verify_admin(current_user)

    if status_data.status != "suspended":
        raise HTTPException(
            status_code=400,
            detail="Only suspension is supported by this endpoint"
        )

    try:
        partner = (
            db.query(Partner)
            .filter(Partner.partner_id == partner_id)
            .with_for_update()
            .first()
        )

        if not partner:
            raise HTTPException(
                status_code=404,
                detail="Partner not found"
            )

        # Avoid duplicate suspension notifications
        newly_suspended = partner.status != "suspended"

        partner.status = "suspended"
        partner.is_online = False
        partner.is_available = False

        # Notify partner only when newly suspended
        if newly_suspended:
            notification = Notification(
                user_id=partner.user_id,
                notification_type="account_suspended",
                title="Partner Account Suspended",
                message=(
                    "Your partner account has been suspended by the "
                    "administrator. Please contact platform support "
                    "for more information."
                ),
                is_read=False
            )

            db.add(notification)

        db.commit()
        db.refresh(partner)

        return {
            "message": "Partner suspended successfully",
            "partner_id": partner.partner_id,
            "status": partner.status,
            "is_online": partner.is_online,
            "is_available": partner.is_available,
            "notification_created": newly_suspended
        }

    except HTTPException:
        db.rollback()
        raise

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not suspend partner"
        )
