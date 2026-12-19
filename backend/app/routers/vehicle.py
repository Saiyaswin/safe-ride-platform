
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models.user import User
from app.models.partner import Partner
from app.models.vehicle import Vehicle
from app.schemas.vehicle import VehicleRegister, VehicleUpdate
from app.core.dependencies import get_current_user


router = APIRouter(
    prefix="/vehicles",
    tags=["Vehicles"]
)


# Helper: Get active and verified partner
def get_active_partner(
    current_user: User,
    db: Session
):
    if current_user.role != "partner":
        raise HTTPException(
            status_code=403,
            detail="Only partners can manage vehicles"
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


# Register Vehicle
@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED
)
def register_vehicle(
    vehicle_data: VehicleRegister,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    partner = get_active_partner(current_user, db)

    existing_vehicle = db.query(Vehicle).filter(
        Vehicle.vehicle_rto_number ==
        vehicle_data.vehicle_rto_number
    ).first()

    if existing_vehicle:
        raise HTTPException(
            status_code=409,
            detail="Vehicle registration number already exists"
        )

    new_vehicle = Vehicle(
        partner_id=partner.partner_id,
        vehicle_type=vehicle_data.vehicle_type,
        vehicle_rto_number=vehicle_data.vehicle_rto_number,
        vehicle_model=vehicle_data.vehicle_model,
        capacity=vehicle_data.capacity,
        is_active=True
    )

    try:
        db.add(new_vehicle)
        db.commit()
        db.refresh(new_vehicle)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Vehicle registration number already exists"
        )

    return {
        "message": "Vehicle registered successfully",
        "vehicle_id": new_vehicle.vehicle_id,
        "partner_id": new_vehicle.partner_id,
        "vehicle_type": new_vehicle.vehicle_type,
        "vehicle_rto_number": new_vehicle.vehicle_rto_number,
        "vehicle_model": new_vehicle.vehicle_model,
        "capacity": new_vehicle.capacity,
        "is_active": new_vehicle.is_active
    }


# View My Vehicles
@router.get("/my-vehicles")
def get_my_vehicles(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    partner = get_active_partner(current_user, db)

    vehicles = db.query(Vehicle).filter(
        Vehicle.partner_id == partner.partner_id
    ).all()

    return {
        "partner_id": partner.partner_id,
        "partner_name": current_user.name,
        "total_vehicles": len(vehicles),
        "vehicles": [
            {
                "vehicle_id": vehicle.vehicle_id,
                "vehicle_type": vehicle.vehicle_type,
                "vehicle_rto_number": vehicle.vehicle_rto_number,
                "vehicle_model": vehicle.vehicle_model,
                "capacity": vehicle.capacity,
                "is_active": vehicle.is_active
            }
            for vehicle in vehicles
        ]
    }


# Update Vehicle
@router.put("/{vehicle_id}")
def update_vehicle(
    vehicle_id: int,
    vehicle_data: VehicleUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    partner = get_active_partner(current_user, db)

    vehicle = db.query(Vehicle).filter(
        Vehicle.vehicle_id == vehicle_id,
        Vehicle.partner_id == partner.partner_id
    ).first()

    if not vehicle:
        raise HTTPException(
            status_code=404,
            detail="Vehicle not found in your account"
        )

    update_data = vehicle_data.model_dump(
        exclude_unset=True
    )

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="Provide at least one field to update"
        )

    for field, value in update_data.items():
        if value is None:
            raise HTTPException(
                status_code=400,
                detail=f"{field} cannot be null"
            )

    if "vehicle_rto_number" in update_data:
        existing_vehicle = db.query(Vehicle).filter(
            Vehicle.vehicle_rto_number ==
            update_data["vehicle_rto_number"],
            Vehicle.vehicle_id != vehicle_id
        ).first()

        if existing_vehicle:
            raise HTTPException(
                status_code=409,
                detail="Vehicle registration number already exists"
            )

    try:
        for field, value in update_data.items():
            setattr(vehicle, field, value)

        db.commit()
        db.refresh(vehicle)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Vehicle registration number already exists"
        )

    return {
        "message": "Vehicle updated successfully",
        "vehicle_id": vehicle.vehicle_id,
        "partner_id": vehicle.partner_id,
        "vehicle_type": vehicle.vehicle_type,
        "vehicle_rto_number": vehicle.vehicle_rto_number,
        "vehicle_model": vehicle.vehicle_model,
        "capacity": vehicle.capacity,
        "is_active": vehicle.is_active
    }


# Deactivate Vehicle
@router.delete("/{vehicle_id}")
def deactivate_vehicle(
    vehicle_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    partner = get_active_partner(current_user, db)

    vehicle = db.query(Vehicle).filter(
        Vehicle.vehicle_id == vehicle_id,
        Vehicle.partner_id == partner.partner_id
    ).first()

    if not vehicle:
        raise HTTPException(
            status_code=404,
            detail="Vehicle not found in your account"
        )

    if not vehicle.is_active:
        raise HTTPException(
            status_code=400,
            detail="Vehicle is already inactive"
        )

    vehicle.is_active = False

    db.commit()
    db.refresh(vehicle)

    return {
        "message": "Vehicle deactivated successfully",
        "vehicle_id": vehicle.vehicle_id,
        "is_active": vehicle.is_active
    }
