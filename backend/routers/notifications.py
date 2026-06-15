"""
Notifications Router
Manage user notifications.
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import List
from middleware.auth_middleware import get_current_user
from services import firebase_service as fs
from models.schemas import Notification, SuccessResponse

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])


@router.get("/", response_model=List[Notification])
async def get_notifications(limit: int = 20, token_data: dict = Depends(get_current_user)):
    """Get all notifications for the current user."""
    uid = token_data.get("uid")
    notifs = fs.get_user_notifications(uid, limit)
    return [Notification(**n) for n in notifs]


@router.patch("/{notification_id}/read", response_model=SuccessResponse)
async def mark_read(notification_id: str, token_data: dict = Depends(get_current_user)):
    """Mark a notification as read."""
    uid = token_data.get("uid")
    fs.mark_notification_read(notification_id, uid)
    return SuccessResponse(message="Notification marked as read.")


@router.patch("/read-all", response_model=SuccessResponse)
async def mark_all_read(token_data: dict = Depends(get_current_user)):
    """Mark all notifications as read."""
    uid = token_data.get("uid")
    from config.firebase_config import get_firestore_client
    db = get_firestore_client()
    docs = db.collection("notifications").where("user_id", "==", uid).where("read", "==", False).stream()
    batch = db.batch()
    for doc in docs:
        batch.update(doc.reference, {"read": True})
    batch.commit()
    return SuccessResponse(message="All notifications marked as read.")


@router.delete("/{notification_id}", response_model=SuccessResponse)
async def delete_notification(notification_id: str, token_data: dict = Depends(get_current_user)):
    uid = token_data.get("uid")
    from config.firebase_config import get_firestore_client
    db = get_firestore_client()
    doc = db.collection("notifications").document(notification_id).get()
    if not doc.exists or doc.to_dict().get("user_id") != uid:
        raise HTTPException(status_code=404, detail="Notification not found.")
    db.collection("notifications").document(notification_id).delete()
    return SuccessResponse(message="Notification deleted.")
