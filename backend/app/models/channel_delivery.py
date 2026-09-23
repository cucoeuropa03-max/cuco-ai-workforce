"""ChannelDelivery — one outbound delivery of a notification to a channel.

This is the audit trail of "who received" and "who clicked".
"""
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import ChannelDeliveryStatus, HumanChannelCode


class ChannelDelivery(BaseModel):
    __tablename__ = "channel_deliveries"

    notification_id: Mapped[int] = mapped_column(
        ForeignKey("human_notifications.id"), nullable=False, index=True
    )
    channel_code: Mapped[HumanChannelCode] = mapped_column(
        Enum(HumanChannelCode, native_enum=False, length=20), nullable=False
    )
    channel_identity: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[ChannelDeliveryStatus] = mapped_column(
        Enum(ChannelDeliveryStatus, native_enum=False, length=20),
        default=ChannelDeliveryStatus.PENDING,
        nullable=False,
    )
    external_message_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    clicked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(500), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ChannelDelivery {self.channel_code.value} {self.status.value}>"
