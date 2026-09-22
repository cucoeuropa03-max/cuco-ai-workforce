"""PositiveExample — a case where the AI recommendation was approved unchanged.

Positive examples are metrics only: they are never auto-published as knowledge.
"""
from sqlalchemy import JSON, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import CaseType, RiskLevel


class PositiveExample(BaseModel):
    __tablename__ = "positive_examples"

    case_id: Mapped[int] = mapped_column(
        ForeignKey("cases.id"), nullable=False, index=True
    )
    recommendation_id: Mapped[int | None] = mapped_column(
        ForeignKey("recommendations.id"), nullable=True
    )
    agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id"), nullable=True
    )
    platform: Mapped[str | None] = mapped_column(String(50), nullable=True)
    case_type: Mapped[CaseType | None] = mapped_column(
        Enum(CaseType, native_enum=False, length=30), nullable=True
    )
    sop_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    knowledge_refs: Mapped[list | None] = mapped_column(JSON, nullable=True)
    risk_level: Mapped[RiskLevel] = mapped_column(
        Enum(RiskLevel, native_enum=False, length=5),
        default=RiskLevel.L1,
        nullable=False,
    )
    approval_result: Mapped[str | None] = mapped_column(String(50), nullable=True)
    final_case_result: Mapped[str | None] = mapped_column(String(50), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<PositiveExample case={self.case_id}>"
