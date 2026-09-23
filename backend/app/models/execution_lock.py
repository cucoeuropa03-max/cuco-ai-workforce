"""ExecutionLock — one mutating execution at a time per business object."""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel


class ExecutionLock(BaseModel):
    __tablename__ = "execution_locks"

    lock_key: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    execution_request_id: Mapped[int | None] = mapped_column(
        ForeignKey("execution_requests.id"), nullable=True, index=True
    )
    locked_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ExecutionLock {self.lock_key}>"
