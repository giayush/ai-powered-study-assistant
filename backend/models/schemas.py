"""
Pydantic schemas/models for all API request/response objects.
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# ─── Enums ────────────────────────────────────────────────────────────────────

class UserRole(str, Enum):
    student = "student"
    admin = "admin"

class SummaryType(str, Enum):
    concise = "concise"
    detailed = "detailed"
    key_points = "key_points"
    concepts = "concepts"

class QuizType(str, Enum):
    mcq = "mcq"
    true_false = "true_false"
    mixed = "mixed"

class Difficulty(str, Enum):
    easy = "easy"
    medium = "medium"
    hard = "hard"


# ─── User ─────────────────────────────────────────────────────────────────────

class UserProfile(BaseModel):
    uid: str
    email: str
    display_name: Optional[str] = None
    photo_url: Optional[str] = None
    role: UserRole = UserRole.student
    created_at: Optional[str] = None

class UserUpdateRequest(BaseModel):
    display_name: Optional[str] = None
    photo_url: Optional[str] = None


# ─── Notes ────────────────────────────────────────────────────────────────────

class NoteMetadata(BaseModel):
    note_id: str
    user_id: str
    file_name: str
    subject: str
    file_size: int
    file_type: str
    file_url: str
    upload_date: str
    summary_count: int = 0
    quiz_count: int = 0

class NoteUploadResponse(BaseModel):
    note_id: str
    file_name: str
    file_url: str
    subject: str
    file_size: int
    message: str


# ─── Summaries ────────────────────────────────────────────────────────────────

class SummaryRequest(BaseModel):
    note_id: str
    summary_type: SummaryType = SummaryType.concise

class SummaryResponse(BaseModel):
    summary_id: str
    note_id: str
    summary_type: str
    content: str
    created_at: str


# ─── Quizzes ──────────────────────────────────────────────────────────────────

class MCQOption(BaseModel):
    label: str
    text: str

class QuizQuestion(BaseModel):
    question_id: str
    question: str
    type: str  # "mcq" or "true_false"
    options: Optional[List[MCQOption]] = None
    correct_answer: str
    explanation: Optional[str] = None

class QuizGenerateRequest(BaseModel):
    note_id: str
    quiz_type: QuizType = QuizType.mcq
    difficulty: Difficulty = Difficulty.medium
    num_questions: int = Field(default=10, ge=3, le=20)

class QuizResponse(BaseModel):
    quiz_id: str
    note_id: str
    title: str
    questions: List[QuizQuestion]
    difficulty: str
    time_limit_seconds: int
    created_at: str

class QuizSubmitRequest(BaseModel):
    quiz_id: str
    answers: Dict[str, str]  # question_id -> answer
    time_taken_seconds: int

class QuizResult(BaseModel):
    quiz_id: str
    score: int
    total: int
    percentage: float
    time_taken_seconds: int
    question_results: List[Dict[str, Any]]
    completed_at: str


# ─── Flashcards ───────────────────────────────────────────────────────────────

class Flashcard(BaseModel):
    card_id: str
    question: str
    answer: str
    is_difficult: bool = False

class FlashcardGenerateRequest(BaseModel):
    note_id: str
    num_cards: int = Field(default=15, ge=5, le=30)

class FlashcardSetResponse(BaseModel):
    set_id: str
    note_id: str
    title: str
    cards: List[Flashcard]
    created_at: str

class FlashcardUpdateRequest(BaseModel):
    set_id: str
    card_id: str
    is_difficult: bool


# ─── Chat ─────────────────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str
    timestamp: str
    sources: Optional[List[str]] = None

class ChatRequest(BaseModel):
    note_id: str
    message: str
    conversation_id: Optional[str] = None

class ChatResponse(BaseModel):
    conversation_id: str
    message: ChatMessage
    sources: List[str] = []


# ─── Analytics ────────────────────────────────────────────────────────────────

class WeeklyUpload(BaseModel):
    week: str
    count: int

class QuizScoreEntry(BaseModel):
    date: str
    score: float
    subject: str

class SubjectStrength(BaseModel):
    subject: str
    avg_score: float
    total_quizzes: int

class AnalyticsDashboard(BaseModel):
    total_notes: int
    total_summaries: int
    total_quizzes: int
    total_flashcards: int
    total_study_hours: float
    weekly_uploads: List[WeeklyUpload]
    quiz_scores: List[QuizScoreEntry]
    subject_strengths: List[SubjectStrength]


# ─── Notifications ────────────────────────────────────────────────────────────

class Notification(BaseModel):
    notification_id: str
    user_id: str
    type: str
    title: str
    message: str
    read: bool = False
    created_at: str


# ─── Admin ────────────────────────────────────────────────────────────────────

class AdminUserView(BaseModel):
    uid: str
    email: str
    display_name: Optional[str]
    role: str
    created_at: Optional[str]
    notes_count: int = 0
    quizzes_count: int = 0

class AnnouncementCreate(BaseModel):
    title: str
    message: str
    target_role: Optional[str] = None  # None = all users

class PlatformStats(BaseModel):
    total_users: int
    total_notes: int
    total_summaries: int
    total_quizzes: int
    total_storage_mb: float
    active_users_today: int


# ─── Generic ──────────────────────────────────────────────────────────────────

class SuccessResponse(BaseModel):
    success: bool = True
    message: str

class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    detail: Optional[str] = None
