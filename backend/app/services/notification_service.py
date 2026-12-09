import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.identity import Guardian, StudentGuardian
from app.models.notifications import Notification, NotificationConsent, NotificationLog

settings = get_settings()


async def dispatch_attendance_alert(
    db: AsyncSession,
    college_id: uuid.UUID,
    student_id: uuid.UUID,
    student_user_id: uuid.UUID,
    subject_name: str,
    percentage: float,
    band: str,
) -> None:
    if band not in ("WARNING", "CRITICAL"):
        return

    # 1. Create in-app notification for student
    title = f"Attendance {band.title()}: {subject_name}"
    body = f"Your attendance in {subject_name} is currently {percentage}%."
    db.add(
        Notification(
            college_id=college_id,
            user_id=student_user_id,
            title=title,
            body=body,
            category=f"{band}_ATTENDANCE",
        )
    )

    # 2. Check linked verified guardians & consent
    links_res = await db.execute(
        select(StudentGuardian).where(
            StudentGuardian.student_id == student_id,
            StudentGuardian.is_verified == True,  # noqa: E712
        )
    )
    for link in links_res.scalars().all():
        guardian_res = await db.execute(select(Guardian).where(Guardian.id == link.guardian_id))
        guardian = guardian_res.scalar_one_or_none()
        if not guardian:
            continue

        consent_res = await db.execute(
            select(NotificationConsent).where(
                NotificationConsent.guardian_id == guardian.id,
                NotificationConsent.consented == True,  # noqa: E712
            )
        )
        consents = consent_res.scalars().all()
        for consent in consents:
            if consent.channel == "SMS":
                status_str = "SENT" if settings.SMS_API_KEY else "AWAITING_CREDENTIALS"
            elif consent.channel == "WHATSAPP":
                status_str = "SENT" if settings.WHATSAPP_ACCESS_TOKEN else "AWAITING_CREDENTIALS"
            else:
                status_str = "QUEUED"

            db.add(
                NotificationLog(
                    college_id=college_id,
                    student_id=student_id,
                    recipient_user_id=guardian.user_id,
                    channel=consent.channel,
                    band=band,
                    status=status_str,
                )
            )
    await db.flush()
