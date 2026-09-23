"""OneTimeExecutionToken — a short-lived, single-use execution authorization.

Only the hash is stored; the token itself is never persisted in plaintext.
"""
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import ExecutionTokenStatus


class OneTimeExecutionToken(BaseModel):
    __tablename__ = "one_time_execution_tokens"

    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    execution_request_id: Mapped[int] = mapped_column(
        ForeignKey("execution_requests.id"), nullable=False, index=True
    )
    approval_id: Mapped[int | None] = mapped_column(ForeignKey("approvals.id"), nullable=True, index=True)
    plan_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    input_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    action_code: Mapped[str] = mapped_column(String(100), nullable=False)
    agent_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"), nullable=True)
    case_id: Mapped[int | None] = mapped_column(ForeignKey("cases.id"), nullable=True)
    allowed_step_range: Mapped[str | None] = mapped_column(String(50), nullable=True)
    issued_to_session_id: Mapped[int | None] = mapped_column(ForeignKey("browser_sessions.id"), nullable=True)
    issued_by_human_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[ExecutionTokenStatus] = mapped_column(
        Enum(ExecutionTokenStatus, native_enum=False, length=20),
        default=ExecutionTokenStatus.ISSUED,
        nullable=False,
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<OneTimeExecutionToken {self.status.value}>"
