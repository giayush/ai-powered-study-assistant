"""
Authentication Router
Handles user profile creation/retrieval after Firebase Authentication.
"""
from fastapi import APIRouter, Depends, HTTPException
from middleware.auth_middleware import get_current_user
from services.firebase_service import get_or_create_user
from models.schemas import UserProfile, UserUpdateRequest, SuccessResponse
from config.firebase_config import get_firestore_client

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/verify", response_model=UserProfile)
async def verify_and_get_profile(token_data: dict = Depends(get_current_user)):
    """
    Called after frontend login. Verifies token and creates/returns user profile.
    """
    uid = token_data.get("uid")
    email = token_data.get("email", "")
    name = token_data.get("name") or token_data.get("display_name")
    picture = token_data.get("picture") or token_data.get("photo_url")

    user = get_or_create_user(uid, email, name, picture)
    return UserProfile(**user)


@router.get("/profile", response_model=UserProfile)
async def get_profile(token_data: dict = Depends(get_current_user)):
    """Get the current user's profile."""
    uid = token_data.get("uid")
    db = get_firestore_client()
    doc = db.collection("users").document(uid).get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="User profile not found.")
    return UserProfile(**doc.to_dict())


@router.put("/profile", response_model=UserProfile)
async def update_profile(
    update: UserUpdateRequest,
    token_data: dict = Depends(get_current_user)
):
    """Update display name or photo URL."""
    uid = token_data.get("uid")
    db = get_firestore_client()
    user_ref = db.collection("users").document(uid)
    doc = user_ref.get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="User profile not found.")

    update_data = {}
    if update.display_name is not None:
        update_data["display_name"] = update.display_name
    if update.photo_url is not None:
        update_data["photo_url"] = update.photo_url

    if update_data:
        user_ref.update(update_data)

    updated = user_ref.get().to_dict()
    return UserProfile(**updated)
