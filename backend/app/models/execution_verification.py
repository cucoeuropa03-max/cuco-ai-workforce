"""ExecutionVerification — the verified outcome of an execution."""
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import VerificationStatus


class ExecutionVerification(BaseModel):
    __tablename__ = "execution_verifications"

    execution_request_id: Mapped[int] = mapped_column(
        ForeignKey("execution_requests.id"), nullable=False, index=True
    )
    status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False, length=30),
        default=VerificationStatus.UNKNOWN,
        nullable=False,
    )
    signals: Mapped[list | None] = mapped_column(JSON, nullable=True)
    evidence: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_by: Mapped[str | None] = mapped_column(String(100), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ExecutionVerification req={self.execution_request_id} {self.status.value}>"
