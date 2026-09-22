"""Evidence — a checklist item required/collected for a case (Phase 5)."""
from sqlalchemy import Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import EvidenceStatus


class Evidence(BaseModel):
    __tablename__ = "evidence"

    case_id: Mapped[int] = mapped_column(
        ForeignKey("cases.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[EvidenceStatus] = mapped_column(
        Enum(EvidenceStatus, native_enum=False, length=20),
        default=EvidenceStatus.REQUIRED,
        nullable=False,
    )
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    provided_by: Mapped[str | None] = mapped_column(String(100), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Evidence case={self.case_id} {self.name} {self.status.value}>"
