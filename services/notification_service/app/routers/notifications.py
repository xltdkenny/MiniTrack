from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from minitrack_common.auth import require_internal_key, require_permission
from minitrack_common.db import get_db
from minitrack_common.permissions import Permission

from ..models import Notification
from ..schemas import MarkAsReadRequest, MarkAsReadResponse, NotificationCreate, NotificationRead

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("/", response_model=list[NotificationRead], dependencies=[Depends(require_permission(Permission.READ_BOARD))])
def list_notifications(
    userId: int,
    db: Annotated[Session, Depends(get_db)],
    page: int = 1,
    limit: int = 50,
) -> list[Notification]:
    page = max(page, 1)
    limit = min(max(limit, 1), 100)
    offset = (page - 1) * limit
    return (
        db.query(Notification)
        .filter(Notification.user_id == userId)
        .order_by(Notification.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


@router.post("/", response_model=NotificationRead, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_internal_key)])
def create_notification(payload: NotificationCreate, db: Annotated[Session, Depends(get_db)]) -> Notification:
    notification = Notification(**payload.model_dump())
    db.add(notification)
    db.commit()
    db.refresh(notification)
    return notification


@router.put("/mark-as-read", response_model=MarkAsReadResponse, dependencies=[Depends(require_permission(Permission.READ_BOARD))])
def mark_as_read(payload: MarkAsReadRequest, db: Annotated[Session, Depends(get_db)]) -> dict[str, list[int]]:
    notifications = db.query(Notification).filter(Notification.id.in_(payload.notifications_id)).all()
    for notification in notifications:
        notification.is_read = True
    db.commit()
    return {"notificationsId": [notification.id for notification in notifications]}

