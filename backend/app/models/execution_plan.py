"""ExecutionPlan + ExecutionPlanStep — the deterministic plan an approval binds to."""
from sqlalchemy import Boolean, Enum, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel
from app.models.enums import ExecutionStepType, RiskLevel


class ExecutionPlan(BaseModel):
    __tablename__ = "execution_plans"

    execution_request_id: Mapped[int] = mapped_column(
        ForeignKey("execution_requests.id"), nullable=False, index=True
    )
    plan_number: Mapped[str] = mapped_column(String(50), nullable=False)
    plan_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    action_code: Mapped[str] = mapped_column(String(100), nullable=False)
    platform: Mapped[str | None] = mapped_column(String(50), nullable=True)
    target_url_pattern: Mapped[str | None] = mapped_column(String(500), nullable=True)
    preconditions: Mapped[list | None] = mapped_column(JSON, nullable=True)
    expected_page_identity: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    critical_fields: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    expected_effect: Mapped[str | None] = mapped_column(Text, nullable=True)
    potential_side_effects: Mapped[list | None] = mapped_column(JSON, nullable=True)
    rollback_plan: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    verification_plan: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    estimated_risk: Mapped[RiskLevel] = mapped_column(
        Enum(RiskLevel, native_enum=False, length=5), default=RiskLevel.L1, nullable=False
    )
    requires_human_observer: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    final_human_step: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    plan_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_by: Mapped[str | None] = mapped_column(String(100), nullable=True)

    steps: Mapped[list["ExecutionPlanStep"]] = relationship(
        back_populates="plan", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ExecutionPlan {self.plan_number} v{self.plan_version}>"


class ExecutionPlanStep(BaseModel):
    __tablename__ = "execution_plan_steps"

    plan_id: Mapped[int] = mapped_column(ForeignKey("execution_plans.id"), nullable=False, index=True)
    step_number: Mapped[int] = mapped_column(Integer, nullable=False)
    step_type: Mapped[ExecutionStepType] = mapped_column(
        Enum(ExecutionStepType, native_enum=False, length=30), nullable=False
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    target_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    allowed_command: Mapped[str | None] = mapped_column(String(100), nullable=True)
    expected_before_state: Mapped[str | None] = mapped_column(Text, nullable=True)
    expected_after_state: Mapped[str | None] = mapped_column(Text, nullable=True)
    screenshot_before: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    screenshot_after: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    stop_conditions: Mapped[list | None] = mapped_column(JSON, nullable=True)
    verification_rule: Mapped[str | None] = mapped_column(Text, nullable=True)
    risk_level: Mapped[RiskLevel] = mapped_column(
        Enum(RiskLevel, native_enum=False, length=5), default=RiskLevel.L1, nullable=False
    )

    plan: Mapped["ExecutionPlan"] = relationship(back_populates="steps")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ExecutionPlanStep {self.step_number} {self.step_type.value}>"
