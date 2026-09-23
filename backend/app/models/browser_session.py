"""BrowserSession — a named, isolated browser session for one execution task."""
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import BrowserSessionStatus


class BrowserSession(BaseModel):
    __tablename__ = "browser_sessions"

    session_code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    agent_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"), nullable=True, index=True)
    platform: Mapped[str | None] = mapped_column(String(50), nullable=True)
    case_id: Mapped[int | None] = mapped_column(ForeignKey("cases.id"), nullable=True, index=True)
    execution_request_id: Mapped[int | None] = mapped_column(
        ForeignKey("execution_requests.id"), nullable=True, index=True
    )
    browser_engine: Mapped[str] = mapped_column(String(50), default="mock", nullable=False)
    profile_reference: Mapped[str | None] = mapped_column(String(200), nullable=True)
    status: Mapped[BrowserSessionStatus] = mapped_column(
        Enum(BrowserSessionStatus, native_enum=False, length=20),
        default=BrowserSessionStatus.CREATED,
        nullable=False,
    )
    isolation_mode: Mapped[str] = mapped_column(String(30), default="NAMED", nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_activity_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<BrowserSession {self.session_code} {self.status.value}>"
