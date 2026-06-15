/**
 * API Client
 * All calls to the FastAPI backend.
 * Uses the Firebase ID token for authorization.
 */

const API_BASE = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
  ? 'http://127.0.0.1:8000'
  : window.location.origin;

// ─── Get Auth Token ───────────────────────────────────────────
async function getAuthToken() {
  const { auth } = await import('./firebase-init.js');
  const user = auth.currentUser;
  if (!user) throw new Error('Not authenticated');
  return user.getIdToken(true);
}

// ─── Core Fetch Wrapper ───────────────────────────────────────
async function apiRequest(method, endpoint, body = null, isFormData = false) {
  const token = await getAuthToken();

  const headers = { Authorization: `Bearer ${token}` };
  if (!isFormData && body) headers['Content-Type'] = 'application/json';

  const options = { method, headers };
  if (body) options.body = isFormData ? body : JSON.stringify(body);

  const response = await fetch(`${API_BASE}${endpoint}`, options);

  if (!response.ok) {
    let errorMsg = `HTTP ${response.status}`;
    try {
      const errData = await response.json();
      errorMsg = errData.detail || errData.error || errorMsg;
    } catch (_) {}
    throw new Error(errorMsg);
  }

  const contentType = response.headers.get('content-type');
  if (contentType && contentType.includes('application/json')) {
    return response.json();
  }
  return response.text();
}

// ─── Auth API ─────────────────────────────────────────────────
export const authAPI = {
  verify: ()              => apiRequest('POST', '/api/auth/verify'),
  getProfile: ()          => apiRequest('GET',  '/api/auth/profile'),
  updateProfile: (data)   => apiRequest('PUT',  '/api/auth/profile', data),
};

// ─── Notes API ────────────────────────────────────────────────
export const notesAPI = {
  upload: (formData)                => apiRequest('POST', '/api/notes/upload', formData, true),
  list: (subject = null)            => apiRequest('GET', `/api/notes/${subject ? `?subject=${subject}` : ''}`),
  get: (noteId)                     => apiRequest('GET', `/api/notes/${noteId}`),
  delete: (noteId)                  => apiRequest('DELETE', `/api/notes/${noteId}`),
};

// ─── Summaries API ────────────────────────────────────────────
export const summariesAPI = {
  generate: (noteId, type)          => apiRequest('POST', '/api/summaries/generate', { note_id: noteId, summary_type: type }),
  list: (noteId = null)             => apiRequest('GET', `/api/summaries/${noteId ? `?note_id=${noteId}` : ''}`),
  delete: (summaryId)               => apiRequest('DELETE', `/api/summaries/${summaryId}`),
};

// ─── Quizzes API ──────────────────────────────────────────────
export const quizzesAPI = {
  generate: (data)                  => apiRequest('POST', '/api/quizzes/generate', data),
  submit: (data)                    => apiRequest('POST', '/api/quizzes/submit', data),
  list: ()                          => apiRequest('GET', '/api/quizzes/'),
  get: (quizId)                     => apiRequest('GET', `/api/quizzes/${quizId}`),
  delete: (quizId)                  => apiRequest('DELETE', `/api/quizzes/${quizId}`),
};

// ─── Flashcards API ───────────────────────────────────────────
export const flashcardsAPI = {
  generate: (data)                  => apiRequest('POST', '/api/flashcards/generate', data),
  list: ()                          => apiRequest('GET', '/api/flashcards/'),
  get: (setId)                      => apiRequest('GET', `/api/flashcards/${setId}`),
  updateDifficulty: (data)          => apiRequest('PATCH', '/api/flashcards/difficulty', data),
  delete: (setId)                   => apiRequest('DELETE', `/api/flashcards/${setId}`),
};

// ─── Chat API ─────────────────────────────────────────────────
export const chatAPI = {
  sendMessage: (data)               => apiRequest('POST', '/api/chat/message', data),
  listConversations: ()             => apiRequest('GET', '/api/chat/conversations'),
  getConversation: (convId)         => apiRequest('GET', `/api/chat/conversations/${convId}`),
  deleteConversation: (convId)      => apiRequest('DELETE', `/api/chat/conversations/${convId}`),
};

// ─── Analytics API ────────────────────────────────────────────
export const analyticsAPI = {
  getDashboard: ()                  => apiRequest('GET', '/api/analytics/dashboard'),
  getStats: ()                      => apiRequest('GET', '/api/analytics/stats'),
  getRecentActivity: (limit = 10)   => apiRequest('GET', `/api/analytics/recent-activity?limit=${limit}`),
};

// ─── Notifications API ────────────────────────────────────────
export const notificationsAPI = {
  list: (limit = 20)                => apiRequest('GET', `/api/notifications/?limit=${limit}`),
  markRead: (id)                    => apiRequest('PATCH', `/api/notifications/${id}/read`),
  markAllRead: ()                   => apiRequest('PATCH', '/api/notifications/read-all'),
  delete: (id)                      => apiRequest('DELETE', `/api/notifications/${id}`),
};

// ─── Admin API ────────────────────────────────────────────────
export const adminAPI = {
  listUsers: ()                     => apiRequest('GET', '/api/admin/users'),
  deleteUser: (uid)                 => apiRequest('DELETE', `/api/admin/users/${uid}`),
  updateUserRole: (uid, role)       => apiRequest('PATCH', `/api/admin/users/${uid}/role?role=${role}`),
  getStats: ()                      => apiRequest('GET', '/api/admin/stats'),
  createAnnouncement: (data)        => apiRequest('POST', '/api/admin/announcements', data),
  listAnnouncements: ()             => apiRequest('GET', '/api/admin/announcements'),
};
