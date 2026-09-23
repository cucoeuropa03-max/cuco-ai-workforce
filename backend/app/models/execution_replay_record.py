"""ExecutionReplayRecord — read-only replay of an execution (never re-executes)."""
from sqlalchemy import ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel


class ExecutionReplayRecord(BaseModel):
    __tablename__ = "execution_replay_records"

    execution_request_id: Mapped[int] = mapped_column(
        ForeignKey("execution_requests.id"), nullable=False, index=True
    )
    replay_code: Mapped[str] = mapped_column(String(100), nullable=False)
    timeline: Mapped[list | None] = mapped_column(JSON, nullable=True)
    summary: Mapped[str | None] = mapped_column(String(500), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ExecutionReplayRecord {self.replay_code}>"
