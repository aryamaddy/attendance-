# SmartAttend Deployment Guide

## 1. Docker Compose (Backend + DB + Redis + MinIO + Admin Web)
```bash
cp .env.example .env
# Edit .env with production SECRET_KEY, DB passwords, and provider credentials
docker compose up -d --build
docker compose exec backend alembic upgrade head
```

## 2. Android APK / AAB Signing
1. Generate a release keystore (do NOT commit to git):
   ```bash
   keytool -genkey -v -keystore smartattend-release.jks -keyalg RSA -keysize 2048 -validity 10000 -alias smartattend
   ```
2. Create `apps/mobile/android/key.properties`:
   ```properties
   storePassword=YOUR_STORE_PASSWORD
   keyPassword=YOUR_KEY_PASSWORD
   keyAlias=smartattend
   storeFile=../../smartattend-release.jks
   ```
3. Build:
   ```bash
   cd apps/mobile
   flutter build apk --release
   flutter build appbundle --release
   ```

## 3. Database Backups
```bash
pg_dump -U smartattend -h localhost smartattend > backup_$(date +%Y%m%d).sql
```
