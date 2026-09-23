"""LLMTrace — audit-safe trace of one LLM reasoning invocation.

Raw prompts and raw responses are NOT stored (they may contain PII and hidden
reasoning). Only hashes and validation flags are persisted, plus the sanitized
security flags and fallback chain.
"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import LLMTraceStatus


class LLMTrace(BaseModel):
    __tablename__ = "llm_traces"

    trace_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    request_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    case_id: Mapped[int | None] = mapped_column(
        ForeignKey("cases.id"), nullable=True, index=True
    )
    workflow_id: Mapped[int | None] = mapped_column(
        ForeignKey("workflows.id"), nullable=True, index=True
    )
    agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id"), nullable=True, index=True
    )
    task_type: Mapped[str | None] = mapped_column(String(60), nullable=True, index=True)
    provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    model_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    prompt_template_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    prompt_template_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    knowledge_reference_ids: Mapped[list | None] = mapped_column(JSON, nullable=True)
    input_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    output_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    schema_valid: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    governance_valid: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    citations_valid: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    security_flags: Mapped[list | None] = mapped_column(JSON, nullable=True)
    fallback_chain: Mapped[list | None] = mapped_column(JSON, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[LLMTraceStatus] = mapped_column(
        Enum(LLMTraceStatus, native_enum=False, length=30),
        default=LLMTraceStatus.CREATED,
        nullable=False,
    )
    error_code: Mapped[str | None] = mapped_column(String(100), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<LLMTrace {self.trace_id} {self.status.value}>"
