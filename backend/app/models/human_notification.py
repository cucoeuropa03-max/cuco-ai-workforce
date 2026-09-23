"""HumanNotification — one notification sent to a human through the hub."""
from sqlalchemy import Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import HumanNotificationCategory, NotificationPriority


class HumanNotification(BaseModel):
    __tablename__ = "human_notifications"

    notification_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    human_user_id: Mapped[int] = mapped_column(
        ForeignKey("human_users.id"), nullable=False, index=True
    )
    category: Mapped[HumanNotificationCategory] = mapped_column(
        Enum(HumanNotificationCategory, native_enum=False, length=20), nullable=False, index=True
    )
    priority: Mapped[NotificationPriority] = mapped_column(
        Enum(NotificationPriority, native_enum=False, length=20),
        default=NotificationPriority.MEDIUM,
        nullable=False,
    )
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    entity_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    case_id: Mapped[int | None] = mapped_column(ForeignKey("cases.id"), nullable=True, index=True)
    approval_id: Mapped[int | None] = mapped_column(ForeignKey("approvals.id"), nullable=True, index=True)
    task_id: Mapped[int | None] = mapped_column(ForeignKey("tasks.id"), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(20), default="PENDING", nullable=False)
    action_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    read_at: Mapped[str | None] = mapped_column(String(50), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<HumanNotification {self.notification_code} {self.priority.value}>"
