
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.notification import Notification


router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"]
)


# --------------------------------------------------
# HELPER: GET USER'S NOTIFICATION
# --------------------------------------------------

def get_user_notification(
    notification_id: int,
    current_user: User,
    db: Session
):
    notification = db.query(Notification).filter(
        Notification.notification_id == notification_id,
        Notification.user_id == current_user.user_id
    ).first()

    if not notification:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    return notification


# --------------------------------------------------
# VIEW MY NOTIFICATIONS
# --------------------------------------------------

@router.get("/my-notifications")
def get_my_notifications(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    unread_only: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Notification).filter(
        Notification.user_id == current_user.user_id
    )

    if unread_only:
        query = query.filter(
            Notification.is_read.is_(False)
        )

    total_notifications = query.count()

    notifications = (
        query
        .order_by(Notification.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {
        "message": "Notifications retrieved successfully",
        "total_notifications": total_notifications,
        "page": page,
        "page_size": page_size,
        "unread_only": unread_only,
        "notifications": [
            {
                "notification_id": notification.notification_id,
                "booking_id": notification.booking_id,
                "notification_type": notification.notification_type,
                "title": notification.title,
                "message": notification.message,
                "is_read": notification.is_read,
                "created_at": notification.created_at
            }
            for notification in notifications
        ]
    }


# --------------------------------------------------
# GET UNREAD NOTIFICATION COUNT
# --------------------------------------------------

@router.get("/unread-count")
def get_unread_count(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    unread_count = db.query(Notification).filter(
        Notification.user_id == current_user.user_id,
        Notification.is_read.is_(False)
    ).count()

    return {
        "message": "Unread notification count retrieved successfully",
        "unread_count": unread_count
    }


# --------------------------------------------------
# MARK SINGLE NOTIFICATION AS READ
# --------------------------------------------------

@router.put("/{notification_id}/read")
def mark_notification_as_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    notification = get_user_notification(
        notification_id,
        current_user,
        db
    )

    notification.is_read = True

    db.commit()
    db.refresh(notification)

    return {
        "message": "Notification marked as read successfully",
        "notification_id": notification.notification_id,
        "is_read": notification.is_read
    }


# --------------------------------------------------
# MARK ALL NOTIFICATIONS AS READ
# --------------------------------------------------

@router.put("/read-all")
def mark_all_notifications_as_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    updated_count = (
        db.query(Notification)
        .filter(
            Notification.user_id == current_user.user_id,
            Notification.is_read.is_(False)
        )
        .update(
            {Notification.is_read: True},
            synchronize_session=False
        )
    )

    db.commit()

    return {
        "message": "All notifications marked as read successfully",
        "updated_count": updated_count
    }


# --------------------------------------------------
# DELETE SINGLE NOTIFICATION
# --------------------------------------------------

@router.delete("/{notification_id}")
def delete_notification(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    notification = get_user_notification(
        notification_id,
        current_user,
        db
    )

    db.delete(notification)
    db.commit()

    return {
        "message": "Notification deleted successfully",
        "notification_id": notification_id
    }

