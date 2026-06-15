"""
Analytics Router
User progress, charts data, and study statistics.
"""
from fastapi import APIRouter, Depends
from middleware.auth_middleware import get_current_user
from services import firebase_service as fs
from models.schemas import AnalyticsDashboard

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/dashboard", response_model=AnalyticsDashboard)
async def get_analytics(token_data: dict = Depends(get_current_user)):
    """Get full analytics dashboard data for the current user."""
    uid = token_data.get("uid")
    data = fs.get_user_analytics(uid)
    return AnalyticsDashboard(**data)


@router.get("/stats")
async def get_quick_stats(token_data: dict = Depends(get_current_user)):
    """Get quick statistics for dashboard cards."""
    uid = token_data.get("uid")
    from config.firebase_config import get_firestore_client
    db = get_firestore_client()

    user_doc = db.collection("users").document(uid).get()
    if user_doc.exists:
        stats = user_doc.to_dict().get("stats", {})
    else:
        stats = {}

    return {
        "total_notes": stats.get("total_notes", 0),
        "total_summaries": stats.get("total_summaries", 0),
        "total_quizzes": stats.get("total_quizzes", 0),
        "total_flashcards": stats.get("total_flashcards", 0),
    }


@router.get("/recent-activity")
async def get_recent_activity(limit: int = 10, token_data: dict = Depends(get_current_user)):
    """Get recent activity feed for the dashboard."""
    uid = token_data.get("uid")
    notifications = fs.get_user_notifications(uid, limit)
    return {"activities": notifications}
