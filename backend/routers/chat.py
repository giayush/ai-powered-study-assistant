"""
Chat Router
Context-aware AI chat with uploaded notes using Gemini.
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import List
from middleware.auth_middleware import get_current_user
from services import firebase_service as fs
from services.gemini_service import chat_with_notes
from models.schemas import ChatRequest, ChatResponse, ChatMessage, SuccessResponse
from services.firebase_service import now_iso

router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.post("/message", response_model=ChatResponse)
async def send_message(request: ChatRequest, token_data: dict = Depends(get_current_user)):
    """Send a message and get a context-aware AI response based on note content."""
    uid = token_data.get("uid")

    # Validate note access
    note = fs.get_note(request.note_id, uid)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found.")

    extracted_text = note.get("extracted_text", "")
    if not extracted_text.strip():
        raise HTTPException(status_code=422, detail="This note has no readable text content.")

    # Get/create conversation
    conversation = fs.get_or_create_conversation(uid, request.note_id, request.conversation_id)
    conversation_id = conversation["conversation_id"]
    history = conversation.get("messages", [])

    # Save user message
    fs.add_chat_message(conversation_id, "user", request.message)

    # Generate AI response
    try:
        ai_result = await chat_with_notes(
            extracted_text,
            request.message,
            history,
            note.get("file_name", "notes")
        )
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI response failed: {str(e)}")

    # Save assistant response
    fs.add_chat_message(conversation_id, "assistant", ai_result["content"], ai_result["sources"])

    return ChatResponse(
        conversation_id=conversation_id,
        message=ChatMessage(
            role="assistant",
            content=ai_result["content"],
            timestamp=now_iso(),
            sources=ai_result["sources"],
        ),
        sources=ai_result["sources"],
    )


@router.get("/conversations", response_model=List[dict])
async def list_conversations(token_data: dict = Depends(get_current_user)):
    """Get all conversations for the current user."""
    uid = token_data.get("uid")
    conversations = fs.get_user_conversations(uid)
    # Return conversations without full messages for listing
    return [{k: v for k, v in c.items() if k != "messages"} for c in conversations]


@router.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str, token_data: dict = Depends(get_current_user)):
    """Get a specific conversation with all messages."""
    uid = token_data.get("uid")
    from config.firebase_config import get_firestore_client
    db = get_firestore_client()
    doc = db.collection("chatHistory").document(conversation_id).get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    data = doc.to_dict()
    if data.get("user_id") != uid:
        raise HTTPException(status_code=403, detail="Access denied.")
    return data


@router.delete("/conversations/{conversation_id}", response_model=SuccessResponse)
async def delete_conversation(conversation_id: str, token_data: dict = Depends(get_current_user)):
    """Delete a conversation."""
    uid = token_data.get("uid")
    from config.firebase_config import get_firestore_client
    db = get_firestore_client()
    doc = db.collection("chatHistory").document(conversation_id).get()
    if not doc.exists or doc.to_dict().get("user_id") != uid:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    db.collection("chatHistory").document(conversation_id).delete()
    return SuccessResponse(message="Conversation deleted.")
