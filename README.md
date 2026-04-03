# Mock Interviewer

AI-powered interview preparation platform built from the Phase 2 design document. The project includes:

- `FastAPI` backend for session orchestration
- `Streamlit` frontend for resume upload and interview flow
- lightweight RAG-style resume retrieval
- SQLite persistence for sessions, answers, and feedback
- FastMCP-compatible code execution server for coding questions
- optional Groq integration with an offline fallback mode

## Project Structure

```text
app/
  api/            FastAPI application
  core/           config and shared schemas
  db/             SQLite setup
  mcp/            FastMCP code-execution server
  services/       parsing, retrieval, LLM, orchestration
  ui/             Streamlit app
data/             SQLite database
tests/            basic verification tests
```

## Quick Start

1. Create a virtual environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and add your API key if you want live LLM responses.

3. Start the FastAPI backend:

```powershell
uvicorn app.api.main:app --reload
```

4. Start the Streamlit frontend in another terminal:

```powershell
streamlit run app/ui/streamlit_app.py
```

5. Optionally run the MCP server:

```powershell
python -m app.mcp.server
```

## Environment Variables

- `GROQ_API_KEY` optional live LLM provider key
- `GROQ_MODEL` defaults to `llama3-70b-8192`
- `DATABASE_URL` defaults to `data/mock_interviewer.db`
- `QUESTION_COUNT` defaults to `5`
- `BACKEND_URL` defaults to `http://127.0.0.1:8000`
- `USE_BACKEND_API` set to `true` to make Streamlit call FastAPI over HTTP

## Notes

- The app has a deterministic offline fallback when no LLM provider is configured.
- Resume extraction uses `PyMuPDF` when available and falls back to plain text decoding.
- Retrieval is implemented with a simple local scorer so the project runs without ChromaDB during first setup. The service boundaries are ready for a future ChromaDB upgrade.
