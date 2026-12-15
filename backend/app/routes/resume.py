from fastapi import APIRouter, UploadFile, File, HTTPException
from app.services.resume_service import extract_resume, MAX_BYTES

router = APIRouter(prefix="/api", tags=["resume"])

@router.post("/resume/parse")
async def parse_resume(file: UploadFile = File(...)):
    name = file.filename or "resume"
    if not name.lower().endswith((".pdf", ".docx", ".txt")):
        raise HTTPException(400, "Upload a PDF, DOCX, or TXT resume.")
    data = await file.read(MAX_BYTES + 1)
    try:
        return extract_resume(name, data)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise HTTPException(422, f"Could not parse resume: {type(exc).__name__}. Try another file or paste the text manually.")
