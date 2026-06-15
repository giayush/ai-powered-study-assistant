"""
Summaries Router
AI-powered summary generation from uploaded notes using Gemini.
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import List
from middleware.auth_middleware import get_current_user
from services import firebase_service as fs
from services.gemini_service import generate_summary
from models.schemas import SummaryRequest, SummaryResponse, SuccessResponse

router = APIRouter(prefix="/api/summaries", tags=["Summaries"])


@router.post("/generate", response_model=SummaryResponse)
async def create_summary(request: SummaryRequest, token_data: dict = Depends(get_current_user)):
    """Generate an AI summary from a note using Gemini."""
    uid = token_data.get("uid")

    # Retrieve note
    note = fs.get_note(request.note_id, uid)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found.")

    extracted_text = note.get("extracted_text", "")
    if not extracted_text.strip():
        raise HTTPException(status_code=422, detail="This note has no readable text content.")

    # Generate with Gemini
    try:
        content = await generate_summary(extracted_text, request.summary_type.value)
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI generation failed: {str(e)}")

    # Save to Firestore
    summary_id = fs.save_summary(uid, request.note_id, request.summary_type.value, content)

    # Update user stats & notification
    try:
        fs.update_user_stats(uid, "total_summaries")
        fs.create_notification(uid, "summary", "Summary Generated",
                               f"Summary for '{note['file_name']}' is ready!")
    except Exception:
        pass

    from services.firebase_service import now_iso
    return SummaryResponse(
        summary_id=summary_id,
        note_id=request.note_id,
        summary_type=request.summary_type.value,
        content=content,
        created_at=now_iso(),
    )


@router.get("/", response_model=List[SummaryResponse])
async def list_summaries(note_id: str = None, token_data: dict = Depends(get_current_user)):
    """Get all summaries for the current user."""
    uid = token_data.get("uid")
    summaries = fs.get_user_summaries(uid, note_id)
    return [SummaryResponse(**s) for s in summaries]


@router.delete("/{summary_id}", response_model=SuccessResponse)
async def delete_summary(summary_id: str, token_data: dict = Depends(get_current_user)):
    """Delete a summary."""
    uid = token_data.get("uid")
    from config.firebase_config import get_firestore_client
    db = get_firestore_client()
    doc = db.collection("summaries").document(summary_id).get()
    if not doc.exists or doc.to_dict().get("user_id") != uid:
        raise HTTPException(status_code=404, detail="Summary not found.")
    db.collection("summaries").document(summary_id).delete()
    return SuccessResponse(message="Summary deleted.")
