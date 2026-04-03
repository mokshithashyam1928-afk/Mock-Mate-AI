from __future__ import annotations

from io import BytesIO


def extract_resume_text(file_bytes: bytes) -> str:
    if not file_bytes:
        return ""

    try:
        import fitz  # type: ignore

        with fitz.open(stream=file_bytes, filetype="pdf") as doc:
            pages = [page.get_text("text") for page in doc]
        text = "\n".join(part.strip() for part in pages if part.strip())
        if text.strip():
            return text.strip()
    except Exception:
        pass

    try:
        return BytesIO(file_bytes).getvalue().decode("utf-8")
    except UnicodeDecodeError:
        return file_bytes.decode("latin-1", errors="ignore")
