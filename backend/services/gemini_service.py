"""
Gemini AI Service
All AI generation logic: summaries, quizzes, flashcards, and chat.
"""
import json
import re
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from config.gemini_config import get_gemini_model, get_gemini_flash_model
from services.file_service import truncate_text


def _clean_json_response(text: str) -> str:
    """Strip markdown code fences from a Gemini JSON response."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


# ─── Summary Generation ───────────────────────────────────────────────────────

SUMMARY_PROMPTS = {
    "concise": """You are an expert academic summarizer. Create a CONCISE summary of the following study material.
The summary should be 150-250 words, capturing the most essential information.
Format with clear paragraphs. Do NOT use markdown headers.

Study Material:
{text}

Provide only the summary text, nothing else.""",

    "detailed": """You are an expert academic summarizer. Create a DETAILED, comprehensive summary of the following study material.
The summary should be 400-600 words, covering all important concepts thoroughly.
Use clear paragraphs with smooth transitions. Do NOT use markdown headers.

Study Material:
{text}

Provide only the summary text, nothing else.""",

    "key_points": """You are an expert academic tutor. Extract the KEY POINTS from the following study material.
Return a JSON array of strings, each being one key point (concise, under 20 words each).
Return 8-15 key points. Only return the JSON array, nothing else.

Study Material:
{text}

Return format: ["Key point 1", "Key point 2", ...]""",

    "concepts": """You are an expert academic tutor. Extract IMPORTANT CONCEPTS from the following study material.
Return a JSON array of objects with 'concept' and 'definition' fields.
Return 6-12 concepts. Only return the JSON array, nothing else.

Study Material:
{text}

Return format: [{{"concept": "Concept Name", "definition": "Clear definition in 1-2 sentences"}}, ...]"""
}


async def generate_summary(text: str, summary_type: str) -> str:
    """Generate a summary using Gemini AI."""
    model = get_gemini_model()
    prompt_template = SUMMARY_PROMPTS.get(summary_type, SUMMARY_PROMPTS["concise"])
    prompt = prompt_template.format(text=truncate_text(text, 25000))

    response = model.generate_content(prompt)
    result = response.text.strip()

    if summary_type in ["key_points", "concepts"]:
        cleaned = _clean_json_response(result)
        parsed = json.loads(cleaned)
        return json.dumps(parsed, ensure_ascii=False)

    return result


# ─── Quiz Generation ──────────────────────────────────────────────────────────

async def generate_quiz(text: str, quiz_type: str, difficulty: str, num_questions: int) -> List[Dict]:
    """Generate quiz questions using Gemini AI."""
    model = get_gemini_model()

    difficulty_instructions = {
        "easy": "straightforward, testing basic recall and understanding",
        "medium": "moderately challenging, testing comprehension and application",
        "hard": "challenging, testing analysis, synthesis, and deep understanding"
    }

    type_instructions = {
        "mcq": "multiple-choice questions with 4 options (A, B, C, D)",
        "true_false": "true/false questions",
        "mixed": f"mix of multiple-choice (4 options) and true/false questions"
    }

    prompt = f"""You are an expert quiz creator. Generate exactly {num_questions} quiz questions from the following study material.
Difficulty: {difficulty} ({difficulty_instructions.get(difficulty, 'medium')})
Type: {type_instructions.get(quiz_type, 'multiple-choice')}

Return ONLY a valid JSON array. Each question object must have:
- "question_id": unique string (e.g., "q1", "q2")
- "question": the question text
- "type": "mcq" or "true_false"
- "options": array of {{"label": "A", "text": "option text"}} objects (only for mcq, null for true_false)
- "correct_answer": "A", "B", "C", "D" for MCQ, or "True"/"False" for T/F
- "explanation": brief 1-sentence explanation of why the answer is correct

Study Material:
{truncate_text(text, 20000)}

Return ONLY the JSON array, no other text."""

    response = model.generate_content(prompt)
    cleaned = _clean_json_response(response.text)
    questions = json.loads(cleaned)

    # Validate and sanitize
    validated = []
    for i, q in enumerate(questions[:num_questions]):
        validated.append({
            "question_id": q.get("question_id", f"q{i+1}"),
            "question": q.get("question", ""),
            "type": q.get("type", "mcq"),
            "options": q.get("options"),
            "correct_answer": q.get("correct_answer", ""),
            "explanation": q.get("explanation", "")
        })
    return validated


# ─── Flashcard Generation ─────────────────────────────────────────────────────

async def generate_flashcards(text: str, num_cards: int) -> List[Dict]:
    """Generate flashcards using Gemini AI."""
    model = get_gemini_flash_model()

    prompt = f"""You are an expert educational content creator. Generate exactly {num_cards} flashcards from the following study material.
Each flashcard should test one specific concept, definition, or fact.

Return ONLY a valid JSON array. Each flashcard object must have:
- "card_id": unique string (e.g., "card1", "card2")
- "question": the front of the card (a question or term, max 20 words)
- "answer": the back of the card (clear answer/definition, 1-3 sentences)

Study Material:
{truncate_text(text, 20000)}

Return ONLY the JSON array, no other text."""

    response = model.generate_content(prompt)
    cleaned = _clean_json_response(response.text)
    cards = json.loads(cleaned)

    validated = []
    for i, card in enumerate(cards[:num_cards]):
        validated.append({
            "card_id": card.get("card_id", f"card{i+1}"),
            "question": card.get("question", ""),
            "answer": card.get("answer", ""),
            "is_difficult": False
        })
    return validated


# ─── Chat with Notes ──────────────────────────────────────────────────────────

async def chat_with_notes(
    text: str,
    user_message: str,
    conversation_history: List[Dict],
    note_filename: str = "your notes"
) -> Dict[str, Any]:
    """Generate a context-aware chat response based on uploaded notes."""
    model = get_gemini_model()

    system_context = f"""You are an intelligent study assistant. You help students understand their study materials.
You have access to the following study notes titled "{note_filename}".
IMPORTANT: Only answer questions based on the provided study material. If a question cannot be answered from the notes, say so clearly.
Always reference specific parts of the notes when possible.

STUDY MATERIAL:
{truncate_text(text, 15000)}

---
Instructions:
- Be helpful, clear, and educational
- Use examples from the notes when relevant
- Keep responses concise but complete
- If asked something not in the notes, say: "This topic isn't covered in your uploaded notes."
- End responses with a follow-up question suggestion when appropriate"""

    # Build conversation context
    history_text = ""
    for msg in conversation_history[-6:]:  # Last 6 messages for context
        role = "Student" if msg["role"] == "user" else "Assistant"
        history_text += f"\n{role}: {msg['content']}\n"

    full_prompt = f"{system_context}\n\nConversation History:{history_text}\n\nStudent: {user_message}\n\nAssistant:"

    response = model.generate_content(full_prompt)
    answer = response.text.strip()

    # Extract any source references mentioned
    sources = []
    if note_filename:
        sources.append(note_filename)

    return {
        "content": answer,
        "sources": sources
    }
