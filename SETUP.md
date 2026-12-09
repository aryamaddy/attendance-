# SmartAttend Setup Guide

## Prerequisites
- **Backend**: Python 3.11+ (3.13 verified), PostgreSQL 16 (or SQLite for local dev), Redis 7
- **Admin Web**: Node.js 20+ (v24.18.0 verified), npm 10+
- **Mobile APK**: Flutter SDK 3.24+, JDK 17+, Android SDK (API 34+)

## 1. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

## 2. Admin Web Setup
```powershell
cd apps\admin-web
npm install
npm run dev
```

## 3. Mobile App & APK Build
```powershell
cd apps\mobile
flutter pub get
flutter build apk --debug
flutter build apk --release
flutter build appbundle --release
```
