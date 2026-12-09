from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.identity import User
from app.models.notifications import Notification, NotificationLog

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("/my")
async def list_my_notifications(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Notification)
        .where(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
    )
    return res.scalars().all()


@router.get("/logs")
async def list_notification_logs(
    current_user: User = Depends(require_roles("COLLEGE_ADMIN", "SUPER_ADMIN", "HOD")),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(NotificationLog)
        .where(NotificationLog.college_id == current_user.college_id)
        .order_by(NotificationLog.created_at.desc())
    )
    return res.scalars().all()
