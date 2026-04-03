from __future__ import annotations

from pathlib import Path

from app.db.database import Database
from app.services.session_service import SessionService


def test_end_to_end_session(tmp_path: Path) -> None:
    database = Database(tmp_path / "test.db")
    service = SessionService(database=database)

    session_id, profile, questions = service.start_interview(
        candidate_name="Mokshitha",
        resume_text="Python developer. Built Flask apps and ML projects. Strong in SQL and APIs.",
        job_description="Looking for a backend Python intern with problem solving and communication skills.",
    )

    assert session_id > 0
    assert profile
    assert questions

    feedback = service.submit_answer(
        session_id=session_id,
        question_id=questions[0].id,
        answer="I built a Flask API for a college portal, designed endpoints, handled SQL queries, and improved response times.",
    )

    assert 0 <= feedback.score <= 10

    summary = service.get_summary(session_id=session_id)
    assert summary.overall_score >= 0
