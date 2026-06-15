/**
 * Auth Module
 * Handles Firebase authentication state, guards, and UI helpers.
 */
import { auth, googleProvider } from './firebase-init.js';
import {
  onAuthStateChanged,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  signInWithPopup,
  signOut,
  sendPasswordResetEmail,
  updateProfile,
} from "https://www.gstatic.com/firebasejs/10.12.0/firebase-auth.js";
import { authAPI } from './api.js';
import { showToast } from './notifications.js';

// ─── Auth State ───────────────────────────────────────────────
let currentUser = null;
let currentUserProfile = null;

export function getCurrentUser() { return currentUser; }
export function getCurrentProfile() { return currentUserProfile; }

// ─── Route Guards ─────────────────────────────────────────────
const PUBLIC_PAGES = ['index.html', 'login.html', 'signup.html', ''];
const AUTH_PAGES = ['login.html', 'signup.html'];

function getCurrentPage() {
  return window.location.pathname.split('/').pop() || '';
}

export function initAuthGuard() {
  onAuthStateChanged(auth, async (user) => {
    const page = getCurrentPage();
    if (user) {
      currentUser = user;
      if (AUTH_PAGES.includes(page)) {
        window.location.href = 'dashboard.html';
        return;
      }
      // Fetch backend profile
      try {
        currentUserProfile = await authAPI.verify();
        updateSidebarUser(currentUserProfile);
      } catch (e) {
        console.warn('Profile fetch failed:', e.message);
      }
      // Render page content
      document.body.classList.add('auth-loaded');
      document.dispatchEvent(new CustomEvent('auth:ready', { detail: { user, profile: currentUserProfile } }));
    } else {
      currentUser = null;
      currentUserProfile = null;
      if (!PUBLIC_PAGES.includes(page)) {
        window.location.href = 'login.html';
      }
    }
  });
}

// ─── Login ────────────────────────────────────────────────────
export async function loginWithEmail(email, password) {
  const cred = await signInWithEmailAndPassword(auth, email, password);
  return cred.user;
}

export async function loginWithGoogle() {
  const cred = await signInWithPopup(auth, googleProvider);
  return cred.user;
}

// ─── Signup ───────────────────────────────────────────────────
export async function signupWithEmail(email, password, displayName) {
  const cred = await createUserWithEmailAndPassword(auth, email, password);
  await updateProfile(cred.user, { displayName });
  await authAPI.verify(); // Create Firestore profile
  return cred.user;
}

// ─── Logout ───────────────────────────────────────────────────
export async function logout() {
  await signOut(auth);
  window.location.href = 'login.html';
}

// ─── Password Reset ───────────────────────────────────────────
export async function resetPassword(email) {
  await sendPasswordResetEmail(auth, email);
}

// ─── Update Sidebar User Info ─────────────────────────────────
function updateSidebarUser(profile) {
  const nameEl = document.getElementById('sidebar-user-name');
  const roleEl = document.getElementById('sidebar-user-role');
  const avatarEl = document.getElementById('sidebar-avatar');
  const topAvatarEl = document.getElementById('topbar-avatar');

  const name = profile?.display_name || currentUser?.displayName || 'Student';
  const role = profile?.role || 'student';
  const initial = name.charAt(0).toUpperCase();

  if (nameEl) nameEl.textContent = name;
  if (roleEl) roleEl.textContent = role.charAt(0).toUpperCase() + role.slice(1);
  if (avatarEl) avatarEl.textContent = initial;
  if (topAvatarEl) topAvatarEl.textContent = initial;

  // Show admin nav item if admin
  if (role === 'admin') {
    document.querySelectorAll('.admin-only').forEach(el => el.classList.remove('hidden'));
  }
}

// ─── Theme Toggle ─────────────────────────────────────────────
export function initTheme() {
  const saved = localStorage.getItem('theme') || 'dark';
  document.documentElement.setAttribute('data-theme', saved);
  updateThemeBtns(saved);
}

export function setTheme(theme) {
  document.documentElement.setAttribute('data-theme', theme);
  localStorage.setItem('theme', theme);
  updateThemeBtns(theme);
}

function updateThemeBtns(theme) {
  document.querySelectorAll('.theme-btn').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.theme === theme);
  });
}

// ─── Active Nav Link ──────────────────────────────────────────
export function setActiveNav() {
  const page = getCurrentPage();
  document.querySelectorAll('.nav-item').forEach(item => {
    const href = item.getAttribute('href') || '';
    item.classList.toggle('active', href.includes(page) && page !== '');
  });
}
