"""OfficeNotification — in-app + Cumora notifications (Phase 7)."""
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import NotificationSeverity, NotificationType, SyncStatus


class OfficeNotification(BaseModel):
    __tablename__ = "office_notifications"

    notification_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    recipient_type: Mapped[str] = mapped_column(String(20), default="SYSTEM", nullable=False)
    recipient_agent_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"), nullable=True, index=True)
    recipient_human_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    channel_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    case_id: Mapped[int | None] = mapped_column(ForeignKey("cases.id"), nullable=True, index=True)
    entity_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    notification_type: Mapped[NotificationType] = mapped_column(
        Enum(NotificationType, native_enum=False, length=40), nullable=False, index=True
    )
    severity: Mapped[NotificationSeverity] = mapped_column(
        Enum(NotificationSeverity, native_enum=False, length=20), default=NotificationSeverity.INFO, nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    action_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="PENDING", nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    external_notification_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    sync_status: Mapped[SyncStatus] = mapped_column(
        Enum(SyncStatus, native_enum=False, length=20), default=SyncStatus.PENDING, nullable=False
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<OfficeNotification {self.notification_code} {self.severity.value}>"
