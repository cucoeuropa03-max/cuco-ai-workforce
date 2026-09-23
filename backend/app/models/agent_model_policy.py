"""AgentModelPolicy — which model an agent may use for a task type.

This is the authoritative routing policy. Primary/fallback models are resolved
by id (via the model registry); required capabilities are a JSON list of
``LLMCapability`` values. ``human_review_required`` defaults True and is
enforced by the governance layer regardless of any model output.
"""
from sqlalchemy import Boolean, Enum, Float, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import LLMReasoningMode


class AgentModelPolicy(BaseModel):
    __tablename__ = "agent_model_policies"

    agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id"), nullable=True, index=True
    )
    task_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    primary_provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    primary_model_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    fallback_provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fallback_model_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    required_capabilities: Mapped[list | None] = mapped_column(JSON, nullable=True)
    max_input_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    temperature: Mapped[float | None] = mapped_column(Float, nullable=True)
    reasoning_mode: Mapped[LLMReasoningMode] = mapped_column(
        Enum(LLMReasoningMode, native_enum=False, length=20),
        default=LLMReasoningMode.STANDARD,
        nullable=False,
    )
    structured_output_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    knowledge_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    human_review_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<AgentModelPolicy agent={self.agent_id} task={self.task_type}>"
