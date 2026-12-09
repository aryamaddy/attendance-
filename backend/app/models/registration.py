import uuid
from typing import Optional
from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from app.core.database import Base, TimestampMixin, UUIDMixin


class StudentEnrollment(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "student_enrollments"

    college_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("colleges.id"), nullable=False, index=True)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("students.id"), nullable=False, index=True)
    section_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("sections.id"), nullable=False, index=True)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("academic_years.id"), nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (UniqueConstraint("student_id", "academic_year_id", name="uq_student_enrollment_year"),)


class StudentSubject(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "student_subjects"

    college_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("colleges.id"), nullable=False, index=True)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("students.id"), nullable=False, index=True)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("subjects.id"), nullable=False, index=True)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("academic_years.id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE", nullable=False)  # ACTIVE, DROPPED

    __table_args__ = (UniqueConstraint("student_id", "subject_id", "academic_year_id", name="uq_student_subject_year"),)


class TeacherSubject(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "teacher_subjects"

    college_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("colleges.id"), nullable=False, index=True)
    teacher_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("teachers.id"), nullable=False, index=True)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("subjects.id"), nullable=False, index=True)
    section_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("sections.id"), nullable=False, index=True)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("academic_years.id"), nullable=False, index=True)

    __table_args__ = (
        UniqueConstraint("teacher_id", "subject_id", "section_id", "academic_year_id", name="uq_teacher_subject_section"),
    )


class RegistrationDocument(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "registration_documents"

    college_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("colleges.id"), nullable=False, index=True)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("students.id"), nullable=False, index=True)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    processing_status: Mapped[str] = mapped_column(String(30), default="PENDING", nullable=False)  # PENDING, PROCESSING, COMPLETED, EXCEPTION, FAILED


class DocumentExtraction(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "document_extractions"

    document_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("registration_documents.id"), nullable=False, index=True)
    raw_text: Mapped[Optional[str]] = mapped_column(Text)
    extracted_name: Mapped[Optional[str]] = mapped_column(String(255))
    extracted_enrollment: Mapped[Optional[str]] = mapped_column(String(64))
    extracted_semester: Mapped[Optional[int]] = mapped_column(Integer)
    extracted_subjects: Mapped[Optional[list]] = mapped_column(JSON)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    mapping_status: Mapped[str] = mapped_column(String(30), default="PENDING", nullable=False)  # MAPPED, EXCEPTION, REJECTED


class DocumentExtractionError(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "document_extraction_errors"

    document_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("registration_documents.id"), nullable=False, index=True)
    error_code: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
