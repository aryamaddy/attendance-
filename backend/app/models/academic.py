import uuid
from typing import Optional
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from app.core.database import Base, TimestampMixin, UUIDMixin


class College(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "colleges"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    address: Mapped[Optional[str]] = mapped_column(String(500))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    deleted_at: Mapped[Optional[DateTime]] = mapped_column(DateTime(timezone=True))


class Department(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "departments"

    college_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("colleges.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (UniqueConstraint("college_id", "code", name="uq_department_college_code"),)


class Course(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "courses"

    college_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("colleges.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)  # e.g. B.Tech, BBA, MBA
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    duration_years: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (UniqueConstraint("college_id", "code", name="uq_course_college_code"),)


class Branch(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "branches"

    college_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("colleges.id"), nullable=False, index=True)
    department_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("departments.id"), nullable=False)
    course_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("courses.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (UniqueConstraint("college_id", "course_id", "code", name="uq_branch_course_code"),)


class AcademicYear(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "academic_years"

    college_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("colleges.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)  # e.g. 2026-27
    start_date: Mapped[Date] = mapped_column(Date, nullable=False)
    end_date: Mapped[Date] = mapped_column(Date, nullable=False)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    __table_args__ = (UniqueConstraint("college_id", "name", name="uq_academic_year_name"),)


class Semester(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "semesters"

    college_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("colleges.id"), nullable=False, index=True)
    course_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("courses.id"), nullable=False)
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(50), nullable=False)  # e.g. Semester 3
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (UniqueConstraint("college_id", "course_id", "number", name="uq_semester_course_num"),)


class Section(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "sections"

    college_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("colleges.id"), nullable=False, index=True)
    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("branches.id"), nullable=False)
    semester_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("semesters.id"), nullable=False)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("academic_years.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(20), nullable=False)  # e.g. A, B
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        UniqueConstraint("branch_id", "semester_id", "academic_year_id", "name", name="uq_section_class"),
    )


class Subject(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "subjects"

    college_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("colleges.id"), nullable=False, index=True)
    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("branches.id"), nullable=False)
    semester_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("semesters.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    subject_type: Mapped[str] = mapped_column(String(30), default="THEORY", nullable=False)  # THEORY, PRACTICAL, LAB, ELECTIVE
    credits: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (UniqueConstraint("college_id", "code", name="uq_subject_college_code"),)
