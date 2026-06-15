"""
Firebase Admin SDK Configuration
Initializes Firebase Admin with service account credentials.
"""
import os
import firebase_admin
from firebase_admin import credentials, firestore, storage, auth
from dotenv import load_dotenv

load_dotenv()

_firebase_app = None
_init_error = None


def get_firebase_app():
    """Return the Firebase app, raising a clear error if not initialized."""
    global _firebase_app, _init_error
    if _init_error:
        raise RuntimeError(f"Firebase not initialized: {_init_error}")
    if _firebase_app is None:
        raise RuntimeError("Firebase not initialized. Please add serviceAccountKey.json and restart.")
    return _firebase_app


def get_firestore_client():
    """Return a Firestore client."""
    get_firebase_app()
    return firestore.client()


def get_storage_bucket():
    """Return the Firebase Storage bucket."""
    get_firebase_app()
    return storage.bucket()


def get_auth_client():
    """Return the Firebase Auth client."""
    get_firebase_app()
    return auth


# ─── Initialize on import (graceful — won't crash the server on startup) ─────
def _init_firebase():
    global _firebase_app, _init_error
    try:
        # Reuse existing app if already initialized
        if firebase_admin._apps:
            _firebase_app = firebase_admin.get_app()
            print("[OK] Firebase Admin SDK already initialized")
            return

        service_account_path = os.getenv(
            "FIREBASE_SERVICE_ACCOUNT_PATH", "./serviceAccountKey.json"
        )
        storage_bucket = os.getenv("FIREBASE_STORAGE_BUCKET", "")

        if not os.path.exists(service_account_path):
            _init_error = f"serviceAccountKey.json not found at '{service_account_path}'"
            print(f"[WARN] Firebase: {_init_error}")
            print("   -> Get it from: Firebase Console -> Project Settings -> Service Accounts -> Generate key")
            return

        placeholder = "your_firebase_project_id.appspot.com"
        if not storage_bucket or storage_bucket == placeholder:
            _init_error = "FIREBASE_STORAGE_BUCKET not configured in .env"
            print(f"[WARN] Firebase: {_init_error}")
            return

        cred = credentials.Certificate(service_account_path)
        _firebase_app = firebase_admin.initialize_app(cred, {"storageBucket": storage_bucket})
        print("[OK] Firebase Admin SDK initialized successfully")

    except Exception as e:
        _init_error = str(e)
        print(f"[WARN] Firebase initialization failed: {e}")


_init_firebase()
