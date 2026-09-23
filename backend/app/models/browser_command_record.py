"""BrowserCommandRecord — an audit record of one sanitized browser command.

Passwords, cookies, tokens, API keys, auth state and unsanitized console output
are NEVER stored.
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel


class BrowserCommandRecord(BaseModel):
    __tablename__ = "browser_command_records"

    execution_request_id: Mapped[int | None] = mapped_column(
        ForeignKey("execution_requests.id"), nullable=True, index=True
    )
    session_id: Mapped[int | None] = mapped_column(ForeignKey("browser_sessions.id"), nullable=True, index=True)
    step_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    command_type: Mapped[str] = mapped_column(String(50), nullable=False)
    sanitized_command: Mapped[str] = mapped_column(String(500), nullable=False)
    target_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="PENDING", nullable=False)
    exit_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    before_artifact_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    after_artifact_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    verification_result: Mapped[str | None] = mapped_column(String(30), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<BrowserCommandRecord {self.command_type} {self.status}>"
