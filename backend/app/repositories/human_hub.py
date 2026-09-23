"""Persistence for the Phase 9 Human Interaction Hub."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.channel_configuration import ChannelConfiguration
from app.models.channel_delivery import ChannelDelivery
from app.models.channel_inbound_event import ChannelInboundEvent
from app.models.human_channel_identity import HumanChannelIdentity
from app.models.human_notification import HumanNotification
from app.models.human_user import HumanUser


class HumanUserRepository:
    def create(self, db: Session, user: HumanUser) -> HumanUser:
        db.add(user)
        db.flush()
        return user

    def get(self, db: Session, user_id: int) -> HumanUser | None:
        return db.scalar(select(HumanUser).where(
            HumanUser.id == user_id, HumanUser.deleted_at.is_(None)))

    def get_by_code(self, db: Session, code: str) -> HumanUser | None:
        return db.scalar(select(HumanUser).where(
            HumanUser.user_code == code, HumanUser.deleted_at.is_(None)))

    def list(self, db: Session, *, skip: int = 0, limit: int = 50) -> list[HumanUser]:
        return list(db.scalars(select(HumanUser).where(HumanUser.deleted_at.is_(None))
                               .order_by(HumanUser.id).offset(skip).limit(limit)))


class HumanChannelIdentityRepository:
    def create(self, db: Session, identity: HumanChannelIdentity) -> HumanChannelIdentity:
        db.add(identity)
        db.flush()
        return identity

    def list_by_user(self, db: Session, human_user_id: int) -> list[HumanChannelIdentity]:
        return list(db.scalars(select(HumanChannelIdentity).where(
            HumanChannelIdentity.human_user_id == human_user_id,
            HumanChannelIdentity.deleted_at.is_(None),
        )))


class ChannelConfigurationRepository:
    def list(self, db: Session) -> list[ChannelConfiguration]:
        return list(db.scalars(select(ChannelConfiguration).where(
            ChannelConfiguration.deleted_at.is_(None)).order_by(ChannelConfiguration.id)))

    def get_by_code(self, db: Session, channel_code: str) -> ChannelConfiguration | None:
        return db.scalar(select(ChannelConfiguration).where(
            ChannelConfiguration.channel_code == channel_code,
            ChannelConfiguration.deleted_at.is_(None),
        ))

    def upsert(self, db: Session, channel_code: str, **fields) -> ChannelConfiguration:
        row = self.get_by_code(db, channel_code)
        if row is None:
            row = ChannelConfiguration(channel_code=channel_code, **fields)
            db.add(row)
        else:
            for key, value in fields.items():
                setattr(row, key, value)
        db.flush()
        return row


class HumanNotificationRepository:
    def create(self, db: Session, notification: HumanNotification) -> HumanNotification:
        db.add(notification)
        db.flush()
        return notification

    def get(self, db: Session, notification_id: int) -> HumanNotification | None:
        return db.scalar(select(HumanNotification).where(
            HumanNotification.id == notification_id, HumanNotification.deleted_at.is_(None)))

    def list(self, db: Session, *, skip: int = 0, limit: int = 50,
             human_user_id: int | None = None) -> list[HumanNotification]:
        stmt = select(HumanNotification).where(HumanNotification.deleted_at.is_(None))
        if human_user_id is not None:
            stmt = stmt.where(HumanNotification.human_user_id == human_user_id)
        return list(db.scalars(stmt.order_by(HumanNotification.id.desc()).offset(skip).limit(limit)))


class ChannelDeliveryRepository:
    def create(self, db: Session, delivery: ChannelDelivery) -> ChannelDelivery:
        db.add(delivery)
        db.flush()
        return delivery

    def list_by_notification(self, db: Session, notification_id: int) -> list[ChannelDelivery]:
        return list(db.scalars(select(ChannelDelivery).where(
            ChannelDelivery.notification_id == notification_id,
            ChannelDelivery.deleted_at.is_(None),
        )))

    def update(self, db: Session, delivery: ChannelDelivery) -> ChannelDelivery:
        db.flush()
        return delivery


class ChannelInboundEventRepository:
    def create(self, db: Session, event: ChannelInboundEvent) -> ChannelInboundEvent:
        db.add(event)
        db.flush()
        return event

    def list(self, db: Session, *, skip: int = 0, limit: int = 50) -> list[ChannelInboundEvent]:
        return list(db.scalars(select(ChannelInboundEvent)
                               .order_by(ChannelInboundEvent.id.desc()).offset(skip).limit(limit)))
