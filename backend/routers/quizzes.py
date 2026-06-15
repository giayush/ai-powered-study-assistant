"""
Quizzes Router
AI quiz generation, submission, scoring, and history.
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import List
from middleware.auth_middleware import get_current_user
from services import firebase_service as fs
from services.gemini_service import generate_quiz
from models.schemas import (
    QuizGenerateRequest, QuizResponse, QuizSubmitRequest,
    QuizResult, QuizQuestion, MCQOption, SuccessResponse
)
from services.firebase_service import now_iso

router = APIRouter(prefix="/api/quizzes", tags=["Quizzes"])

DIFFICULTY_TIME = {"easy": 600, "medium": 900, "hard": 1200}


@router.post("/generate", response_model=QuizResponse)
async def create_quiz(request: QuizGenerateRequest, token_data: dict = Depends(get_current_user)):
    """Generate an AI quiz from a note."""
    uid = token_data.get("uid")

    note = fs.get_note(request.note_id, uid)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found.")

    extracted_text = note.get("extracted_text", "")
    if not extracted_text.strip():
        raise HTTPException(status_code=422, detail="This note has no readable text content.")

    try:
        questions_raw = await generate_quiz(
            extracted_text,
            request.quiz_type.value,
            request.difficulty.value,
            request.num_questions
        )
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI generation failed: {str(e)}")

    # Parse into schema
    questions = []
    for q in questions_raw:
        options = None
        if q.get("options"):
            options = [MCQOption(label=o["label"], text=o["text"]) for o in q["options"]]
        questions.append(QuizQuestion(
            question_id=q["question_id"],
            question=q["question"],
            type=q["type"],
            options=options,
            correct_answer=q["correct_answer"],
            explanation=q.get("explanation", "")
        ))

    time_limit = DIFFICULTY_TIME.get(request.difficulty.value, 900)
    title = f"Quiz: {note['file_name'].rsplit('.', 1)[0]} ({request.difficulty.value.capitalize()})"

    quiz_id = fs.save_quiz(
        uid, request.note_id, title,
        [q.model_dump() for q in questions],
        request.difficulty.value,
        time_limit
    )

    try:
        fs.update_user_stats(uid, "total_quizzes")
        fs.create_notification(uid, "quiz", "Quiz Ready", f'"{title}" has been generated!')
    except Exception:
        pass

    return QuizResponse(
        quiz_id=quiz_id,
        note_id=request.note_id,
        title=title,
        questions=questions,
        difficulty=request.difficulty.value,
        time_limit_seconds=time_limit,
        created_at=now_iso(),
    )


@router.post("/submit", response_model=QuizResult)
async def submit_quiz(submission: QuizSubmitRequest, token_data: dict = Depends(get_current_user)):
    """Submit quiz answers and get scored results."""
    uid = token_data.get("uid")

    quiz = fs.get_quiz(submission.quiz_id, uid)
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found.")

    if quiz.get("completed"):
        raise HTTPException(status_code=400, detail="This quiz has already been submitted.")

    questions = quiz.get("questions", [])
    score = 0
    question_results = []

    for q in questions:
        q_id = q["question_id"]
        submitted_answer = submission.answers.get(q_id, "")
        correct = q.get("correct_answer", "")
        is_correct = submitted_answer.strip().upper() == correct.strip().upper()
        if is_correct:
            score += 1
        question_results.append({
            "question_id": q_id,
            "question": q["question"],
            "submitted_answer": submitted_answer,
            "correct_answer": correct,
            "is_correct": is_correct,
            "explanation": q.get("explanation", "")
        })

    total = len(questions)
    percentage = round((score / total) * 100, 1) if total > 0 else 0
    completed_at = now_iso()

    fs.save_quiz_result(
        submission.quiz_id, uid, score, total,
        submission.time_taken_seconds, question_results
    )

    fs.create_notification(
        uid, "quiz_complete", "Quiz Completed!",
        f"You scored {score}/{total} ({percentage}%) on your quiz!"
    )

    return QuizResult(
        quiz_id=submission.quiz_id,
        score=score,
        total=total,
        percentage=percentage,
        time_taken_seconds=submission.time_taken_seconds,
        question_results=question_results,
        completed_at=completed_at,
    )


@router.get("/", response_model=List[dict])
async def list_quizzes(token_data: dict = Depends(get_current_user)):
    """Get all quizzes for the current user."""
    uid = token_data.get("uid")
    quizzes = fs.get_user_quizzes(uid)
    # Strip questions (too large) for listing
    return [{k: v for k, v in q.items() if k != "questions"} for q in quizzes]


@router.get("/{quiz_id}")
async def get_quiz(quiz_id: str, token_data: dict = Depends(get_current_user)):
    """Get a specific quiz with all questions."""
    uid = token_data.get("uid")
    quiz = fs.get_quiz(quiz_id, uid)
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    return quiz


@router.delete("/{quiz_id}", response_model=SuccessResponse)
async def delete_quiz(quiz_id: str, token_data: dict = Depends(get_current_user)):
    uid = token_data.get("uid")
    from config.firebase_config import get_firestore_client
    db = get_firestore_client()
    doc = db.collection("quizzes").document(quiz_id).get()
    if not doc.exists or doc.to_dict().get("user_id") != uid:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    db.collection("quizzes").document(quiz_id).delete()
    return SuccessResponse(message="Quiz deleted.")
