# SmartAttend Architecture

## 1. System Overview
SmartAttend is designed as a **modular monolith** backend with clear domain boundaries, paired with a Flutter mobile client (Android/iOS) and a Next.js Admin/HOD web dashboard.

```
[Flutter Mobile App] <---> [FastAPI Backend (REST + WebSocket)] <---> [PostgreSQL]
[Next.js Admin Web]  <---> [FastAPI Backend (REST + WebSocket)] <---> [Redis / Celery]
                                      |
                                      +--> [S3/MinIO (Slips)]
                                      +--> [OCR Engine (PaddleOCR / Tesseract)]
                                      +--> [Notification Providers (SMS / WhatsApp / FCM)]
```

## 2. Multi-Tenancy & Isolation
- Every academic and attendance entity carries `college_id` (UUID).
- Initial deployment targets a single configured college, while all queries and RBAC checks enforce `college_id` isolation for future multi-college scaling.

## 3. Core Modules
1. **Auth & RBAC**: JWT Access + Refresh tokens, Argon2 password hashing, 6 roles (`STUDENT`, `TEACHER`, `PARENT`, `HOD`, `COLLEGE_ADMIN`, `SUPER_ADMIN`).
2. **Academic Hierarchy**: `College -> Department -> Course -> Branch -> AcademicYear -> Semester -> Section -> Subject`.
3. **Registration Slip OCR**: Background extraction of student name, enrollment number, semester, and subject codes with confidence scoring and an Admin exception queue.
4. **Teacher Attendance Engine**: Transactional session creation, duplicate prevention, explicit per-student records, offline idempotency keys, and correction audit workflow.
5. **Calculation & Prediction**: Weighted period-based percentage calculation (`Present / Total Conducted * 100`) and target prediction (`ceil((T*N - P) / (1 - T))`).
6. **Notifications**: Threshold-crossing detection (65% critical, 75% normal), cooldowns, consent checks, and delivery logging.
