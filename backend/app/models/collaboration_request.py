"""CollaborationRequest — an auditable request between agents."""
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import CollaborationRequestStatus, CollaborationRequestType


class CollaborationRequest(BaseModel):
    __tablename__ = "collaboration_requests"

    request_code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    requester_agent_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"), nullable=True, index=True)
    target_agent_code: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    request_type: Mapped[CollaborationRequestType] = mapped_column(
        Enum(CollaborationRequestType, native_enum=False, length=30), nullable=False, index=True
    )
    case_id: Mapped[int | None] = mapped_column(ForeignKey("cases.id"), nullable=True, index=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[CollaborationRequestStatus] = mapped_column(
        Enum(CollaborationRequestStatus, native_enum=False, length=20),
        default=CollaborationRequestStatus.OPEN,
        nullable=False,
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<CollaborationRequest {self.request_type.value} {self.target_agent_code}>"
