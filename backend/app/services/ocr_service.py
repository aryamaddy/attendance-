import re
from pathlib import Path
from pypdf import PdfReader


def extract_text_from_file(file_path: str, mime_type: str) -> str:
    path = Path(file_path)
    if not path.exists():
        return ""

    if mime_type == "application/pdf" or path.suffix.lower() == ".pdf":
        try:
            reader = PdfReader(str(path))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception:
            return ""

    # For image formats (JPG/PNG), production uses PaddleOCR / Tesseract;
    # return empty string if OCR binary is not installed in environment.
    return ""


def parse_registration_slip(raw_text: str) -> dict:
    """
    Structured parser for college registration slips.
    Extracts enrollment number, semester, and subject codes with confidence score.
    """
    enrollment_match = re.search(r"\b([A-Z]{2,5}\d{4,10}|\d{8,14})\b", raw_text)
    semester_match = re.search(r"(?:Semester|Sem)\s*[:\-]?\s*(\d{1,2})", raw_text, re.IGNORECASE)
    subject_codes = list(dict.fromkeys(re.findall(r"\b([A-Z]{2,4}[- ]?\d{3,4}[A-Z]?)\b", raw_text)))

    confidence = 0.0
    if enrollment_match:
        confidence += 0.4
    if semester_match:
        confidence += 0.2
    if subject_codes:
        confidence += 0.4

    return {
        "extracted_enrollment": enrollment_match.group(1) if enrollment_match else None,
        "extracted_semester": int(semester_match.group(1)) if semester_match else None,
        "extracted_subjects": [{"code": code.replace(" ", "")} for code in subject_codes],
        "confidence_score": round(confidence, 2),
    }
