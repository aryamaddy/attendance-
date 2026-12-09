import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.academic import College
from app.models.identity import Student, User

router = APIRouter(prefix="/auth", tags=["Authentication"])


class StudentRegisterRequest(BaseModel):
    full_name: str
    enrollment_number: str
    email: EmailStr
    mobile: str
    password: str
    college_id: Optional[uuid.UUID] = None
    course_id: Optional[uuid.UUID] = None
    branch_id: Optional[uuid.UUID] = None
    semester_id: Optional[uuid.UUID] = None
    section_id: Optional[uuid.UUID] = None
    academic_year_id: Optional[uuid.UUID] = None
    parent_mobile: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    role: str
    user_id: str
    full_name: str


@router.post("/register/student", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register_student(payload: StudentRegisterRequest, db: AsyncSession = Depends(get_db)):
    existing_email = await db.execute(select(User).where(User.email == payload.email))
    if existing_email.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    college_id = payload.college_id
    if not college_id:
        res = await db.execute(select(College).where(College.is_active == True).limit(1))  # noqa: E712
        college = res.scalar_one_or_none()
        if not college:
            college = College(name="Default Configured College", code="DEFAULT")
            db.add(college)
            await db.flush()
        college_id = college.id

    existing_enr = await db.execute(
        select(Student).where(
            Student.college_id == college_id,
            Student.enrollment_number == payload.enrollment_number,
        )
    )
    if existing_enr.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Enrollment number already registered")

    user = User(
        college_id=college_id,
        email=payload.email,
        mobile=payload.mobile,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role="STUDENT",
        is_active=True,
        is_verified=False,
    )
    db.add(user)
    await db.flush()

    student = Student(
        user_id=user.id,
        college_id=college_id,
        enrollment_number=payload.enrollment_number,
        course_id=payload.course_id,
        branch_id=payload.branch_id,
        semester_id=payload.semester_id,
        section_id=payload.section_id,
        academic_year_id=payload.academic_year_id,
        approval_status="PENDING",
    )
    db.add(student)
    await db.commit()

    access = create_access_token(str(user.id), {"role": user.role, "college_id": str(college_id)})
    refresh = create_refresh_token(str(user.id), {"role": user.role})
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        role=user.role,
        user_id=str(user.id),
        full_name=user.full_name,
    )


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == payload.email, User.is_active == True))  # noqa: E712
    user = result.scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    access = create_access_token(
        str(user.id),
        {"role": user.role, "college_id": str(user.college_id) if user.college_id else None},
    )
    refresh = create_refresh_token(str(user.id), {"role": user.role})
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        role=user.role,
        user_id=str(user.id),
        full_name=user.full_name,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(payload: RefreshRequest, db: AsyncSession = Depends(get_db)):
    decoded = decode_token(payload.refresh_token)
    if not decoded or decoded.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    user_id = uuid.UUID(decoded["sub"])
    result = await db.execute(select(User).where(User.id == user_id, User.is_active == True))  # noqa: E712
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    access = create_access_token(
        str(user.id),
        {"role": user.role, "college_id": str(user.college_id) if user.college_id else None},
    )
    new_refresh = create_refresh_token(str(user.id), {"role": user.role})
    return TokenResponse(
        access_token=access,
        refresh_token=new_refresh,
        role=user.role,
        user_id=str(user.id),
        full_name=user.full_name,
    )


@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "full_name": current_user.full_name,
        "mobile": current_user.mobile,
        "role": current_user.role,
        "college_id": str(current_user.college_id) if current_user.college_id else None,
        "is_verified": current_user.is_verified,
    }
