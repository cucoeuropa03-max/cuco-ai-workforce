"""Notification engine — in-app + Cumora notifications (Phase 7)."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.enums import NotificationSeverity, NotificationType
from app.models.office_notification import OfficeNotification
from app.repositories.office_notification import (
    OfficeNotificationRepository,
    SQLAlchemyOfficeNotificationRepository,
)
from app.services.audit import AuditService


class NotificationService:
    def __init__(self, repository: OfficeNotificationRepository | None = None,
                 audit_service: AuditService | None = None) -> None:
        self._repo = repository or SQLAlchemyOfficeNotificationRepository()
        self._audit = audit_service or AuditService()

    def create(
        self, db: Session, *, recipient_agent_id: int | None, notification_type: NotificationType,
        severity: NotificationSeverity, title: str, message: str,
        channel_code: str | None = None, case_id: int | None = None,
    ) -> OfficeNotification:
        notification = self._repo.create(db, OfficeNotification(
            recipient_type="AGENT" if recipient_agent_id else "SYSTEM",
            recipient_agent_id=recipient_agent_id,
            channel_code=channel_code,
            case_id=case_id,
            notification_type=notification_type,
            severity=severity,
            title=title,
            message=message,
            status="PENDING",
        ))
        self._audit.record(db, entity_type="office_notification", entity_id=notification.id,
                           action="NOTIFICATION_CREATED", after={"type": notification_type.value, "severity": severity.value})
        db.commit()
        db.refresh(notification)
        return notification

    def list(self, db: Session, *, recipient_agent_id: int | None = None, skip: int = 0, limit: int = 50):
        return self._repo.list(db, recipient_agent_id=recipient_agent_id, skip=skip, limit=limit)
