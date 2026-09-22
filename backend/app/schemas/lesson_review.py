"""Pydantic schemas for lesson review actions."""
from pydantic import BaseModel, Field


class LessonReviewAction(BaseModel):
    comment: str | None = None
    owner: str | None = None
    actor_type: str = "human"


class LessonMarkDuplicate(BaseModel):
    duplicate_of_lesson_id: int
    comment: str | None = None
    actor_type: str = "human"
