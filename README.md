# AI-Powered Study Assistant 🎓

A full-stack AI-powered study platform built with **FastAPI** (Python), **Firebase**, and **Google Gemini AI**.

## ✨ Features

| Feature | Description |
|---|---|
| 🔐 **Firebase Auth** | Email/password + Google Sign-In, password reset |
| 📤 **Notes Upload** | PDF, DOCX, TXT with drag-and-drop, Firebase Storage |
| 📝 **AI Summaries** | Concise, detailed, key points, concept extraction |
| 📊 **AI Quizzes** | MCQ + True/False, difficulty levels, timer, scoring |
| 🃏 **Flashcards** | 3D flip cards, difficult marking, shuffle mode |
| 💬 **AI Chat** | Context-aware chat with your notes |
| 📈 **Analytics** | Charts for uploads, scores, subject strengths |
| ⚙️ **Admin Panel** | User management, platform stats, announcements |
| 🌙 **Dark/Light Mode** | Full theme toggle |
| 📱 **Mobile Responsive** | Works on all screen sizes |

---

## 🚀 Quick Start

### 1. Clone & Setup

```bash
cd "AI-Powered Study Assistant"
```

### 2. Firebase Setup

1. Create a Firebase project at [console.firebase.google.com](https://console.firebase.google.com)
2. Enable **Authentication** → Email/Password + Google providers
3. Create a **Firestore Database** (start in test mode, then apply rules)
4. Enable **Firebase Storage**
5. Go to **Project Settings → Service Accounts** → Generate new private key → save as `backend/serviceAccountKey.json`
6. Go to **Project Settings → General → Your apps** → copy the `firebaseConfig` object

### 3. Frontend Firebase Config

Edit [`frontend/js/firebase-init.js`](frontend/js/firebase-init.js) and replace:

```javascript
const firebaseConfig = {
  apiKey: "YOUR_API_KEY",           // ← Replace
  authDomain: "YOUR_PROJECT.firebaseapp.com",
  projectId: "YOUR_PROJECT_ID",
  storageBucket: "YOUR_PROJECT.appspot.com",
  messagingSenderId: "YOUR_SENDER_ID",
  appId: "YOUR_APP_ID"
};
```

### 4. Backend Environment

```bash
cd backend
copy .env.example .env
```

Edit `.env`:
```env
GEMINI_API_KEY=your_gemini_api_key_from_aistudio.google.com
FIREBASE_PROJECT_ID=your_project_id
FIREBASE_STORAGE_BUCKET=your_project_id.appspot.com
```

Get a Gemini API key at [aistudio.google.com](https://aistudio.google.com/app/apikey)

### 5. Install Python Dependencies

```bash
cd backend
python -m venv venv
venv\Scripts\activate      # Windows
# source venv/bin/activate  # Mac/Linux
pip install -r requirements.txt
```

### 6. Run the Backend

```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

✅ Backend running at: http://localhost:8000  
📖 API Docs at: http://localhost:8000/api/docs  
🌐 Frontend at: http://localhost:8000

### 7. Deploy Firestore Rules (Optional)

```bash
npm install -g firebase-tools
firebase login
firebase deploy --only firestore:rules,storage
```

---

## 📁 Project Structure

```
AI-Powered Study Assistant/
├── backend/
│   ├── main.py              # FastAPI entry point
│   ├── requirements.txt
│   ├── .env                 # Your config (not committed)
│   ├── serviceAccountKey.json  # Firebase Admin key (not committed)
│   ├── config/
│   │   ├── firebase_config.py
│   │   └── gemini_config.py
│   ├── routers/             # API endpoints
│   │   ├── auth.py
│   │   ├── notes.py
│   │   ├── summaries.py
│   │   ├── quizzes.py
│   │   ├── flashcards.py
│   │   ├── chat.py
│   │   ├── analytics.py
│   │   ├── notifications.py
│   │   └── admin.py
│   ├── services/
│   │   ├── firebase_service.py
│   │   ├── gemini_service.py
│   │   └── file_service.py
│   ├── middleware/
│   │   └── auth_middleware.py
│   └── models/
│       └── schemas.py
├── frontend/
│   ├── index.html           # Landing page
│   ├── login.html
│   ├── signup.html
│   ├── dashboard.html
│   ├── notes.html
│   ├── upload.html
│   ├── summary.html
│   ├── quiz.html
│   ├── flashcards.html
│   ├── chat.html
│   ├── analytics.html
│   ├── profile.html
│   ├── admin.html
│   ├── css/
│   │   ├── main.css         # Design tokens, global styles
│   │   ├── sidebar.css
│   │   └── animations.css
│   └── js/
│       ├── firebase-init.js # ← EDIT THIS with your config
│       ├── auth.js
│       ├── api.js
│       ├── sidebar.js
│       └── notifications.js
├── firestore.rules
├── storage.rules
└── README.md
```

---

## 🔐 Security Notes

- Never commit `serviceAccountKey.json` or `.env` to version control
- Add to `.gitignore`:
  ```
  backend/serviceAccountKey.json
  backend/.env
  ```
- The `GEMINI_API_KEY` should be kept server-side (in `.env`) — it is never exposed to the browser
- Firebase ID tokens are verified server-side on every protected endpoint

---

## 🌐 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/auth/verify` | Verify token, create user profile |
| `GET` | `/api/auth/profile` | Get user profile |
| `POST` | `/api/notes/upload` | Upload PDF/DOCX/TXT |
| `GET` | `/api/notes/` | List user's notes |
| `DELETE` | `/api/notes/{id}` | Delete a note |
| `POST` | `/api/summaries/generate` | Generate AI summary |
| `POST` | `/api/quizzes/generate` | Generate AI quiz |
| `POST` | `/api/quizzes/submit` | Submit answers, get score |
| `POST` | `/api/flashcards/generate` | Generate flashcards |
| `POST` | `/api/chat/message` | Send chat message |
| `GET` | `/api/analytics/dashboard` | Get analytics data |
| `GET` | `/api/admin/users` | List all users (admin) |
| `GET` | `/api/admin/stats` | Platform statistics (admin) |

Full docs: `http://localhost:8000/api/docs`

---

## 🛠 Tech Stack

- **Frontend**: HTML5, Vanilla CSS, JavaScript (ES Modules)
- **Backend**: Python 3.11+, FastAPI, Uvicorn
- **AI**: Google Gemini 1.5 Pro & Flash
- **Database**: Firebase Firestore
- **Storage**: Firebase Storage
- **Auth**: Firebase Authentication
- **Charts**: Chart.js 4

---

## 🎓 Making a User Admin

In Firebase Console → Firestore → `users` collection → find the user document → change `role` field from `"student"` to `"admin"`.

Or call the API:
```bash
curl -X PATCH "http://localhost:8000/api/admin/users/{uid}/role?role=admin" \
  -H "Authorization: Bearer {admin_token}"
```
