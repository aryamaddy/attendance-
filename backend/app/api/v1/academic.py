import csv
import io
import uuid
from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.core.security import hash_password
from app.models.academic import (
    AcademicYear,
    Branch,
    College,
    Course,
    Department,
    Section,
    Semester,
    Subject,
)
from app.models.identity import Student, Teacher, User
from app.models.registration import TeacherSubject

router = APIRouter(prefix="/academic", tags=["Academic Management"])


class CollegeCreate(BaseModel):
    name: str
    code: str
    address: Optional[str] = None


class DepartmentCreate(BaseModel):
    college_id: uuid.UUID
    name: str
    code: str


class CourseCreate(BaseModel):
    college_id: uuid.UUID
    name: str
    code: str
    duration_years: int = 4


class BranchCreate(BaseModel):
    college_id: uuid.UUID
    department_id: uuid.UUID
    course_id: uuid.UUID
    name: str
    code: str


class AcademicYearCreate(BaseModel):
    college_id: uuid.UUID
    name: str
    start_date: date
    end_date: date
    is_current: bool = True


class SemesterCreate(BaseModel):
    college_id: uuid.UUID
    course_id: uuid.UUID
    number: int
    name: str


class SectionCreate(BaseModel):
    college_id: uuid.UUID
    branch_id: uuid.UUID
    semester_id: uuid.UUID
    academic_year_id: uuid.UUID
    name: str


class SubjectCreate(BaseModel):
    college_id: uuid.UUID
    branch_id: uuid.UUID
    semester_id: uuid.UUID
    code: str
    name: str
    subject_type: str = "THEORY"
    credits: int = 3


class TeacherCreate(BaseModel):
    college_id: uuid.UUID
    department_id: Optional[uuid.UUID] = None
    full_name: str
    email: str
    password: str
    employee_code: str
    is_hod: bool = False


class TeacherSubjectAssign(BaseModel):
    college_id: uuid.UUID
    teacher_id: uuid.UUID
    subject_id: uuid.UUID
    section_id: uuid.UUID
    academic_year_id: uuid.UUID


@router.post("/colleges", status_code=status.HTTP_201_CREATED)
async def create_college(
    payload: CollegeCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("COLLEGE_ADMIN", "SUPER_ADMIN")),
):
    college = College(**payload.model_dump())
    db.add(college)
    await db.commit()
    await db.refresh(college)
    return college


@router.get("/colleges")
async def list_colleges(db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)):
    res = await db.execute(select(College).where(College.is_active == True))  # noqa: E712
    return res.scalars().all()


@router.post("/departments", status_code=status.HTTP_201_CREATED)
async def create_department(
    payload: DepartmentCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("COLLEGE_ADMIN", "SUPER_ADMIN")),
):
    dept = Department(**payload.model_dump())
    db.add(dept)
    await db.commit()
    await db.refresh(dept)
    return dept


@router.post("/courses", status_code=status.HTTP_201_CREATED)
async def create_course(
    payload: CourseCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("COLLEGE_ADMIN", "SUPER_ADMIN")),
):
    course = Course(**payload.model_dump())
    db.add(course)
    await db.commit()
    await db.refresh(course)
    return course


@router.post("/branches", status_code=status.HTTP_201_CREATED)
async def create_branch(
    payload: BranchCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("COLLEGE_ADMIN", "SUPER_ADMIN")),
):
    branch = Branch(**payload.model_dump())
    db.add(branch)
    await db.commit()
    await db.refresh(branch)
    return branch


@router.get("/branches")
async def list_branches(db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)):
    res = await db.execute(select(Branch).where(Branch.is_active == True))  # noqa: E712
    return res.scalars().all()


@router.post("/academic-years", status_code=status.HTTP_201_CREATED)
async def create_academic_year(
    payload: AcademicYearCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("COLLEGE_ADMIN", "SUPER_ADMIN")),
):
    ay = AcademicYear(**payload.model_dump())
    db.add(ay)
    await db.commit()
    await db.refresh(ay)
    return ay


@router.post("/semesters", status_code=status.HTTP_201_CREATED)
async def create_semester(
    payload: SemesterCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("COLLEGE_ADMIN", "SUPER_ADMIN")),
):
    sem = Semester(**payload.model_dump())
    db.add(sem)
    await db.commit()
    await db.refresh(sem)
    return sem


@router.post("/sections", status_code=status.HTTP_201_CREATED)
async def create_section(
    payload: SectionCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("COLLEGE_ADMIN", "SUPER_ADMIN")),
):
    sec = Section(**payload.model_dump())
    db.add(sec)
    await db.commit()
    await db.refresh(sec)
    return sec


@router.post("/subjects", status_code=status.HTTP_201_CREATED)
async def create_subject(
    payload: SubjectCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("COLLEGE_ADMIN", "SUPER_ADMIN")),
):
    subj = Subject(**payload.model_dump())
    db.add(subj)
    await db.commit()
    await db.refresh(subj)
    return subj


@router.get("/subjects")
async def list_subjects(db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)):
    res = await db.execute(select(Subject).where(Subject.is_active == True))  # noqa: E712
    return res.scalars().all()


@router.post("/teachers", status_code=status.HTTP_201_CREATED)
async def create_teacher(
    payload: TeacherCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("COLLEGE_ADMIN", "SUPER_ADMIN")),
):
    role = "HOD" if payload.is_hod else "TEACHER"
    user = User(
        college_id=payload.college_id,
        email=payload.email,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role=role,
        is_active=True,
        is_verified=True,
    )
    db.add(user)
    await db.flush()

    teacher = Teacher(
        user_id=user.id,
        college_id=payload.college_id,
        department_id=payload.department_id,
        employee_code=payload.employee_code,
        is_hod=payload.is_hod,
    )
    db.add(teacher)
    await db.commit()
    await db.refresh(teacher)
    return teacher


@router.post("/teacher-subjects", status_code=status.HTTP_201_CREATED)
async def assign_teacher_subject(
    payload: TeacherSubjectAssign,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("COLLEGE_ADMIN", "SUPER_ADMIN")),
):
    ts = TeacherSubject(**payload.model_dump())
    db.add(ts)
    await db.commit()
    await db.refresh(ts)
    return ts


@router.post("/students/import-csv")
async def import_students_csv(
    college_id: uuid.UUID,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("COLLEGE_ADMIN", "SUPER_ADMIN")),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only CSV files are supported")

    content = (await file.read()).decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(content))
    created = 0
    skipped = 0
    for row in reader:
        email = (row.get("email") or "").strip()
        enrollment = (row.get("enrollment_number") or "").strip()
        full_name = (row.get("full_name") or "").strip()
        if not email or not enrollment or not full_name:
            skipped += 1
            continue
        existing = await db.execute(select(User).where(User.email == email))
        if existing.scalar_one_or_none():
            skipped += 1
            continue
        user = User(
            college_id=college_id,
            email=email,
            mobile=(row.get("mobile") or "").strip() or None,
            full_name=full_name,
            password_hash=hash_password(row.get("password") or "SmartAttend@123"),
            role="STUDENT",
            is_active=True,
            is_verified=True,
        )
        db.add(user)
        await db.flush()
        db.add(
            Student(
                user_id=user.id,
                college_id=college_id,
                enrollment_number=enrollment,
                approval_status="APPROVED",
            )
        )
        created += 1

    await db.commit()
    return {"created": created, "skipped": skipped}
