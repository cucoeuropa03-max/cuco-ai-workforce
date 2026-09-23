"""MarketplaceEvent — an event on the marketplace event bus.

Events drive the Digital Twin (an event is applied to update the mirrored
state). The bus never executes marketplace actions.
"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import MarketplaceEventType, MarketplacePlatform


class MarketplaceEvent(BaseModel):
    __tablename__ = "marketplace_events"

    event_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    event_type: Mapped[MarketplaceEventType] = mapped_column(
        Enum(MarketplaceEventType, native_enum=False, length=30), nullable=False, index=True
    )
    platform: Mapped[MarketplacePlatform] = mapped_column(
        Enum(MarketplacePlatform, native_enum=False, length=20), nullable=False, index=True
    )
    aggregate_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    aggregate_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    processed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<MarketplaceEvent {self.event_type.value} {self.aggregate_id}>"
