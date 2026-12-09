import uuid
from pathlib import Path
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_roles
from app.core.config import get_settings
from app.core.database import get_db
from app.models.academic import Subject
from app.models.identity import Student, User
from app.models.registration import (
    DocumentExtraction,
    DocumentExtractionError,
    RegistrationDocument,
    StudentSubject,
)
from app.services.ocr_service import extract_text_from_file, parse_registration_slip

router = APIRouter(prefix="/documents", tags=["Registration Slips & OCR"])
settings = get_settings()

ALLOWED_MIME_TYPES = {"application/pdf", "image/jpeg", "image/png"}


@router.post("/upload-slip", status_code=status.HTTP_201_CREATED)
async def upload_registration_slip(
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles("STUDENT")),
    db: AsyncSession = Depends(get_db),
):
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Allowed: PDF, JPG, JPEG, PNG",
        )

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File exceeds maximum allowed size")

    student_res = await db.execute(select(Student).where(Student.user_id == current_user.id))
    student = student_res.scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found")

    upload_dir = Path(settings.UPLOAD_DIR) / str(student.college_id) / str(student.id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid.uuid4()}_{Path(file.filename or 'slip.pdf').name}"
    dest_path = upload_dir / safe_name
    dest_path.write_bytes(content)

    doc = RegistrationDocument(
        college_id=student.college_id,
        student_id=student.id,
        file_name=file.filename or safe_name,
        file_path=str(dest_path),
        mime_type=file.content_type,
        file_size_bytes=len(content),
        processing_status="PROCESSING",
    )
    db.add(doc)
    await db.flush()

    raw_text = extract_text_from_file(str(dest_path), file.content_type)
    parsed = parse_registration_slip(raw_text)

    mapped_count = 0
    if parsed["extracted_enrollment"] == student.enrollment_number and student.academic_year_id:
        for subj_item in parsed["extracted_subjects"]:
            subj_res = await db.execute(
                select(Subject).where(
                    Subject.college_id == student.college_id,
                    Subject.code == subj_item["code"],
                )
            )
            subj = subj_res.scalar_one_or_none()
            if subj:
                existing_map = await db.execute(
                    select(StudentSubject).where(
                        StudentSubject.student_id == student.id,
                        StudentSubject.subject_id == subj.id,
                        StudentSubject.academic_year_id == student.academic_year_id,
                    )
                )
                if not existing_map.scalar_one_or_none():
                    db.add(
                        StudentSubject(
                            college_id=student.college_id,
                            student_id=student.id,
                            subject_id=subj.id,
                            academic_year_id=student.academic_year_id,
                        )
                    )
                mapped_count += 1

    mapping_status = "MAPPED" if mapped_count > 0 else "EXCEPTION"
    doc.processing_status = "COMPLETED" if mapped_count > 0 else "EXCEPTION"

    extraction = DocumentExtraction(
        document_id=doc.id,
        raw_text=raw_text[:4000] if raw_text else None,
        extracted_enrollment=parsed["extracted_enrollment"],
        extracted_semester=parsed["extracted_semester"],
        extracted_subjects=parsed["extracted_subjects"],
        confidence_score=parsed["confidence_score"],
        mapping_status=mapping_status,
    )
    db.add(extraction)

    if mapping_status == "EXCEPTION":
        db.add(
            DocumentExtractionError(
                document_id=doc.id,
                error_code="AMBIGUOUS_OR_UNMATCHED",
                message="Could not automatically map all subjects; queued for admin review.",
            )
        )

    await db.commit()
    return {
        "document_id": str(doc.id),
        "processing_status": doc.processing_status,
        "mapping_status": mapping_status,
        "confidence_score": parsed["confidence_score"],
        "extracted_enrollment": parsed["extracted_enrollment"],
        "extracted_subjects": parsed["extracted_subjects"],
        "mapped_subjects_count": mapped_count,
    }


@router.get("/exceptions")
async def list_document_exceptions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("COLLEGE_ADMIN", "SUPER_ADMIN")),
):
    res = await db.execute(
        select(RegistrationDocument).where(
            RegistrationDocument.college_id == current_user.college_id,
            RegistrationDocument.processing_status == "EXCEPTION",
        )
    )
    return res.scalars().all()
