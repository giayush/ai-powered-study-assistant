/**
 * Firebase Initialization
 * Replace the firebaseConfig values with your actual Firebase project config.
 * Get these from: Firebase Console → Project Settings → General → Your apps
 */

// ─── Firebase Config ──────────────
const firebaseConfig = {
  apiKey: "AIzaSyAcGr9eKg70HmIrj_G5F--0ojll9Gi-KGo",
  authDomain: "ai-powered-study-assista-f99a7.firebaseapp.com",
  projectId: "ai-powered-study-assista-f99a7",
  storageBucket: "ai-powered-study-assista-f99a7.firebasestorage.app",
  messagingSenderId: "1009044394365", // Optional for core features
  appId: "1:1009044394365:web:7b9befe259beb256c03c14" // Optional for core features
};

// ─── Initialize Firebase ──────────────────────────────────────
import { initializeApp } from "https://www.gstatic.com/firebasejs/10.12.0/firebase-app.js";
import { getAuth, GoogleAuthProvider } from "https://www.gstatic.com/firebasejs/10.12.0/firebase-auth.js";
import { getFirestore } from "https://www.gstatic.com/firebasejs/10.12.0/firebase-firestore.js";
import { getStorage } from "https://www.gstatic.com/firebasejs/10.12.0/firebase-storage.js";

const app = initializeApp(firebaseConfig);
const auth = getAuth(app);
const db = getFirestore(app);
const storage = getStorage(app);
const googleProvider = new GoogleAuthProvider();

export { app, auth, db, storage, googleProvider };
