"""ExecutionActionDefinition — the registry of governed execution actions.

Actions are loaded from ``execution_actions.yaml`` (never hardcoded) and carry
risk, maturity, approval and verification requirements.
"""
from sqlalchemy import Boolean, Enum, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import (
    ExecutionChannel,
    ExecutionDomain,
    ExecutionMaturityLevel,
    OperationType,
    RiskLevel,
)


class ExecutionActionDefinition(BaseModel):
    __tablename__ = "execution_action_definitions"

    action_code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    domain: Mapped[ExecutionDomain] = mapped_column(
        Enum(ExecutionDomain, native_enum=False, length=20), default=ExecutionDomain.GENERAL, nullable=False
    )
    platform: Mapped[str | None] = mapped_column(String(50), nullable=True)
    channel: Mapped[ExecutionChannel] = mapped_column(
        Enum(ExecutionChannel, native_enum=False, length=20), default=ExecutionChannel.BROWSER, nullable=False
    )
    operation_type: Mapped[OperationType] = mapped_column(
        Enum(OperationType, native_enum=False, length=20), default=OperationType.READ, nullable=False
    )
    risk_level: Mapped[RiskLevel] = mapped_column(
        Enum(RiskLevel, native_enum=False, length=5), default=RiskLevel.L1, nullable=False
    )
    minimum_maturity_level: Mapped[ExecutionMaturityLevel] = mapped_column(
        Enum(ExecutionMaturityLevel, native_enum=False, length=40),
        default=ExecutionMaturityLevel.LEVEL_1_OBSERVE,
        nullable=False,
    )
    required_agent_permissions: Mapped[list | None] = mapped_column(JSON, nullable=True)
    approval_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    approval_type: Mapped[str | None] = mapped_column(String(60), nullable=True)
    final_human_confirmation: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    dry_run_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    snapshot_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verification_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reversible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    compensating_action_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    allowed_execution_modes: Mapped[list | None] = mapped_column(JSON, nullable=True)
    allowed_agents: Mapped[list | None] = mapped_column(JSON, nullable=True)
    input_schema: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    output_schema: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    prohibited_conditions: Mapped[list | None] = mapped_column(JSON, nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ExecutionActionDefinition {self.action_code} {self.risk_level.value}>"
