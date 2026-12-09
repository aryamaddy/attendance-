import uuid
from datetime import date, datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.academic import Subject
from app.models.attendance import (
    AttendanceCorrection,
    AttendanceRecord,
    AttendanceSession,
    AttendanceSummary,
)
from app.models.identity import Student, Teacher, User
from app.models.notifications import AuditLog
from app.models.registration import TeacherSubject
from app.services.attendance_engine import (
    calculate_percentage,
    predict_required_classes,
    recalculate_student_subject_summary,
)
from app.services.notification_service import dispatch_attendance_alert

router = APIRouter(prefix="/attendance", tags=["Attendance Engine"])


class StudentMarkItem(BaseModel):
    student_id: uuid.UUID
    status: str  # PRESENT, ABSENT, APPROVED_LEAVE, MEDICAL_LEAVE


class SubmitAttendanceRequest(BaseModel):
    subject_id: uuid.UUID
    section_id: uuid.UUID
    academic_year_id: uuid.UUID
    session_date: date
    lecture_number: int = 1
    period_count: int = 1
    idempotency_key: Optional[str] = None
    records: list[StudentMarkItem]


class CorrectionRequestPayload(BaseModel):
    record_id: uuid.UUID
    requested_status: str
    reason: str


@router.get("/teacher/roster")
async def get_teacher_roster(
    subject_id: uuid.UUID,
    section_id: uuid.UUID,
    current_user: User = Depends(require_roles("TEACHER", "HOD")),
    db: AsyncSession = Depends(get_db),
):
    teacher_res = await db.execute(select(Teacher).where(Teacher.user_id == current_user.id))
    teacher = teacher_res.scalar_one_or_none()
    if not teacher:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Teacher profile not found")

    alloc_res = await db.execute(
        select(TeacherSubject).where(
            TeacherSubject.teacher_id == teacher.id,
            TeacherSubject.subject_id == subject_id,
            TeacherSubject.section_id == section_id,
        )
    )
    if not alloc_res.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this class/subject")

    students_res = await db.execute(
        select(Student, User)
        .join(User, Student.user_id == User.id)
        .where(Student.section_id == section_id, Student.approval_status != "SUSPENDED")
    )
    return [
        {
            "student_id": str(student.id),
            "enrollment_number": student.enrollment_number,
            "full_name": user.full_name,
        }
        for student, user in students_res.all()
    ]


@router.post("/submit", status_code=status.HTTP_201_CREATED)
async def submit_attendance(
    payload: SubmitAttendanceRequest,
    current_user: User = Depends(require_roles("TEACHER", "HOD")),
    db: AsyncSession = Depends(get_db),
):
    teacher_res = await db.execute(select(Teacher).where(Teacher.user_id == current_user.id))
    teacher = teacher_res.scalar_one_or_none()
    if not teacher:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Teacher profile not found")

    # Idempotency check for offline sync
    if payload.idempotency_key:
        idem_res = await db.execute(
            select(AttendanceSession).where(AttendanceSession.idempotency_key == payload.idempotency_key)
        )
        existing_session = idem_res.scalar_one_or_none()
        if existing_session:
            return {
                "session_id": str(existing_session.id),
                "status": "ALREADY_SYNCED",
                "idempotency_key": payload.idempotency_key,
            }

    # Authorization check: teacher must be assigned to this subject & section
    alloc_res = await db.execute(
        select(TeacherSubject).where(
            TeacherSubject.teacher_id == teacher.id,
            TeacherSubject.subject_id == payload.subject_id,
            TeacherSubject.section_id == payload.section_id,
        )
    )
    if not alloc_res.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Teacher is not assigned to this subject/section")

    # Prevent duplicate lecture session
    dup_res = await db.execute(
        select(AttendanceSession).where(
            AttendanceSession.subject_id == payload.subject_id,
            AttendanceSession.section_id == payload.section_id,
            AttendanceSession.session_date == payload.session_date,
            AttendanceSession.lecture_number == payload.lecture_number,
        )
    )
    if dup_res.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Attendance already submitted for this lecture")

    subj_res = await db.execute(select(Subject).where(Subject.id == payload.subject_id))
    subject = subj_res.scalar_one_or_none()
    subject_name = subject.name if subject else "Subject"

    session = AttendanceSession(
        college_id=teacher.college_id,
        teacher_id=teacher.id,
        subject_id=payload.subject_id,
        section_id=payload.section_id,
        academic_year_id=payload.academic_year_id,
        session_date=payload.session_date,
        lecture_number=payload.lecture_number,
        period_count=payload.period_count,
        submitted_at=datetime.now(timezone.utc),
        status="FINALIZED",
        idempotency_key=payload.idempotency_key,
    )
    db.add(session)
    await db.flush()

    for item in payload.records:
        rec = AttendanceRecord(
            college_id=teacher.college_id,
            session_id=session.id,
            student_id=item.student_id,
            subject_id=payload.subject_id,
            section_id=payload.section_id,
            academic_year_id=payload.academic_year_id,
            session_date=payload.session_date,
            status=item.status,
        )
        db.add(rec)
        await db.flush()

        summary = await recalculate_student_subject_summary(
            db,
            college_id=teacher.college_id,
            student_id=item.student_id,
            subject_id=payload.subject_id,
            academic_year_id=payload.academic_year_id,
        )

        student_res = await db.execute(select(Student).where(Student.id == item.student_id))
        student = student_res.scalar_one_or_none()
        if student:
            await dispatch_attendance_alert(
                db,
                college_id=teacher.college_id,
                student_id=student.id,
                student_user_id=student.user_id,
                subject_name=subject_name,
                percentage=summary.percentage,
                band=summary.band,
            )

    await db.commit()
    return {"session_id": str(session.id), "status": "FINALIZED", "records_saved": len(payload.records)}


@router.get("/student/dashboard")
async def get_student_attendance_dashboard(
    target_percentage: float = 75.0,
    current_user: User = Depends(require_roles("STUDENT")),
    db: AsyncSession = Depends(get_db),
):
    student_res = await db.execute(select(Student).where(Student.user_id == current_user.id))
    student = student_res.scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found")

    summaries_res = await db.execute(
        select(AttendanceSummary, Subject)
        .join(Subject, AttendanceSummary.subject_id == Subject.id)
        .where(AttendanceSummary.student_id == student.id)
    )
    rows = summaries_res.all()

    total_present = sum(s.present_classes for s, _ in rows)
    total_conducted = sum(s.total_conducted_classes for s, _ in rows)
    overall_pct = calculate_percentage(total_present, total_conducted)

    subjects_data = []
    for summary, subj in rows:
        pred = predict_required_classes(
            summary.present_classes,
            summary.total_conducted_classes,
            target_percentage=target_percentage,
        )
        subjects_data.append(
            {
                "subject_id": str(subj.id),
                "subject_code": subj.code,
                "subject_name": subj.name,
                "present_classes": summary.present_classes,
                "total_conducted": summary.total_conducted_classes,
                "percentage": summary.percentage,
                "band": summary.band,
                "prediction": pred,
            }
        )

    return {
        "student_id": str(student.id),
        "enrollment_number": student.enrollment_number,
        "overall_percentage": overall_pct,
        "total_present": total_present,
        "total_conducted": total_conducted,
        "subjects": subjects_data,
    }


@router.post("/corrections", status_code=status.HTTP_201_CREATED)
async def request_attendance_correction(
    payload: CorrectionRequestPayload,
    current_user: User = Depends(require_roles("TEACHER", "HOD", "STUDENT")),
    db: AsyncSession = Depends(get_db),
):
    rec_res = await db.execute(select(AttendanceRecord).where(AttendanceRecord.id == payload.record_id))
    rec = rec_res.scalar_one_or_none()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attendance record not found")

    correction = AttendanceCorrection(
        college_id=rec.college_id,
        record_id=rec.id,
        requested_by=current_user.id,
        original_status=rec.status,
        requested_status=payload.requested_status,
        reason=payload.reason,
        approval_status="PENDING",
    )
    db.add(correction)
    await db.commit()
    await db.refresh(correction)
    return correction


@router.post("/corrections/{correction_id}/approve")
async def approve_attendance_correction(
    correction_id: uuid.UUID,
    current_user: User = Depends(require_roles("HOD", "COLLEGE_ADMIN", "SUPER_ADMIN")),
    db: AsyncSession = Depends(get_db),
):
    corr_res = await db.execute(select(AttendanceCorrection).where(AttendanceCorrection.id == correction_id))
    corr = corr_res.scalar_one_or_none()
    if not corr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Correction request not found")

    rec_res = await db.execute(select(AttendanceRecord).where(AttendanceRecord.id == corr.record_id))
    rec = rec_res.scalar_one_or_none()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attendance record not found")

    rec.status = corr.requested_status
    corr.approval_status = "APPROVED"
    corr.approved_by = current_user.id
    corr.reviewed_at = datetime.now(timezone.utc)

    db.add(
        AuditLog(
            college_id=rec.college_id,
            actor_user_id=current_user.id,
            action="ATTENDANCE_CORRECTION_APPROVED",
            entity_type="attendance_record",
            entity_id=str(rec.id),
            details={
                "original_status": corr.original_status,
                "new_status": corr.requested_status,
                "reason": corr.reason,
            },
        )
    )

    await recalculate_student_subject_summary(
        db,
        college_id=rec.college_id,
        student_id=rec.student_id,
        subject_id=rec.subject_id,
        academic_year_id=rec.academic_year_id,
    )
    await db.commit()
    return {"status": "APPROVED", "record_id": str(rec.id), "new_status": rec.status}
