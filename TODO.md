# SmartAttend — TODO

## Phase 1: Foundation
- [x] Inspect development environment
- [x] Create monorepo structure
- [x] Initialize Backend (FastAPI + SQLAlchemy 2.0 + Alembic)
- [x] Initialize Admin Web (Next.js + TypeScript)
- [x] Initialize Mobile App (Flutter + Dart + Riverpod)
- [x] Configure Docker Compose & environment variables

## Phase 2: Authentication & Roles
- [x] JWT Access + Refresh tokens & Argon2 password hashing
- [x] Role-based access control (Student, Teacher, Parent, HOD, College Admin, Super Admin)
- [x] Student registration & OTP verification interface

## Phase 3: Academic Management
- [x] College -> Department -> Course -> Branch -> Academic Year -> Semester -> Section -> Subjects hierarchy
- [x] Bulk CSV/Excel student import & export

## Phase 4: Registration Slip Automation
- [x] Document upload (PDF/JPG/PNG) & OCR extraction pipeline
- [x] Confidence scoring, academic master matching, & admin exception queue

## Phase 5: Attendance Engine
- [x] Teacher timetable & auto-generated class roster
- [x] Transactional attendance submission & duplicate prevention
- [x] Attendance calculation engine & prediction formula
- [x] Attendance correction & audit log workflow

## Phase 6: Notification System
- [x] Threshold evaluation (65% critical, 75% normal, configurable)
- [x] SMS (DLT-ready), WhatsApp Business, & FCM interfaces + delivery logs

## Phase 7 & 8: Dashboards, Offline Sync & Real-time
- [x] Student, Teacher, Parent mobile dashboards
- [x] Admin & HOD Next.js web dashboard
- [x] Offline attendance queue with idempotency keys
- [x] WebSocket real-time updates with REST fallback

## Phase 9: Testing & APK Build
- [x] Backend pytest suite (Auth, Registration, Attendance, Notifications, Offline Sync)
- [ ] Android APK/AAB local build (Blocked: Flutter SDK, JDK, Android SDK not installed on this machine; CI workflow provided)
