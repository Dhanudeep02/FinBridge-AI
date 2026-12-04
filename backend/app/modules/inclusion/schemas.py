"""Pydantic schemas for Module 5: Financial Inclusion."""

from pydantic import BaseModel


class SimpleDashboardResponse(BaseModel):
    """Plain-language personal financial overview for first-time users."""

    language: str
    money_in_minor: int
    money_out_minor: int
    money_left_minor: int
    status_label: str
    plain_summary: str
    next_step_tip: str
    lessons_completed: int
    total_lessons: int


class BudgetGuidanceResponse(BaseModel):
    """Educational 50/30/20 guidance derived from recorded monthly income."""

    monthly_income_minor: int
    suggested_needs_minor: int
    suggested_wants_minor: int
    suggested_savings_minor: int
    guidance_note: str
    disclaimer: str


class LiteracyLessonResponse(BaseModel):
    """Localized financial literacy lesson."""

    slug: str
    category: str
    read_minutes: int
    title: str
    summary: str
    key_points: list[str]
    completed: bool


class GlossaryTermResponse(BaseModel):
    """Plain-language financial term explanation."""

    term: str
    explanation: str

