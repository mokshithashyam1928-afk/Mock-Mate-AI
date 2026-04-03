from __future__ import annotations

from typing import Any
import sys
from pathlib import Path

import streamlit as st

# Ensure project root is importable when Streamlit sets cwd to this file's folder.
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.config import settings
from app.services.resume_parser import extract_resume_text
from app.services.session_service import session_service

if settings.use_backend_api:
    import requests


st.set_page_config(page_title="Mock Interviewer", page_icon="MI", layout="wide")


def _start_interview_local(candidate_name: str, resume_bytes: bytes, job_description: str) -> dict[str, Any]:
    resume_text = extract_resume_text(resume_bytes) if resume_bytes else ""
    session_id, profile, questions = session_service.start_interview(candidate_name, resume_text, job_description)
    return {
        "session_id": session_id,
        "extracted_profile": profile,
        "questions": [question.model_dump() for question in questions],
    }


def _start_interview_api(candidate_name: str, resume_bytes: bytes, job_description: str) -> dict[str, Any]:
    files = {"resume": ("resume.pdf", resume_bytes, "application/pdf")} if resume_bytes else None
    response = requests.post(
        f"{settings.backend_url}/interviews/start",
        data={"candidate_name": candidate_name, "job_description": job_description},
        files=files,
        timeout=60,
    )
    response.raise_for_status()
    return response.json()


def _submit_answer_local(session_id: int, question_id: int, answer: str) -> dict[str, Any]:
    feedback = session_service.submit_answer(session_id=session_id, question_id=question_id, answer=answer)
    return {"feedback": feedback.model_dump()}


def _submit_answer_api(session_id: int, question_id: int, answer: str) -> dict[str, Any]:
    response = requests.post(
        f"{settings.backend_url}/interviews/answer",
        json={"session_id": session_id, "question_id": question_id, "answer": answer},
        timeout=60,
    )
    response.raise_for_status()
    return response.json()


def _summary_local(session_id: int) -> dict[str, Any]:
    summary = session_service.get_summary(session_id=session_id)
    return {"session_id": session_id, "summary": summary.model_dump()}


def _summary_api(session_id: int) -> dict[str, Any]:
    response = requests.get(f"{settings.backend_url}/interviews/{session_id}/summary", timeout=60)
    response.raise_for_status()
    return response.json()


start_interview = _start_interview_api if settings.use_backend_api else _start_interview_local
submit_answer = _submit_answer_api if settings.use_backend_api else _submit_answer_local
fetch_summary = _summary_api if settings.use_backend_api else _summary_local


st.title("Mock Interviewer")
st.caption("Personalized interview practice with instant feedback and coding support.")

with st.sidebar:
    st.subheader("Session Setup")
    candidate_name = st.text_input("Candidate name", value="Student")
    resume_file = st.file_uploader("Upload resume PDF", type=["pdf"])
    job_description = st.text_area("Paste target job description", height=220)
    launch = st.button("Generate Interview", type="primary", use_container_width=True)


if "session_id" not in st.session_state:
    st.session_state.session_id = None
    st.session_state.questions = []
    st.session_state.current_index = 0
    st.session_state.profile = ""
    st.session_state.feedback_history = []


if launch:
    if not job_description.strip():
        st.error("Add a job description before starting the interview.")
    else:
        payload = start_interview(
            candidate_name=candidate_name,
            resume_bytes=resume_file.getvalue() if resume_file else b"",
            job_description=job_description,
        )
        st.session_state.session_id = payload["session_id"]
        st.session_state.questions = payload["questions"]
        st.session_state.current_index = 0
        st.session_state.profile = payload["extracted_profile"]
        st.session_state.feedback_history = []


left, right = st.columns([1.2, 1])

with left:
    st.subheader("Candidate Context")
    if st.session_state.profile:
        st.write(st.session_state.profile)
    else:
        st.info("Upload a resume and add a job description to generate tailored questions.")

with right:
    st.subheader("Interview Progress")
    total_questions = len(st.session_state.questions)
    if total_questions:
        st.progress((st.session_state.current_index) / total_questions, text=f"{st.session_state.current_index}/{total_questions} completed")
    else:
        st.progress(0, text="No active session")


if st.session_state.questions:
    idx = st.session_state.current_index
    if idx < len(st.session_state.questions):
        current_question = st.session_state.questions[idx]
        st.markdown("---")
        st.subheader(f"Question {idx + 1}")
        st.write(f"Type: `{current_question['question_type']}`")
        st.write(current_question["question_text"])
        answer = st.text_area("Your answer", height=220, key=f"answer_{current_question['id']}")
        if st.button("Submit Answer", type="primary"):
            if not answer.strip():
                st.warning("Write an answer before submitting.")
            else:
                result = submit_answer(
                    session_id=st.session_state.session_id,
                    question_id=current_question["id"],
                    answer=answer,
                )
                st.session_state.feedback_history.append(result["feedback"])
                st.session_state.current_index += 1
                st.rerun()
    else:
        st.markdown("---")
        st.subheader("Session Summary")
        summary_payload = fetch_summary(st.session_state.session_id)
        summary = summary_payload["summary"]
        st.metric("Overall Score", summary["overall_score"])
        st.write("Top strengths")
        for item in summary["top_strengths"]:
            st.write(f"- {item}")
        st.write("Improvement areas")
        for item in summary["improvement_areas"]:
            st.write(f"- {item}")
        st.success(summary["final_recommendation"])


if st.session_state.feedback_history:
    st.markdown("---")
    st.subheader("Latest Feedback")
    latest = st.session_state.feedback_history[-1]
    col1, col2, col3 = st.columns(3)
    col1.metric("Score", latest["score"])
    col2.metric("Clarity", latest["clarity_score"])
    col3.metric("Completeness", latest["completeness_score"])
    st.write("Strengths")
    for item in latest["strengths"]:
        st.write(f"- {item}")
    st.write("Gaps")
    for item in latest["gaps"]:
        st.write(f"- {item}")
    st.write("Tips")
    for item in latest["tips"]:
        st.write(f"- {item}")
    st.write("Model answer")
    st.info(latest["model_answer"])
    if latest.get("code_result"):
        st.code(latest["code_result"], language="text")
