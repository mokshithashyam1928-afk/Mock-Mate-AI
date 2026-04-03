from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from app.core.config import settings
from app.core.schemas import Feedback, Question, SessionSummary
from app.db.database import Database, db
from app.services.llm import InterviewLLM, llm
from app.services.rag import ResumeKnowledgeBase


class SessionService:
    def __init__(self, database: Database | None = None, model: InterviewLLM | None = None) -> None:
        self.db = database or db
        self.llm = model or llm

    def start_interview(self, candidate_name: str, resume_text: str, job_description: str) -> tuple[int, str, list[Question]]:
        user_id = self._get_or_create_user(candidate_name)
        knowledge_base = ResumeKnowledgeBase(resume_text=resume_text)
        profile = knowledge_base.summarize_profile()
        session_id = self.db.execute(
            """
            INSERT INTO sessions (user_id, job_description, resume_text, extracted_profile)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, job_description, resume_text, profile),
        )
        questions = self.llm.generate_questions(profile=profile, job_description=job_description, count=settings.question_count)
        saved_questions: list[Question] = []
        for index, question in enumerate(questions, start=1):
            question_id = self.db.execute(
                """
                INSERT INTO questions (session_id, question_text, question_type, position)
                VALUES (?, ?, ?, ?)
                """,
                (session_id, question.question_text, question.question_type, index),
            )
            saved_questions.append(Question(id=question_id, question_text=question.question_text, question_type=question.question_type))
        return session_id, profile, saved_questions

    def get_questions(self, session_id: int) -> list[Question]:
        rows = self.db.fetchall(
            "SELECT id, question_text, question_type FROM questions WHERE session_id = ? ORDER BY position",
            (session_id,),
        )
        return [Question(id=row["id"], question_text=row["question_text"], question_type=row["question_type"]) for row in rows]

    def submit_answer(self, session_id: int, question_id: int, answer: str) -> Feedback:
        session = self.db.fetchone("SELECT extracted_profile FROM sessions WHERE id = ?", (session_id,))
        question = self.db.fetchone(
            "SELECT id, question_text, question_type FROM questions WHERE id = ? AND session_id = ?",
            (question_id, session_id),
        )
        if not session or not question:
            raise ValueError("Invalid session or question.")

        code_result = None
        if question["question_type"] == "coding":
            code_result = self.run_code(answer)

        answer_id = self.db.execute(
            "INSERT INTO answers (question_id, answer_text) VALUES (?, ?)",
            (question_id, answer),
        )
        feedback = self.llm.evaluate_answer(
            question=question["question_text"],
            question_type=question["question_type"],
            answer=answer,
            profile_context=session["extracted_profile"],
            code_result=code_result,
        )
        self.db.execute(
            """
            INSERT INTO feedback_scores
            (answer_id, score, clarity_score, completeness_score, strengths, gaps, tips, model_answer, code_result)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                answer_id,
                feedback.score,
                feedback.clarity_score,
                feedback.completeness_score,
                json.dumps(feedback.strengths),
                json.dumps(feedback.gaps),
                json.dumps(feedback.tips),
                feedback.model_answer,
                feedback.code_result,
            ),
        )
        return feedback

    def get_summary(self, session_id: int) -> SessionSummary:
        rows = self.db.fetchall(
            """
            SELECT fs.score, fs.clarity_score, fs.completeness_score, fs.strengths, fs.gaps, fs.tips, fs.model_answer, fs.code_result
            FROM feedback_scores fs
            JOIN answers a ON a.id = fs.answer_id
            JOIN questions q ON q.id = a.question_id
            WHERE q.session_id = ?
            ORDER BY fs.id
            """,
            (session_id,),
        )
        feedback_items = [
            Feedback(
                score=row["score"],
                clarity_score=row["clarity_score"],
                completeness_score=row["completeness_score"],
                strengths=json.loads(row["strengths"]),
                gaps=json.loads(row["gaps"]),
                tips=json.loads(row["tips"]),
                model_answer=row["model_answer"],
                code_result=row["code_result"],
            )
            for row in rows
        ]
        return self.llm.summarize_session(feedback_items)

    def _get_or_create_user(self, name: str) -> int:
        row = self.db.fetchone("SELECT id FROM users WHERE name = ?", (name,))
        if row:
            return int(row["id"])
        return self.db.execute("INSERT INTO users (name) VALUES (?)", (name,))

    @staticmethod
    def run_code(code: str, timeout: int = 5) -> str:
        with tempfile.TemporaryDirectory() as temp_dir:
            script_path = Path(temp_dir) / "submission.py"
            script_path.write_text(code, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(script_path)],
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            return (
                f"exit_code={result.returncode}\n"
                f"stdout:\n{result.stdout.strip() or '[no output]'}\n"
                f"stderr:\n{result.stderr.strip() or '[no errors]'}"
            )


session_service = SessionService()
