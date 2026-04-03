from __future__ import annotations

from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from app.core.schemas import Question, StartInterviewResponse, SubmitAnswerRequest, SubmitAnswerResponse, SummaryResponse
from app.services.resume_parser import extract_resume_text
from app.services.session_service import session_service

app = FastAPI(title="Mock Interviewer API", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/interviews/start", response_model=StartInterviewResponse)
async def start_interview(
    candidate_name: str = Form("Student"),
    job_description: str = Form(...),
    resume: UploadFile | None = File(default=None),
    resume_text: str = Form(""),
) -> StartInterviewResponse:
    try:
        parsed_resume = resume_text.strip()
        if resume is not None:
            parsed_resume = extract_resume_text(await resume.read())
        session_id, profile, questions = session_service.start_interview(
            candidate_name=candidate_name,
            resume_text=parsed_resume,
            job_description=job_description,
        )
        return StartInterviewResponse(session_id=session_id, extracted_profile=profile, questions=questions)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/interviews/{session_id}/questions", response_model=list[Question])
def get_questions(session_id: int):
    return session_service.get_questions(session_id)


@app.post("/interviews/answer", response_model=SubmitAnswerResponse)
def submit_answer(payload: SubmitAnswerRequest) -> SubmitAnswerResponse:
    try:
        feedback = session_service.submit_answer(
            session_id=payload.session_id,
            question_id=payload.question_id,
            answer=payload.answer,
        )
        return SubmitAnswerResponse(feedback=feedback)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/interviews/{session_id}/summary", response_model=SummaryResponse)
def get_summary(session_id: int) -> SummaryResponse:
    summary = session_service.get_summary(session_id=session_id)
    return SummaryResponse(session_id=session_id, summary=summary)
