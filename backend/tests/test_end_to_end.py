import datetime
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401
from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import app
from app.models.academic import AcademicYear, Branch, College, Course, Department, Section, Semester, Subject
from app.models.identity import User

TEST_DB_URL = "sqlite+aiosqlite:///./test_smartattend.db"
test_engine = create_async_engine(TEST_DB_URL, future=True)
TestSessionLocal = async_sessionmaker(bind=test_engine, class_=AsyncSession, expire_on_commit=False)


async def override_get_db():
    async with TestSessionLocal() as session:
        yield session


app.dependency_overrides[get_db] = override_get_db


import pytest_asyncio

@pytest_asyncio.fixture(autouse=True)
async def setup_test_db():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.mark.asyncio
async def test_full_end_to_end_workflow():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. Health check
        r = await client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

        # 2. Seed Super Admin directly in DB for initial setup
        async with TestSessionLocal() as db:
            admin = User(
                email="admin@college.edu",
                full_name="College Admin",
                password_hash=hash_password("Admin@123"),
                role="SUPER_ADMIN",
                is_active=True,
                is_verified=True,
            )
            db.add(admin)
            await db.commit()

        # 3. Admin Login
        r = await client.post("/api/v1/auth/login", json={"email": "admin@college.edu", "password": "Admin@123"})
        assert r.status_code == 200
        admin_token = r.json()["access_token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        # 4. Create College & Academic Hierarchy
        college_id = (await client.post("/api/v1/academic/colleges", json={"name": "BIT Patna", "code": "BITP"}, headers=admin_headers)).json()["id"]
        dept_id = (await client.post("/api/v1/academic/departments", json={"college_id": college_id, "name": "ECE Dept", "code": "ECE"}, headers=admin_headers)).json()["id"]
        course_id = (await client.post("/api/v1/academic/courses", json={"college_id": college_id, "name": "B.Tech", "code": "BTECH"}, headers=admin_headers)).json()["id"]
        branch_id = (await client.post("/api/v1/academic/branches", json={"college_id": college_id, "department_id": dept_id, "course_id": course_id, "name": "ECE", "code": "ECE"}, headers=admin_headers)).json()["id"]
        ay_id = (await client.post("/api/v1/academic/academic-years", json={"college_id": college_id, "name": "2026-27", "start_date": "2026-07-01", "end_date": "2027-06-30"}, headers=admin_headers)).json()["id"]
        sem_id = (await client.post("/api/v1/academic/semesters", json={"college_id": college_id, "course_id": course_id, "number": 3, "name": "Semester 3"}, headers=admin_headers)).json()["id"]
        sec_id = (await client.post("/api/v1/academic/sections", json={"college_id": college_id, "branch_id": branch_id, "semester_id": sem_id, "academic_year_id": ay_id, "name": "A"}, headers=admin_headers)).json()["id"]
        subj_id = (await client.post("/api/v1/academic/subjects", json={"college_id": college_id, "branch_id": branch_id, "semester_id": sem_id, "code": "EC301", "name": "Signals & Systems"}, headers=admin_headers)).json()["id"]

        # 5. Create Teacher & Assign Subject
        teacher_id = (await client.post("/api/v1/academic/teachers", json={"college_id": college_id, "department_id": dept_id, "full_name": "Prof. Sharma", "email": "sharma@college.edu", "password": "Teacher@123", "employee_code": "EMP001"}, headers=admin_headers)).json()["id"]
        r = await client.post("/api/v1/academic/teacher-subjects", json={"college_id": college_id, "teacher_id": teacher_id, "subject_id": subj_id, "section_id": sec_id, "academic_year_id": ay_id}, headers=admin_headers)
        assert r.status_code == 201

        # 6. Student Registration & Duplicate Check
        student_payload = {
            "full_name": "Rahul Kumar",
            "enrollment_number": "BT2026001",
            "email": "rahul@college.edu",
            "mobile": "9876543210",
            "password": "Student@123",
            "college_id": college_id,
            "course_id": course_id,
            "branch_id": branch_id,
            "semester_id": sem_id,
            "section_id": sec_id,
            "academic_year_id": ay_id,
        }
        r = await client.post("/api/v1/auth/register/student", json=student_payload)
        assert r.status_code == 201
        student_token = r.json()["access_token"]
        student_headers = {"Authorization": f"Bearer {student_token}"}

        # Duplicate enrollment must fail
        r_dup = await client.post("/api/v1/auth/register/student", json={**student_payload, "email": "rahul2@college.edu"})
        assert r_dup.status_code == 409

        # 7. Teacher Login & Roster
        r = await client.post("/api/v1/auth/login", json={"email": "sharma@college.edu", "password": "Teacher@123"})
        teacher_headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

        roster = (await client.get(f"/api/v1/attendance/teacher/roster?subject_id={subj_id}&section_id={sec_id}", headers=teacher_headers)).json()
        assert len(roster) == 1
        student_id = roster[0]["student_id"]

        # 8. Submit Attendance (ABSENT -> 0% -> CRITICAL notification)
        submit_payload = {
            "subject_id": subj_id,
            "section_id": sec_id,
            "academic_year_id": ay_id,
            "session_date": str(datetime.date.today()),
            "lecture_number": 1,
            "idempotency_key": "offline-key-001",
            "records": [{"student_id": student_id, "status": "ABSENT"}],
        }
        r = await client.post("/api/v1/attendance/submit", json=submit_payload, headers=teacher_headers)
        assert r.status_code == 201
        assert r.json()["status"] == "FINALIZED"

        # Offline Idempotency Retry
        r_idem = await client.post("/api/v1/attendance/submit", json=submit_payload, headers=teacher_headers)
        assert r_idem.status_code == 201
        assert r_idem.json()["status"] == "ALREADY_SYNCED"

        # 9. Student Dashboard & Notification Check
        dash = (await client.get("/api/v1/attendance/student/dashboard", headers=student_headers)).json()
        assert dash["overall_percentage"] == 0.0
        assert dash["subjects"][0]["band"] == "CRITICAL"
        assert dash["subjects"][0]["prediction"]["required_classes"] == 3

        notifs = (await client.get("/api/v1/notifications/my", headers=student_headers)).json()
        assert len(notifs) >= 1
        assert "Critical" in notifs[0]["title"]
