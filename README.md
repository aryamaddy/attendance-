# SmartAttend — Complete College Attendance Management Ecosystem

SmartAttend is a production-oriented, modular college attendance management ecosystem with:
- **Mobile App (`apps/mobile`)**: Flutter + Dart (Material 3, Riverpod, offline-first attendance sync, secure token storage, Student/Teacher/Parent experiences).
- **Admin Web Dashboard (`apps/admin-web`)**: Next.js + TypeScript (ERP-style admin & HOD dashboard, analytics, CSV/Excel import/export, PDF reports).
- **Centralized Backend (`backend`)**: Python + FastAPI + SQLAlchemy 2.0 + Alembic + PostgreSQL + Redis + Celery + WebSockets.
- **Infrastructure (`infrastructure`)**: Docker Compose setup for PostgreSQL, Redis, MinIO (S3-compatible), Backend, Celery Worker, and Admin Web.

## Environment Note
- **Verified locally**: Python 3.13.9, Node.js v24.18.0, npm 11.16.0.
- **Not installed locally**: Flutter SDK, Java JDK, Android SDK, Docker.
  - Backend and Admin Web can be run and tested locally (with SQLite fallback for local dev/test when PostgreSQL/Docker is unavailable, and PostgreSQL in Docker/production).
  - Building the Android `.apk` / `.aab` requires Flutter SDK, JDK 17+, and Android SDK (see `SETUP.md` and `.github/workflows/build-apk.yml`).

## Quick Start
See [SETUP.md](SETUP.md) for detailed local setup and [DEPLOYMENT.md](DEPLOYMENT.md) for Docker & APK build instructions.
