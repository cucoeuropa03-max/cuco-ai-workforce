"""ChannelInboundEvent — an append-only record of a human action arriving from a
channel. This is the audit trail of "who approved / rejected / escalated".

Inbound events NEVER execute a business action themselves; they are routed
through the hubs into the Approval / Task / Workflow engines.
"""
from datetime import datetime

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.enums import ChannelInboundAction, HumanChannelCode


class ChannelInboundEvent(Base):
    __tablename__ = "channel_inbound_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    channel_code: Mapped[HumanChannelCode] = mapped_column(
        Enum(HumanChannelCode, native_enum=False, length=20), nullable=False
    )
    action: Mapped[ChannelInboundAction] = mapped_column(
        Enum(ChannelInboundAction, native_enum=False, length=30), nullable=False, index=True
    )
    human_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("human_users.id"), nullable=True, index=True
    )
    entity_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), default="PROCESSED", nullable=False)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ChannelInboundEvent {self.action.value} {self.entity_type}/{self.entity_id}>"
