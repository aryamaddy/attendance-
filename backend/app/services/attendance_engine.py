import math
import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.attendance import AttendancePolicy, AttendanceRecord, AttendanceSummary


def calculate_percentage(present_classes: int, total_conducted: int) -> float:
    if total_conducted <= 0:
        return 0.0
    return round((present_classes / total_conducted) * 100.0, 2)


def predict_required_classes(
    present_classes: int,
    total_conducted: int,
    target_percentage: float = 75.0,
    remaining_scheduled_classes: int | None = None,
) -> dict:
    """
    Formula: Required classes = ceiling((T * N - P) / (1 - T))
    where T is target as decimal, N is total conducted, P is present classes.
    """
    t = target_percentage / 100.0
    if t >= 1.0:
        return {"required_classes": None, "status": "IMPOSSIBLE", "already_reached": False}

    current_pct = calculate_percentage(present_classes, total_conducted)
    if current_pct >= target_percentage and total_conducted > 0:
        return {"required_classes": 0, "status": "REACHED", "already_reached": True}

    raw = (t * total_conducted - present_classes) / (1.0 - t)
    required = max(0, math.ceil(raw))

    if remaining_scheduled_classes is not None and required > remaining_scheduled_classes:
        return {
            "required_classes": required,
            "status": "MATHEMATICALLY_IMPOSSIBLE",
            "already_reached": False,
        }

    return {"required_classes": required, "status": "ON_TRACK", "already_reached": False}


def classify_band(
    percentage: float,
    min_attendance: float = 75.0,
    critical_threshold: float = 65.0,
) -> str:
    if percentage < critical_threshold:
        return "CRITICAL"
    if percentage < min_attendance:
        return "WARNING"
    return "NORMAL"


async def recalculate_student_subject_summary(
    db: AsyncSession,
    college_id: uuid.UUID,
    student_id: uuid.UUID,
    subject_id: uuid.UUID,
    academic_year_id: uuid.UUID,
) -> AttendanceSummary:
    policy_res = await db.execute(select(AttendancePolicy).where(AttendancePolicy.college_id == college_id))
    policy = policy_res.scalar_one_or_none()
    min_pct = policy.min_attendance_percentage if policy else 75.0
    crit_pct = policy.critical_threshold_percentage if policy else 65.0
    count_approved = policy.count_approved_leave_as_present if policy else False
    count_medical = policy.count_medical_leave_as_present if policy else False

    records_res = await db.execute(
        select(AttendanceRecord).where(
            AttendanceRecord.student_id == student_id,
            AttendanceRecord.subject_id == subject_id,
            AttendanceRecord.academic_year_id == academic_year_id,
        )
    )
    records = records_res.scalars().all()

    total_conducted = len(records)
    present_count = 0
    for rec in records:
        if rec.status == "PRESENT":
            present_count += 1
        elif rec.status == "APPROVED_LEAVE" and count_approved:
            present_count += 1
        elif rec.status == "MEDICAL_LEAVE" and count_medical:
            present_count += 1

    pct = calculate_percentage(present_count, total_conducted)
    band = classify_band(pct, min_pct, crit_pct)

    summary_res = await db.execute(
        select(AttendanceSummary).where(
            AttendanceSummary.student_id == student_id,
            AttendanceSummary.subject_id == subject_id,
            AttendanceSummary.academic_year_id == academic_year_id,
        )
    )
    summary = summary_res.scalar_one_or_none()
    if not summary:
        summary = AttendanceSummary(
            college_id=college_id,
            student_id=student_id,
            subject_id=subject_id,
            academic_year_id=academic_year_id,
        )
        db.add(summary)

    summary.present_classes = present_count
    summary.total_conducted_classes = total_conducted
    summary.percentage = pct
    summary.band = band
    await db.flush()
    return summary
