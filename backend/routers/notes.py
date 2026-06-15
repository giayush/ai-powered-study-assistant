"""
Notes Router
Handles file upload, listing, retrieval, and deletion of study notes.
"""
import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from typing import List, Optional
from middleware.auth_middleware import get_current_user
from services import firebase_service as fs
from services.file_service import extract_text
from models.schemas import NoteMetadata, NoteUploadResponse, SuccessResponse

router = APIRouter(prefix="/api/notes", tags=["Notes"])

MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE_MB", 10)) * 1024 * 1024
ALLOWED_TYPES = {"pdf": "application/pdf", "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "txt": "text/plain"}


@router.post("/upload", response_model=NoteUploadResponse)
async def upload_note(
    file: UploadFile = File(...),
    subject: str = Form(...),
    token_data: dict = Depends(get_current_user)
):
    """Upload a PDF, DOCX, or TXT file and extract its text for AI processing."""
    uid = token_data.get("uid")

    # Validate file type
    file_ext = file.filename.split(".")[-1].lower() if "." in file.filename else ""
    if file_ext not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid file type '{file_ext}'. Only PDF, DOCX, and TXT are allowed.")

    # Read and validate size
    file_bytes = await file.read()
    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail=f"File too large. Maximum size is {MAX_FILE_SIZE // (1024*1024)}MB.")

    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # Extract text
    try:
        extracted_text = extract_text(file_bytes, file_ext)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    # Upload to Firebase Storage
    note_id = str(uuid.uuid4())
    try:
        content_type = ALLOWED_TYPES[file_ext]
        file_url = fs.upload_file_to_storage(file_bytes, uid, note_id, file.filename, content_type)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Storage upload failed: {str(e)}")

    # Save metadata to Firestore (pre-set note_id)
    from config.firebase_config import get_firestore_client
    from services.firebase_service import now_iso
    db = get_firestore_client()
    note_data = {
        "note_id": note_id,
        "user_id": uid,
        "file_name": file.filename,
        "subject": subject.strip(),
        "file_size": len(file_bytes),
        "file_type": file_ext,
        "file_url": file_url,
        "extracted_text": extracted_text,
        "upload_date": now_iso(),
        "summary_count": 0,
        "quiz_count": 0,
        "flashcard_count": 0,
    }
    db.collection("notes").document(note_id).set(note_data)

    # Update user stats
    try:
        fs.update_user_stats(uid, "total_notes")
    except Exception:
        pass

    # Create notification
    fs.create_notification(uid, "upload", "Upload Successful", f'"{file.filename}" has been uploaded successfully.')

    return NoteUploadResponse(
        note_id=note_id,
        file_name=file.filename,
        file_url=file_url,
        subject=subject,
        file_size=len(file_bytes),
        message="Note uploaded and processed successfully!"
    )


@router.get("/", response_model=List[NoteMetadata])
async def list_notes(
    subject: Optional[str] = None,
    token_data: dict = Depends(get_current_user)
):
    """List all notes for the current user, optionally filtered by subject."""
    uid = token_data.get("uid")
    try:
        notes = fs.get_user_notes(uid)
        if subject:
            notes = [n for n in notes if n.get("subject", "").lower() == subject.lower()]
        return [NoteMetadata(**{k: v for k, v in n.items() if k != "extracted_text"}) for n in notes]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{note_id}")
async def get_note(note_id: str, token_data: dict = Depends(get_current_user)):
    """Get a single note's metadata (without full extracted text)."""
    uid = token_data.get("uid")
    note = fs.get_note(note_id, uid)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found.")
    # Exclude full extracted_text from response (too large)
    note_response = {k: v for k, v in note.items() if k != "extracted_text"}
    return note_response


@router.delete("/{note_id}", response_model=SuccessResponse)
async def delete_note(note_id: str, token_data: dict = Depends(get_current_user)):
    """Delete a note and its file from storage."""
    uid = token_data.get("uid")
    deleted = fs.delete_note(note_id, uid)
    if not deleted:
        raise HTTPException(status_code=404, detail="Note not found or unauthorized.")
    try:
        fs.update_user_stats(uid, "total_notes", -1)
    except Exception:
        pass
    return SuccessResponse(message="Note deleted successfully.")
