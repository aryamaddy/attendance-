import uuid
from datetime import date, datetime, time
from typing import Optional
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from app.core.database import Base, TimestampMixin, UUIDMixin


class Room(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "rooms"

    college_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("colleges.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, default=60, nullable=False)


class Timetable(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "timetables"

    college_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("colleges.id"), nullable=False, index=True)
    section_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("sections.id"), nullable=False, index=True)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("academic_years.id"), nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class TimetableSlot(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "timetable_slots"

    timetable_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("timetables.id"), nullable=False, index=True)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("subjects.id"), nullable=False, index=True)
    teacher_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("teachers.id"), nullable=False, index=True)
    room_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("rooms.id"))
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False)  # 0=Mon .. 6=Sun
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    lecture_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)


class AttendanceSession(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "attendance_sessions"

    college_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("colleges.id"), nullable=False, index=True)
    teacher_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("teachers.id"), nullable=False, index=True)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("subjects.id"), nullable=False, index=True)
    section_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("sections.id"), nullable=False, index=True)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("academic_years.id"), nullable=False, index=True)
    timetable_slot_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("timetable_slots.id"))
    session_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    lecture_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    period_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    start_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(30), default="FINALIZED", nullable=False)  # FINALIZED, CANCELLED
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(128), unique=True)

    __table_args__ = (
        UniqueConstraint("subject_id", "section_id", "session_date", "lecture_number", name="uq_unique_lecture_session"),
    )


class AttendanceRecord(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "attendance_records"

    college_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("colleges.id"), nullable=False, index=True)
    session_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("attendance_sessions.id"), nullable=False, index=True)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("students.id"), nullable=False, index=True)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("subjects.id"), nullable=False, index=True)
    section_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("sections.id"), nullable=False, index=True)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("academic_years.id"), nullable=False, index=True)
    session_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False)  # PRESENT, ABSENT, APPROVED_LEAVE, MEDICAL_LEAVE

    __table_args__ = (
        UniqueConstraint("session_id", "student_id", name="uq_session_student_record"),
    )


class AttendanceCorrection(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "attendance_corrections"

    college_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("colleges.id"), nullable=False, index=True)
    record_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("attendance_records.id"), nullable=False, index=True)
    requested_by: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    approved_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"))
    original_status: Mapped[str] = mapped_column(String(30), nullable=False)
    requested_status: Mapped[str] = mapped_column(String(30), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    approval_status: Mapped[str] = mapped_column(String(30), default="PENDING", nullable=False)  # PENDING, APPROVED, REJECTED
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class AttendancePolicy(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "attendance_policies"

    college_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("colleges.id"), unique=True, nullable=False)
    min_attendance_percentage: Mapped[float] = mapped_column(Float, default=75.0, nullable=False)
    critical_threshold_percentage: Mapped[float] = mapped_column(Float, default=65.0, nullable=False)
    count_approved_leave_as_present: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    count_medical_leave_as_present: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class AttendanceSummary(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "attendance_summaries"

    college_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("colleges.id"), nullable=False, index=True)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("students.id"), nullable=False, index=True)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("subjects.id"), nullable=False, index=True)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("academic_years.id"), nullable=False, index=True)
    present_classes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_conducted_classes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    percentage: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    band: Mapped[str] = mapped_column(String(20), default="NORMAL", nullable=False)  # NORMAL, WARNING, CRITICAL

    __table_args__ = (
        UniqueConstraint("student_id", "subject_id", "academic_year_id", name="uq_student_subject_summary"),
    )
