"""
Firebase Authentication Middleware
Verifies Firebase ID tokens on protected routes.
"""
from fastapi import HTTPException, Security, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from firebase_admin import auth
from config.firebase_config import get_firebase_app

security = HTTPBearer()


async def verify_token(credentials: HTTPAuthorizationCredentials = Security(security)) -> dict:
    """
    Verify a Firebase ID token from the Authorization header.
    Returns the decoded token claims dict on success.
    """
    try:
        get_firebase_app()
        token = credentials.credentials
        decoded_token = auth.verify_id_token(token)
        return decoded_token
    except auth.ExpiredIdTokenError:
        raise HTTPException(status_code=401, detail="Token has expired. Please log in again.")
    except auth.InvalidIdTokenError:
        raise HTTPException(status_code=401, detail="Invalid authentication token.")
    except auth.RevokedIdTokenError:
        raise HTTPException(status_code=401, detail="Token has been revoked. Please log in again.")
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Authentication failed: {str(e)}")


async def get_current_user(token_data: dict = Depends(verify_token)) -> dict:
    """Dependency that returns the current authenticated user's token data."""
    return token_data


async def require_admin(token_data: dict = Depends(verify_token)) -> dict:
    """Dependency that ensures the current user has admin role."""
    from config.firebase_config import get_firestore_client
    db = get_firestore_client()
    uid = token_data.get("uid")
    user_doc = db.collection("users").document(uid).get()

    if not user_doc.exists:
        raise HTTPException(status_code=403, detail="User profile not found.")

    user_data = user_doc.to_dict()
    if user_data.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required.")

    return {**token_data, "role": "admin"}
