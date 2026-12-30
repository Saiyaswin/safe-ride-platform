from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func

from app.database import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.partner import Partner
from app.models.booking import Booking
from app.models.rating import Rating
from app.models.service import Service
from app.models.notification import Notification

from app.schemas.rating import RatingCreate, RatingResponse

router = APIRouter(prefix="/ratings", tags=["Ratings"])


# --------------------------------------------------
# CUSTOMER: CREATE RATING
# --------------------------------------------------

@router.post("/bookings/{booking_id}", response_model=RatingResponse)
def create_rating(
    booking_id: int,
    rating_data: RatingCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can submit ratings"
        )

    # Lock the booking row so simultaneous rating requests for the same
    # booking are serialized before checking whether a rating already exists.
    booking = db.query(Booking).filter(
        Booking.booking_id == booking_id,
        Booking.user_id == current_user.user_id
    ).with_for_update().first()

    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    if booking.status != "completed":
        raise HTTPException(
            status_code=400,
            detail="Only completed bookings can be rated"
        )

    if not booking.partner_id:
        raise HTTPException(
            status_code=400,
            detail="This booking does not have an assigned partner"
        )

    partner = db.query(Partner).filter(
        Partner.partner_id == booking.partner_id
    ).first()

    if not partner:
        raise HTTPException(
            status_code=404,
            detail="Assigned partner not found"
        )

    existing_rating = db.query(Rating).filter(
        Rating.booking_id == booking_id
    ).first()

    if existing_rating:
        raise HTTPException(
            status_code=409,
            detail="This booking has already been rated"
        )

    new_rating = Rating(
        booking_id=booking.booking_id,
        user_id=current_user.user_id,
        partner_id=booking.partner_id,
        rating=rating_data.rating,
        review=rating_data.review
    )

    new_notification = Notification(
        user_id=partner.user_id,
        booking_id=booking.booking_id,
        notification_type="rating_received",
        title="New Customer Review",
        message=(
            f"You received a {rating_data.rating}-star rating "
            f"for booking #{booking.booking_id}."
        )
    )

    db.add(new_rating)
    db.add(new_notification)

    try:
        db.commit()
        db.refresh(new_rating)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This booking has already been rated"
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Something went wrong while creating the rating"
        )

    return new_rating


# --------------------------------------------------
# CUSTOMER: VIEW OWN RATINGS
# --------------------------------------------------

@router.get("/my-ratings")
def get_my_ratings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can view ratings"
        )

    ratings = db.query(Rating).filter(
        Rating.user_id == current_user.user_id
    ).order_by(Rating.created_at.desc()).all()

    return {
        "customer_id": current_user.user_id,
        "customer_name": current_user.name,
        "total_ratings": len(ratings),
        "ratings": [
            {
                "rating_id": item.rating_id,
                "booking_id": item.booking_id,
                "partner_id": item.partner_id,
                "rating": item.rating,
                "review": item.review,
                "created_at": item.created_at
            }
            for item in ratings
        ]
    }


# --------------------------------------------------
# CUSTOMER: UPDATE RATING
# --------------------------------------------------

@router.put("/{rating_id}")
def update_rating(
    rating_id: int,
    rating_data: RatingCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can update ratings"
        )

    existing_rating = db.query(Rating).filter(
        Rating.rating_id == rating_id,
        Rating.user_id == current_user.user_id
    ).first()

    if not existing_rating:
        raise HTTPException(status_code=404, detail="Rating not found")

    existing_rating.rating = rating_data.rating
    existing_rating.review = rating_data.review

    try:
        db.commit()
        db.refresh(existing_rating)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Something went wrong while updating the rating"
        )

    return {
        "message": "Rating updated successfully",
        "rating_id": existing_rating.rating_id,
        "booking_id": existing_rating.booking_id,
        "rating": existing_rating.rating,
        "review": existing_rating.review,
        "created_at": existing_rating.created_at
    }


# --------------------------------------------------
# CUSTOMER: DELETE RATING
# --------------------------------------------------

@router.delete("/{rating_id}")
def delete_rating(
    rating_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can delete ratings"
        )

    existing_rating = db.query(Rating).filter(
        Rating.rating_id == rating_id,
        Rating.user_id == current_user.user_id
    ).first()

    if not existing_rating:
        raise HTTPException(status_code=404, detail="Rating not found")

    try:
        db.delete(existing_rating)
        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Something went wrong while deleting the rating"
        )

    return {
        "message": "Rating deleted successfully",
        "rating_id": rating_id
    }


# --------------------------------------------------
# PARTNER: GET OWN REVIEWS WITH SERVICE FILTER
# --------------------------------------------------

@router.get("/partner-reviews")
def get_partner_reviews(
    service: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "partner":
        raise HTTPException(
            status_code=403,
            detail="Only partners can view partner reviews"
        )

    partner = db.query(Partner).filter(
        Partner.user_id == current_user.user_id
    ).first()

    if not partner:
        raise HTTPException(
            status_code=404,
            detail="Partner profile not found"
        )

    query = (
        db.query(Rating, User, Booking, Service)
        .join(User, Rating.user_id == User.user_id)
        .join(Booking, Rating.booking_id == Booking.booking_id)
        .join(Service, Booking.service_id == Service.service_id)
        .filter(Rating.partner_id == partner.partner_id)
    )

    if service:
        service_filters = {
            "ride": ["Bike Ride", "Auto Ride", "Cab Ride"],
            "parcel": ["Parcel Delivery"],
            "food": ["Food Delivery"]
        }

        service_key = service.strip().lower()

        if service_key not in service_filters:
            raise HTTPException(
                status_code=400,
                detail="Invalid service filter. Use ride, parcel or food"
            )

        query = query.filter(
            Service.service_name.in_(service_filters[service_key])
        )

    total_reviews = query.count()

    results = (
        query
        .order_by(Rating.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {
        "partner_id": partner.partner_id,
        "partner_name": current_user.name,
        "service_filter": service,
        "total_reviews": total_reviews,
        "page": page,
        "page_size": page_size,
        "reviews": [
            {
                "rating_id": rating.rating_id,
                "booking_id": rating.booking_id,
                "customer_id": customer.user_id,
                "customer_name": customer.name,
                "service_name": service_record.service_name,
                "rating": rating.rating,
                "review": rating.review,
                "created_at": rating.created_at
            }
            for rating, customer, booking, service_record in results
        ]
    }


# --------------------------------------------------
# PARTNER: GET RATING SUMMARY
# --------------------------------------------------

@router.get("/partner-summary")
def get_partner_rating_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "partner":
        raise HTTPException(
            status_code=403,
            detail="Only partners can view rating summaries"
        )

    partner = db.query(Partner).filter(
        Partner.user_id == current_user.user_id
    ).first()

    if not partner:
        raise HTTPException(
            status_code=404,
            detail="Partner profile not found"
        )

    # Let the database calculate the overall count and average.
    total, overall_average = (
        db.query(
            func.count(Rating.rating_id),
            func.avg(Rating.rating)
        )
        .filter(Rating.partner_id == partner.partner_id)
        .one()
    )

    service_summary = {
        "ride": {"total_reviews": 0, "average_rating": 0},
        "parcel": {"total_reviews": 0, "average_rating": 0},
        "food": {"total_reviews": 0, "average_rating": 0}
    }

    service_name_mapping = {
        "bike ride": "ride",
        "auto ride": "ride",
        "cab ride": "ride",
        "parcel delivery": "parcel",
        "food delivery": "food"
    }

    # Aggregate review counts and averages by service in the database.
    service_results = (
        db.query(
            Service.service_name,
            func.count(Rating.rating_id),
            func.sum(Rating.rating)
        )
        .join(Booking, Rating.booking_id == Booking.booking_id)
        .join(Service, Booking.service_id == Service.service_id)
        .filter(Rating.partner_id == partner.partner_id)
        .group_by(Service.service_name)
        .all()
    )

    # Multiple service names belong to the same category (e.g. bike,
    # auto and cab all belong to ride), so combine their counts and sums
    # before calculating each category's average.
    service_totals = {"ride": 0, "parcel": 0, "food": 0}
    service_rating_sums = {"ride": 0, "parcel": 0, "food": 0}

    for service_name, review_count, rating_sum in service_results:
        summary_key = service_name_mapping.get(service_name.strip().lower())

        if summary_key:
            service_totals[summary_key] += review_count
            service_rating_sums[summary_key] += rating_sum or 0

    for key in service_summary:
        service_summary[key]["total_reviews"] = service_totals[key]
        if service_totals[key]:
            service_summary[key]["average_rating"] = round(
                service_rating_sums[key] / service_totals[key], 2
            )
        else:
            service_summary[key]["average_rating"] = 0

    return {
        "partner_id": partner.partner_id,
        "total_reviews": total,
        "average_rating": round(float(overall_average), 2) if total else 0,
        "service_summary": service_summary
    }
