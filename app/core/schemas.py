from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field

QuestionType = Literal["technical", "behavioral", "hr", "coding"]


class Question(BaseModel):
    id: Optional[int] = None
    question_text: str
    question_type: QuestionType


class Feedback(BaseModel):
    score: int = Field(ge=0, le=10)
    clarity_score: int = Field(ge=0, le=10)
    completeness_score: int = Field(ge=0, le=10)
    strengths: List[str]
    gaps: List[str]
    tips: List[str]
    model_answer: str
    code_result: Optional[str] = None


class SessionSummary(BaseModel):
    overall_score: float
    top_strengths: List[str]
    improvement_areas: List[str]
    final_recommendation: str


class StartInterviewRequest(BaseModel):
    candidate_name: str = "Student"
    resume_text: Optional[str] = None
    job_description: str


class StartInterviewResponse(BaseModel):
    session_id: int
    extracted_profile: str
    questions: List[Question]


class SubmitAnswerRequest(BaseModel):
    session_id: int
    question_id: int
    answer: str


class SubmitAnswerResponse(BaseModel):
    feedback: Feedback


class SummaryResponse(BaseModel):
    session_id: int
    summary: SessionSummary
