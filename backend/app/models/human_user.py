"""HumanUser — a human operator the AI workforce can reach.

Humans receive notifications, decide approvals, accept/reject tasks, and
escalate. A human NEVER executes a business action directly — every decision
returns to the Approval / Task / Workflow engines.
"""
from sqlalchemy import JSON, Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import HumanRole


class HumanUser(BaseModel):
    __tablename__ = "human_users"

    user_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str | None] = mapped_column(String(200), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    role: Mapped[HumanRole] = mapped_column(
        Enum(HumanRole, native_enum=False, length=20),
        default=HumanRole.OPERATOR,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)
    # {"channels": [...], "quiet_hours": {...}, "priority_floor": "MEDIUM"}
    notification_preferences: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # e.g. {"max_approval_amount": 500.0, "approval_types": [...], "risk_levels": [...]}
    approval_rights: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # e.g. {"knowledge_scopes": [...]}
    knowledge_rights: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    timezone: Mapped[str | None] = mapped_column(String(50), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<HumanUser {self.user_code} {self.role.value}>"
