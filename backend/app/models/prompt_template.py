"""PromptTemplate — versioned, governed system-prompt templates.

Only APPROVED templates may run in production. Mock/DEMO templates are allowed
but must be flagged as DEMO. ``template_version`` holds the semantic version;
``version`` (from BaseModel) remains the optimistic-concurrency counter.
"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import PromptTemplateStatus


class PromptTemplate(BaseModel):
    __tablename__ = "prompt_templates"

    template_code: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id"), nullable=True, index=True
    )
    task_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    language: Mapped[str] = mapped_column(String(10), nullable=False, default="es")
    template_version: Mapped[str] = mapped_column(String(50), nullable=False, default="1")
    status: Mapped[PromptTemplateStatus] = mapped_column(
        Enum(PromptTemplateStatus, native_enum=False, length=20),
        default=PromptTemplateStatus.DRAFT,
        nullable=False,
    )
    system_template: Mapped[str] = mapped_column(Text, nullable=False)
    input_schema: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    output_schema: Mapped[str | None] = mapped_column(String(100), nullable=True)
    allowed_variables: Mapped[list | None] = mapped_column(JSON, nullable=True)
    prohibited_instructions: Mapped[list | None] = mapped_column(JSON, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    approved_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    effective_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    superseded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<PromptTemplate {self.template_code} v{self.template_version} {self.status.value}>"
