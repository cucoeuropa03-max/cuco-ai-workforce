"""Case entity — the core object of the AI Workforce."""
from datetime import datetime

from sqlalchemy import DateTime, Enum, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel
from app.models.enums import CasePriority, CaseStatus, CaseType, RiskLevel


class Case(BaseModel):
    __tablename__ = "cases"

    case_number: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    platform: Mapped[str | None] = mapped_column(String(50), nullable=True)
    case_type: Mapped[CaseType] = mapped_column(
        Enum(CaseType, native_enum=False, length=30),
        default=CaseType.OTHER,
        nullable=False,
    )
    risk_level: Mapped[RiskLevel] = mapped_column(
        Enum(RiskLevel, native_enum=False, length=5),
        default=RiskLevel.L1,
        nullable=False,
    )
    status: Mapped[CaseStatus] = mapped_column(
        Enum(CaseStatus, native_enum=False, length=30),
        default=CaseStatus.NEW,
        nullable=False,
    )
    priority: Mapped[CasePriority] = mapped_column(
        Enum(CasePriority, native_enum=False, length=20),
        default=CasePriority.NORMAL,
        nullable=False,
    )
    owner: Mapped[str | None] = mapped_column(String(100), nullable=True)
    assigned_agent: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    tasks: Mapped[list["Task"]] = relationship(back_populates="case")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Case {self.case_number} {self.status.value}>"
