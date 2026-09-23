"""OperationalPlan — a recommendation, never a permission."""
from sqlalchemy import Enum, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import OperationalPlanType


class OperationalPlan(BaseModel):
    __tablename__ = "operational_plans"

    plan_type: Mapped[OperationalPlanType] = mapped_column(
        Enum(OperationalPlanType, native_enum=False, length=30), nullable=False, index=True
    )
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    related_case_id: Mapped[int | None] = mapped_column(ForeignKey("cases.id"), nullable=True, index=True)
    created_by_agent: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="DRAFT", nullable=False)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<OperationalPlan {self.plan_type.value} {self.subject}>"
