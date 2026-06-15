"""
Admin Router
Admin-only endpoints for user management, platform stats, and announcements.
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import List
from middleware.auth_middleware import require_admin
from models.schemas import AdminUserView, AnnouncementCreate, PlatformStats, SuccessResponse
from config.firebase_config import get_firestore_client, get_auth_client
from services.firebase_service import now_iso
import uuid

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.get("/users", response_model=List[AdminUserView])
async def list_users(admin: dict = Depends(require_admin)):
    """Get all users (admin only)."""
    db = get_firestore_client()
    users_docs = db.collection("users").stream()
    users = []
    for doc in users_docs:
        data = doc.to_dict()
        # Count user's content
        notes_count = len(list(db.collection("notes").where("user_id", "==", data["uid"]).limit(100).stream()))
        quizzes_count = len(list(db.collection("quizzes").where("user_id", "==", data["uid"]).limit(100).stream()))
        users.append(AdminUserView(
            uid=data.get("uid", ""),
            email=data.get("email", ""),
            display_name=data.get("display_name"),
            role=data.get("role", "student"),
            created_at=data.get("created_at"),
            notes_count=notes_count,
            quizzes_count=quizzes_count,
        ))
    return users


@router.delete("/users/{uid}", response_model=SuccessResponse)
async def delete_user(uid: str, admin: dict = Depends(require_admin)):
    """Delete a user account and all their data (admin only)."""
    auth = get_auth_client()
    db = get_firestore_client()

    # Delete from Firebase Auth
    try:
        auth.delete_user(uid)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to delete auth user: {str(e)}")

    # Delete user's Firestore data
    collections = ["notes", "summaries", "quizzes", "flashcards", "chatHistory", "notifications"]
    for collection in collections:
        docs = db.collection(collection).where("user_id", "==", uid).stream()
        batch = db.batch()
        for doc in docs:
            batch.delete(doc.reference)
        batch.commit()

    # Delete user profile
    db.collection("users").document(uid).delete()
    return SuccessResponse(message=f"User {uid} and all their data have been deleted.")


@router.patch("/users/{uid}/role", response_model=SuccessResponse)
async def update_user_role(uid: str, role: str, admin: dict = Depends(require_admin)):
    """Change a user's role (admin only)."""
    if role not in ["student", "admin"]:
        raise HTTPException(status_code=400, detail="Role must be 'student' or 'admin'.")
    db = get_firestore_client()
    db.collection("users").document(uid).update({"role": role})
    return SuccessResponse(message=f"User role updated to '{role}'.")


@router.get("/stats", response_model=PlatformStats)
async def get_platform_stats(admin: dict = Depends(require_admin)):
    """Get platform-wide statistics (admin only)."""
    db = get_firestore_client()

    total_users = len(list(db.collection("users").stream()))
    total_notes = len(list(db.collection("notes").stream()))
    total_summaries = len(list(db.collection("summaries").stream()))
    total_quizzes = len(list(db.collection("quizzes").stream()))

    # Estimate storage (sum of file sizes)
    notes_docs = db.collection("notes").stream()
    total_bytes = sum(doc.to_dict().get("file_size", 0) for doc in notes_docs)
    total_storage_mb = round(total_bytes / (1024 * 1024), 2)

    # Active users today (created notifications today)
    from datetime import datetime, timezone
    today = datetime.now(timezone.utc).date().isoformat()
    notifs_today = db.collection("notifications").where("created_at", ">=", today).stream()
    active_uids = set(n.to_dict().get("user_id") for n in notifs_today)

    return PlatformStats(
        total_users=total_users,
        total_notes=total_notes,
        total_summaries=total_summaries,
        total_quizzes=total_quizzes,
        total_storage_mb=total_storage_mb,
        active_users_today=len(active_uids),
    )


@router.post("/announcements", response_model=SuccessResponse)
async def create_announcement(announcement: AnnouncementCreate, admin: dict = Depends(require_admin)):
    """Send an announcement to all users or a specific role (admin only)."""
    db = get_firestore_client()
    query = db.collection("users")
    if announcement.target_role:
        query = query.where("role", "==", announcement.target_role)

    users = query.stream()
    batch = db.batch()
    notif_ref_template = db.collection("notifications")

    count = 0
    for user in users:
        notif_id = str(uuid.uuid4())
        notif_ref = notif_ref_template.document(notif_id)
        batch.set(notif_ref, {
            "notification_id": notif_id,
            "user_id": user.id,
            "type": "announcement",
            "title": announcement.title,
            "message": announcement.message,
            "read": False,
            "created_at": now_iso(),
        })
        count += 1

    batch.commit()
    return SuccessResponse(message=f"Announcement sent to {count} users.")


@router.get("/announcements")
async def list_announcements(admin: dict = Depends(require_admin)):
    """List recent announcements (admin only)."""
    db = get_firestore_client()
    docs = (db.collection("notifications")
            .where("type", "==", "announcement")
            .order_by("created_at", direction="DESCENDING")
            .limit(50)
            .stream())
    return [doc.to_dict() for doc in docs]
