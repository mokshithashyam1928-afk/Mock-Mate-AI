from __future__ import annotations

import json
import re
from statistics import mean

from app.core.config import settings
from app.core.schemas import Feedback, Question, SessionSummary


class InterviewLLM:
    def __init__(self) -> None:
        self._client = None
        if settings.groq_api_key:
            try:
                from groq import Groq  # type: ignore

                self._client = Groq(api_key=settings.groq_api_key)
            except Exception:
                self._client = None

    @property
    def live_mode(self) -> bool:
        return self._client is not None

    def generate_questions(self, profile: str, job_description: str, count: int) -> list[Question]:
        if self.live_mode:
            prompt = (
                "You are a senior technical interviewer. Generate a JSON array of interview questions. "
                "Each item must have question_text and question_type. "
                "Allowed question_type values: technical, behavioral, hr, coding.\n\n"
                f"Candidate profile:\n{profile}\n\n"
                f"Job description:\n{job_description}\n\n"
                f"Return exactly {count} questions."
            )
            try:
                completion = self._client.chat.completions.create(
                    model=settings.groq_model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.3,
                    response_format={"type": "json_object"},
                )
                content = completion.choices[0].message.content or "{}"
                payload = json.loads(content)
                items = payload.get("questions", payload if isinstance(payload, list) else [])
                questions = [
                    Question(question_text=item["question_text"], question_type=item["question_type"])
                    for item in items[:count]
                ]
                if questions:
                    return questions
            except Exception:
                pass

        skill_terms = sorted(self._extract_keywords(profile + "\n" + job_description))
        focus = ", ".join(skill_terms[:4]) if skill_terms else "your experience and fit"
        templates = [
            ("technical", f"Explain one project where you used {focus}. What problem did you solve and what was your contribution?"),
            ("behavioral", "Tell me about a time you faced a setback in a project or internship. How did you recover from it?"),
            ("hr", "Why are you interested in this role, and how does it connect with your long-term career goals?"),
            ("technical", "Which skills from your resume best match this job description, and where do you still want to improve?"),
            ("coding", f"Write a Python function related to {skill_terms[0] if skill_terms else 'data processing'} and explain its time complexity."),
        ]
        return [Question(question_text=text, question_type=qtype) for qtype, text in templates[:count]]

    def evaluate_answer(
        self,
        question: str,
        question_type: str,
        answer: str,
        profile_context: str,
        code_result: str | None = None,
    ) -> Feedback:
        if self.live_mode:
            prompt = (
                "Evaluate this interview answer and return JSON with keys: "
                "score, clarity_score, completeness_score, strengths, gaps, tips, model_answer.\n\n"
                f"Question type: {question_type}\n"
                f"Question: {question}\n"
                f"Candidate answer: {answer}\n"
                f"Candidate profile context: {profile_context}\n"
                f"Code result: {code_result or 'N/A'}"
            )
            try:
                completion = self._client.chat.completions.create(
                    model=settings.groq_model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.2,
                    response_format={"type": "json_object"},
                )
                content = completion.choices[0].message.content or "{}"
                payload = json.loads(content)
                payload["code_result"] = code_result
                return Feedback(**payload)
            except Exception:
                pass

        words = re.findall(r"\w+", answer)
        word_count = len(words)
        keyword_hits = len(self._extract_keywords(question) & self._extract_keywords(answer))
        clarity = min(10, max(3, word_count // 12))
        completeness = min(10, max(2, keyword_hits * 2 + (2 if word_count > 80 else 0)))
        score = round(mean([clarity, completeness]))

        strengths: list[str] = []
        gaps: list[str] = []
        tips: list[str] = []

        if word_count > 60:
            strengths.append("Your answer had enough detail to show thought process.")
        else:
            gaps.append("The answer is too short to fully demonstrate depth.")
            tips.append("Expand with context, your action, and the measurable outcome.")

        if keyword_hits > 1:
            strengths.append("You addressed part of the question directly.")
        else:
            gaps.append("The response only partially connects to the asked question.")
            tips.append("Mirror the question language and address each requested point explicitly.")

        if question_type == "coding":
            if code_result and "exit_code=0" in code_result:
                strengths.append("The submitted code executed successfully.")
            else:
                gaps.append("The coding answer needs executable, tested code.")
                tips.append("Run through one sample input and mention complexity and edge cases.")

        if not strengths:
            strengths.append("You made a clear attempt and provided a relevant starting point.")
        if not gaps:
            gaps.append("You can still improve precision and structure for a stronger interview impression.")
        if not tips:
            tips.append("Use a structured format such as Situation, Action, Result.")

        model_answer = (
            f"A strong answer to '{question}' would directly address the requirement, connect it to your background, "
            "and end with a concrete result or lesson learned."
        )
        return Feedback(
            score=max(1, min(10, score)),
            clarity_score=clarity,
            completeness_score=completeness,
            strengths=strengths,
            gaps=gaps,
            tips=tips,
            model_answer=model_answer,
            code_result=code_result,
        )

    def summarize_session(self, feedback_items: list[Feedback]) -> SessionSummary:
        if not feedback_items:
            return SessionSummary(
                overall_score=0.0,
                top_strengths=["No answers were submitted yet."],
                improvement_areas=["Complete at least one question to get a summary."],
                final_recommendation="Start with one technical and one behavioral question.",
            )

        overall = round(mean(item.score for item in feedback_items), 2)
        strengths = [item.strengths[0] for item in feedback_items if item.strengths][:3]
        gaps = [item.gaps[0] for item in feedback_items if item.gaps][:3]
        recommendation = (
            "Focus on giving more specific, evidence-backed answers." if overall < 7
            else "You are interview-ready, and should now practice speed and consistency."
        )
        return SessionSummary(
            overall_score=overall,
            top_strengths=strengths or ["Consistent effort across the session."],
            improvement_areas=gaps or ["Continue refining examples and structure."],
            final_recommendation=recommendation,
        )

    @staticmethod
    def _extract_keywords(text: str) -> set[str]:
        words = re.findall(r"[A-Za-z][A-Za-z0-9+#.-]{2,}", text.lower())
        stopwords = {
            "with", "that", "this", "from", "have", "your", "about", "what", "where",
            "when", "their", "there", "would", "should", "into", "were", "them",
        }
        return {word for word in words if word not in stopwords}


llm = InterviewLLM()
