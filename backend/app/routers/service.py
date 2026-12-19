
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.database import get_db
from app.models.user import User
from app.models.partner import Partner
from app.models.service import Service, PartnerService
from app.schemas.service import PartnerServiceRegister
from app.core.dependencies import get_current_user


router = APIRouter(
    prefix="/partner-services",
    tags=["Partner Services"]
)


# Helper: Get active and verified partner
def get_active_partner(
    current_user: User,
    db: Session
):
    if current_user.role != "partner":
        raise HTTPException(
            status_code=403,
            detail="Only partners can manage services"
        )

    partner = db.query(Partner).filter(
        Partner.user_id == current_user.user_id
    ).first()

    if not partner:
        raise HTTPException(
            status_code=404,
            detail="Partner profile not found"
        )

    if partner.status != "active" or not partner.is_verified:
        raise HTTPException(
            status_code=403,
            detail="Your partner account is not active or verified. Please wait for admin approval."
        )

    return partner


# View Available Services
@router.get("/available-services")
def get_available_services(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    get_active_partner(current_user, db)

    services = db.query(Service).filter(
        Service.is_active.is_(True)
    ).order_by(Service.service_id).all()

    return {
        "total_services": len(services),
        "services": [
            {
                "service_id": service.service_id,
                "service_name": service.service_name,
                "description": service.description
            }
            for service in services
        ]
    }


# Select Services
@router.post("/select")
def select_services(
    service_data: PartnerServiceRegister,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    partner = get_active_partner(current_user, db)

    # Remove duplicates while preserving order
    service_ids = list(dict.fromkeys(service_data.service_ids))

    if not service_ids:
        raise HTTPException(
            status_code=400,
            detail="Select at least one service"
        )

    if any(service_id <= 0 for service_id in service_ids):
        raise HTTPException(
            status_code=400,
            detail="Service IDs must be positive integers"
        )

    # Validate requested services
    services = db.query(Service).filter(
        Service.service_id.in_(service_ids),
        Service.is_active.is_(True)
    ).all()

    if len(services) != len(service_ids):
        raise HTTPException(
            status_code=400,
            detail="One or more service IDs are invalid or inactive"
        )

    # Get existing selections
    existing = db.query(PartnerService).filter(
        PartnerService.partner_id == partner.partner_id
    ).all()

    existing_ids = {
        item.service_id for item in existing
    }

    # Prepare only new selections
    new_selections = [
        PartnerService(
            partner_id=partner.partner_id,
            service_id=service_id
        )
        for service_id in service_ids
        if service_id not in existing_ids
    ]

    if not new_selections:
        return {
            "message": "All selected services are already registered",
            "partner_id": partner.partner_id,
            "service_ids": service_ids
        }

    try:
        db.add_all(new_selections)
        db.commit()

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="One or more service selections already exist or conflict with database records"
        )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to save selected services"
        )

    return {
        "message": "Services selected successfully",
        "partner_id": partner.partner_id,
        "service_ids": service_ids
    }


# View My Selected Services
@router.get("/my-services")
def get_my_services(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    partner = get_active_partner(current_user, db)

    selected_services = (
        db.query(Service)
        .join(
            PartnerService,
            Service.service_id == PartnerService.service_id
        )
        .filter(
            PartnerService.partner_id == partner.partner_id
        )
        .order_by(Service.service_id)
        .all()
    )

    return {
        "partner_id": partner.partner_id,
        "partner_name": current_user.name,
        "total_services": len(selected_services),
        "services": [
            {
                "service_id": service.service_id,
                "service_name": service.service_name,
                "description": service.description,
                "is_active": service.is_active
            }
            for service in selected_services
        ]
    }


# Remove Selected Service
@router.delete("/{service_id}")
def remove_service(
    service_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    partner = get_active_partner(current_user, db)

    if service_id <= 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid service ID"
        )

    selection = db.query(PartnerService).filter(
        PartnerService.partner_id == partner.partner_id,
        PartnerService.service_id == service_id
    ).first()

    if not selection:
        raise HTTPException(
            status_code=404,
            detail="This service is not selected in your account"
        )

    try:
        db.delete(selection)
        db.commit()

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to remove selected service"
        )

    return {
        "message": "Service removed successfully",
        "partner_id": partner.partner_id,
        "service_id": service_id
    }
