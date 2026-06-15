"""
File Parsing Service
Extracts text content from PDF, DOCX, and TXT files.
"""
import io
from typing import Optional
import PyPDF2
from docx import Document


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract all text from a PDF file."""
    text_parts = []
    try:
        reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))
        for page_num, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                text_parts.append(f"--- Page {page_num + 1} ---\n{page_text}")
    except Exception as e:
        raise ValueError(f"Failed to parse PDF: {str(e)}")

    full_text = "\n\n".join(text_parts)
    if not full_text.strip():
        raise ValueError("No readable text found in the PDF. The file may be scanned/image-based.")
    return full_text


def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract all text from a DOCX file."""
    try:
        doc = Document(io.BytesIO(file_bytes))
        paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
        # Also extract text from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    paragraphs.append(row_text)
        full_text = "\n\n".join(paragraphs)
        if not full_text.strip():
            raise ValueError("No readable text found in the DOCX file.")
        return full_text
    except Exception as e:
        raise ValueError(f"Failed to parse DOCX: {str(e)}")


def extract_text_from_txt(file_bytes: bytes) -> str:
    """Decode and return text from a TXT file."""
    for encoding in ["utf-8", "utf-16", "latin-1", "ascii"]:
        try:
            return file_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("Unable to decode the text file. Please ensure it uses a standard encoding.")


def extract_text(file_bytes: bytes, file_type: str) -> str:
    """
    Dispatch text extraction based on file type.
    file_type: 'pdf', 'docx', or 'txt'
    """
    file_type = file_type.lower().strip(".")
    if file_type == "pdf":
        return extract_text_from_pdf(file_bytes)
    elif file_type == "docx":
        return extract_text_from_docx(file_bytes)
    elif file_type == "txt":
        return extract_text_from_txt(file_bytes)
    else:
        raise ValueError(f"Unsupported file type: {file_type}. Only PDF, DOCX, and TXT are allowed.")


def truncate_text(text: str, max_chars: int = 30000) -> str:
    """Truncate text to fit within Gemini token limits."""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "\n\n[... content truncated for processing ...]"
