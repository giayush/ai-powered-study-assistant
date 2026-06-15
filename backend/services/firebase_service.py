"""
Firebase Service
Helper functions for Firestore and Storage operations.
"""
import uuid
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from config.firebase_config import get_firestore_client, get_storage_bucket


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ─── User Operations ──────────────────────────────────────────────────────────

def get_or_create_user(uid: str, email: str, display_name: Optional[str] = None, photo_url: Optional[str] = None) -> Dict:
    """Get existing user profile or create a new one in Firestore."""
    db = get_firestore_client()
    user_ref = db.collection("users").document(uid)
    user_doc = user_ref.get()

    if user_doc.exists:
        return user_doc.to_dict()

    # Create new user profile
    user_data = {
        "uid": uid,
        "email": email,
        "display_name": display_name or email.split("@")[0],
        "photo_url": photo_url or "",
        "role": "student",
        "created_at": now_iso(),
        "stats": {
            "total_notes": 0,
            "total_summaries": 0,
            "total_quizzes": 0,
            "total_flashcards": 0,
        }
    }
    user_ref.set(user_data)
    return user_data


def update_user_stats(uid: str, field: str, increment: int = 1):
    """Increment a user stat counter."""
    db = get_firestore_client()
    from google.cloud.firestore_v1 import Increment
    db.collection("users").document(uid).update({
        f"stats.{field}": Increment(increment)
    })


# ─── Notes Operations ─────────────────────────────────────────────────────────

def save_note_metadata(
    uid: str, file_name: str, subject: str,
    file_size: int, file_type: str, file_url: str, extracted_text: str
) -> str:
    """Save note metadata and extracted text to Firestore. Returns note_id."""
    db = get_firestore_client()
    note_id = str(uuid.uuid4())
    note_data = {
        "note_id": note_id,
        "user_id": uid,
        "file_name": file_name,
        "subject": subject,
        "file_size": file_size,
        "file_type": file_type,
        "file_url": file_url,
        "extracted_text": extracted_text,
        "upload_date": now_iso(),
        "summary_count": 0,
        "quiz_count": 0,
        "flashcard_count": 0,
    }
    db.collection("notes").document(note_id).set(note_data)
    return note_id


def get_user_notes(uid: str) -> List[Dict]:
    """Retrieve all notes for a user."""
    db = get_firestore_client()
    docs = db.collection("notes").where("user_id", "==", uid).stream()
    notes = [doc.to_dict() for doc in docs]
    notes.sort(key=lambda x: x.get("upload_date", ""), reverse=True)
    return notes


def get_note(note_id: str, uid: str) -> Optional[Dict]:
    """Get a single note, verifying ownership."""
    db = get_firestore_client()
    doc = db.collection("notes").document(note_id).get()
    if not doc.exists:
        return None
    data = doc.to_dict()
    if data.get("user_id") != uid:
        return None
    return data


def delete_note(note_id: str, uid: str) -> bool:
    """Delete a note and its file from Storage."""
    db = get_firestore_client()
    doc = db.collection("notes").document(note_id).get()
    if not doc.exists:
        return False
    data = doc.to_dict()
    if data.get("user_id") != uid:
        return False

    # Delete from Storage
    try:
        bucket = get_storage_bucket()
        blob_path = f"notes/{uid}/{note_id}/{data['file_name']}"
        blob = bucket.blob(blob_path)
        if blob.exists():
            blob.delete()
    except Exception:
        pass  # Continue even if storage delete fails

    db.collection("notes").document(note_id).delete()
    return True


def upload_file_to_storage(file_bytes: bytes, uid: str, note_id: str, file_name: str, content_type: str) -> str:
    """Upload file to Firebase Storage and return the public URL."""
    bucket = get_storage_bucket()
    blob_path = f"notes/{uid}/{note_id}/{file_name}"
    blob = bucket.blob(blob_path)
    blob.upload_from_string(file_bytes, content_type=content_type)
    blob.make_public()
    return blob.public_url


# ─── Summaries Operations ─────────────────────────────────────────────────────

def save_summary(uid: str, note_id: str, summary_type: str, content: str) -> str:
    """Save AI-generated summary to Firestore. Returns summary_id."""
    db = get_firestore_client()
    summary_id = str(uuid.uuid4())
    db.collection("summaries").document(summary_id).set({
        "summary_id": summary_id,
        "user_id": uid,
        "note_id": note_id,
        "summary_type": summary_type,
        "content": content,
        "created_at": now_iso(),
    })
    db.collection("notes").document(note_id).update({"summary_count": _increment(1)})
    return summary_id


def get_user_summaries(uid: str, note_id: Optional[str] = None) -> List[Dict]:
    db = get_firestore_client()
    query = db.collection("summaries").where("user_id", "==", uid)
    if note_id:
        query = query.where("note_id", "==", note_id)
    return [doc.to_dict() for doc in query.order_by("created_at", direction="DESCENDING").stream()]


# ─── Quiz Operations ──────────────────────────────────────────────────────────

def save_quiz(uid: str, note_id: str, title: str, questions: list, difficulty: str, time_limit: int) -> str:
    db = get_firestore_client()
    quiz_id = str(uuid.uuid4())
    db.collection("quizzes").document(quiz_id).set({
        "quiz_id": quiz_id,
        "user_id": uid,
        "note_id": note_id,
        "title": title,
        "questions": questions,
        "difficulty": difficulty,
        "time_limit_seconds": time_limit,
        "created_at": now_iso(),
        "completed": False,
        "score": None,
    })
    return quiz_id


def save_quiz_result(quiz_id: str, uid: str, score: int, total: int, time_taken: int, question_results: list):
    db = get_firestore_client()
    percentage = round((score / total) * 100, 1) if total > 0 else 0
    completed_at = now_iso()
    db.collection("quizzes").document(quiz_id).update({
        "completed": True,
        "score": score,
        "total": total,
        "percentage": percentage,
        "time_taken_seconds": time_taken,
        "question_results": question_results,
        "completed_at": completed_at,
    })
    # Save to analytics
    db.collection("analytics").document(uid).collection("quiz_scores").add({
        "quiz_id": quiz_id,
        "score": percentage,
        "date": completed_at,
    })


def get_quiz(quiz_id: str, uid: str) -> Optional[Dict]:
    db = get_firestore_client()
    doc = db.collection("quizzes").document(quiz_id).get()
    if not doc.exists:
        return None
    data = doc.to_dict()
    if data.get("user_id") != uid:
        return None
    return data


def get_user_quizzes(uid: str) -> List[Dict]:
    db = get_firestore_client()
    docs = db.collection("quizzes").where("user_id", "==", uid).order_by("created_at", direction="DESCENDING").stream()
    return [doc.to_dict() for doc in docs]


# ─── Flashcard Operations ─────────────────────────────────────────────────────

def save_flashcard_set(uid: str, note_id: str, title: str, cards: list) -> str:
    db = get_firestore_client()
    set_id = str(uuid.uuid4())
    db.collection("flashcards").document(set_id).set({
        "set_id": set_id,
        "user_id": uid,
        "note_id": note_id,
        "title": title,
        "cards": cards,
        "created_at": now_iso(),
    })
    return set_id


def get_user_flashcard_sets(uid: str) -> List[Dict]:
    db = get_firestore_client()
    docs = db.collection("flashcards").where("user_id", "==", uid).order_by("created_at", direction="DESCENDING").stream()
    return [doc.to_dict() for doc in docs]


def get_flashcard_set(set_id: str, uid: str) -> Optional[Dict]:
    db = get_firestore_client()
    doc = db.collection("flashcards").document(set_id).get()
    if not doc.exists:
        return None
    data = doc.to_dict()
    if data.get("user_id") != uid:
        return None
    return data


def update_flashcard_difficulty(set_id: str, card_id: str, is_difficult: bool):
    db = get_firestore_client()
    doc = db.collection("flashcards").document(set_id).get()
    if not doc.exists:
        return
    data = doc.to_dict()
    cards = data.get("cards", [])
    for card in cards:
        if card["card_id"] == card_id:
            card["is_difficult"] = is_difficult
            break
    db.collection("flashcards").document(set_id).update({"cards": cards})


# ─── Chat Operations ──────────────────────────────────────────────────────────

def get_or_create_conversation(uid: str, note_id: str, conversation_id: Optional[str] = None) -> Dict:
    db = get_firestore_client()
    if conversation_id:
        doc = db.collection("chatHistory").document(conversation_id).get()
        if doc.exists:
            return doc.to_dict()

    conv_id = str(uuid.uuid4())
    conv_data = {
        "conversation_id": conv_id,
        "user_id": uid,
        "note_id": note_id,
        "messages": [],
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    db.collection("chatHistory").document(conv_id).set(conv_data)
    return conv_data


def add_chat_message(conversation_id: str, role: str, content: str, sources: list = None):
    db = get_firestore_client()
    from google.cloud.firestore_v1 import ArrayUnion
    message = {
        "role": role,
        "content": content,
        "timestamp": now_iso(),
        "sources": sources or []
    }
    db.collection("chatHistory").document(conversation_id).update({
        "messages": ArrayUnion([message]),
        "updated_at": now_iso(),
    })


def get_user_conversations(uid: str) -> List[Dict]:
    db = get_firestore_client()
    docs = db.collection("chatHistory").where("user_id", "==", uid).order_by("updated_at", direction="DESCENDING").stream()
    return [doc.to_dict() for doc in docs]


# ─── Notifications ────────────────────────────────────────────────────────────

def create_notification(uid: str, notif_type: str, title: str, message: str):
    db = get_firestore_client()
    notif_id = str(uuid.uuid4())
    db.collection("notifications").document(notif_id).set({
        "notification_id": notif_id,
        "user_id": uid,
        "type": notif_type,
        "title": title,
        "message": message,
        "read": False,
        "created_at": now_iso(),
    })


def get_user_notifications(uid: str, limit: int = 20) -> List[Dict]:
    db = get_firestore_client()
    docs = (db.collection("notifications")
            .where("user_id", "==", uid)
            .order_by("created_at", direction="DESCENDING")
            .limit(limit)
            .stream())
    return [doc.to_dict() for doc in docs]


def mark_notification_read(notification_id: str, uid: str):
    db = get_firestore_client()
    db.collection("notifications").document(notification_id).update({"read": True})


# ─── Analytics ────────────────────────────────────────────────────────────────

def get_user_analytics(uid: str) -> Dict:
    db = get_firestore_client()
    notes = db.collection("notes").where("user_id", "==", uid).stream()
    summaries = db.collection("summaries").where("user_id", "==", uid).stream()
    quizzes = list(db.collection("quizzes").where("user_id", "==", uid).stream())
    flashcards = db.collection("flashcards").where("user_id", "==", uid).stream()

    notes_list = [n.to_dict() for n in notes]
    quiz_list = [q.to_dict() for q in quizzes]

    # Weekly uploads (last 7 weeks)
    from collections import defaultdict
    weekly = defaultdict(int)
    for note in notes_list:
        try:
            dt = datetime.fromisoformat(note["upload_date"].replace("Z", "+00:00"))
            week_key = dt.strftime("%Y-W%W")
            weekly[week_key] += 1
        except Exception:
            pass

    # Quiz scores
    quiz_scores = []
    for q in quiz_list:
        if q.get("completed") and q.get("percentage") is not None:
            quiz_scores.append({
                "date": q.get("completed_at", ""),
                "score": q.get("percentage", 0),
                "subject": ""
            })

    # Subject strengths from notes
    subject_scores = defaultdict(list)
    for q in quiz_list:
        if q.get("completed"):
            note_doc = db.collection("notes").document(q.get("note_id", "")).get()
            if note_doc.exists:
                subject = note_doc.to_dict().get("subject", "General")
                subject_scores[subject].append(q.get("percentage", 0))

    subject_strengths = []
    for subject, scores in subject_scores.items():
        subject_strengths.append({
            "subject": subject,
            "avg_score": round(sum(scores) / len(scores), 1),
            "total_quizzes": len(scores)
        })

    return {
        "total_notes": len(notes_list),
        "total_summaries": len(list(summaries)),
        "total_quizzes": len(quiz_list),
        "total_flashcards": len(list(flashcards)),
        "total_study_hours": round(len(quiz_list) * 0.5 + len(notes_list) * 0.25, 1),
        "weekly_uploads": [{"week": k, "count": v} for k, v in sorted(weekly.items())[-7:]],
        "quiz_scores": quiz_scores[-20:],
        "subject_strengths": subject_strengths,
    }


def _increment(value):
    from google.cloud.firestore_v1 import Increment
    return Increment(value)
