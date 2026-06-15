"""
Flashcards Router
AI flashcard generation, retrieval, and difficulty marking.
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import List
from middleware.auth_middleware import get_current_user
from services import firebase_service as fs
from services.gemini_service import generate_flashcards
from models.schemas import (
    FlashcardGenerateRequest, FlashcardSetResponse,
    FlashcardUpdateRequest, Flashcard, SuccessResponse
)
from services.firebase_service import now_iso

router = APIRouter(prefix="/api/flashcards", tags=["Flashcards"])


@router.post("/generate", response_model=FlashcardSetResponse)
async def create_flashcards(request: FlashcardGenerateRequest, token_data: dict = Depends(get_current_user)):
    """Generate AI flashcards from a note."""
    uid = token_data.get("uid")

    note = fs.get_note(request.note_id, uid)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found.")

    extracted_text = note.get("extracted_text", "")
    if not extracted_text.strip():
        raise HTTPException(status_code=422, detail="This note has no readable text content.")

    try:
        cards_raw = await generate_flashcards(extracted_text, request.num_cards)
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI generation failed: {str(e)}")

    cards = [Flashcard(**c) for c in cards_raw]
    title = f"Flashcards: {note['file_name'].rsplit('.', 1)[0]}"

    set_id = fs.save_flashcard_set(
        uid, request.note_id, title,
        [c.model_dump() for c in cards]
    )

    try:
        fs.update_user_stats(uid, "total_flashcards")
        fs.create_notification(uid, "flashcards", "Flashcards Ready",
                               f"{len(cards)} flashcards generated from '{note['file_name']}'!")
    except Exception:
        pass

    return FlashcardSetResponse(
        set_id=set_id,
        note_id=request.note_id,
        title=title,
        cards=cards,
        created_at=now_iso(),
    )


@router.get("/", response_model=List[FlashcardSetResponse])
async def list_flashcard_sets(token_data: dict = Depends(get_current_user)):
    """Get all flashcard sets for the current user."""
    uid = token_data.get("uid")
    sets = fs.get_user_flashcard_sets(uid)
    return [FlashcardSetResponse(**s) for s in sets]


@router.get("/{set_id}", response_model=FlashcardSetResponse)
async def get_flashcard_set(set_id: str, token_data: dict = Depends(get_current_user)):
    """Get a specific flashcard set."""
    uid = token_data.get("uid")
    card_set = fs.get_flashcard_set(set_id, uid)
    if not card_set:
        raise HTTPException(status_code=404, detail="Flashcard set not found.")
    return FlashcardSetResponse(**card_set)


@router.patch("/difficulty", response_model=SuccessResponse)
async def update_card_difficulty(
    update: FlashcardUpdateRequest,
    token_data: dict = Depends(get_current_user)
):
    """Mark or unmark a flashcard as difficult."""
    uid = token_data.get("uid")
    card_set = fs.get_flashcard_set(update.set_id, uid)
    if not card_set:
        raise HTTPException(status_code=404, detail="Flashcard set not found.")
    fs.update_flashcard_difficulty(update.set_id, update.card_id, update.is_difficult)
    status = "marked as difficult" if update.is_difficult else "marked as easy"
    return SuccessResponse(message=f"Card {status}.")


@router.delete("/{set_id}", response_model=SuccessResponse)
async def delete_flashcard_set(set_id: str, token_data: dict = Depends(get_current_user)):
    """Delete a flashcard set."""
    uid = token_data.get("uid")
    from config.firebase_config import get_firestore_client
    db = get_firestore_client()
    doc = db.collection("flashcards").document(set_id).get()
    if not doc.exists or doc.to_dict().get("user_id") != uid:
        raise HTTPException(status_code=404, detail="Flashcard set not found.")
    db.collection("flashcards").document(set_id).delete()
    return SuccessResponse(message="Flashcard set deleted.")
