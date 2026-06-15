"""
Google Gemini AI Configuration
Initializes the Gemini model with API key from environment.
"""
import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

_model = None
_flash_model = None


def get_gemini_model(model_name: str = "gemini-1.5-pro"):
    """Initialize and return the Gemini model (singleton)."""
    global _model
    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key or api_key == "your_gemini_api_key_here":
        raise ValueError(
            "GEMINI_API_KEY is not set. Please add your Gemini API key to the .env file."
        )
    genai.configure(api_key=api_key)
    if _model is None:
        _model = genai.GenerativeModel(
            model_name=model_name,
            generation_config={
                "temperature": 0.7,
                "top_p": 0.95,
                "top_k": 40,
                "max_output_tokens": 8192,
            },
            safety_settings=[
                {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
                {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
                {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
                {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
            ]
        )
    return _model


def get_gemini_flash_model():
    """Return faster Gemini Flash model for quick operations."""
    global _flash_model
    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key or api_key == "your_gemini_api_key_here":
        raise ValueError("GEMINI_API_KEY is not set.")
    genai.configure(api_key=api_key)
    if _flash_model is None:
        _flash_model = genai.GenerativeModel(
            model_name="gemini-1.5-flash",
            generation_config={
                "temperature": 0.5,
                "top_p": 0.9,
                "max_output_tokens": 4096,
            }
        )
    return _flash_model
