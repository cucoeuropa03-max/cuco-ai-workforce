"""MarketplaceChangeEvent — a detected platform page/domain/layout change."""
from datetime import datetime

from sqlalchemy import DateTime, Enum, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import MarketplaceChangeType, MarketplacePlatform


class MarketplaceChangeEvent(BaseModel):
    __tablename__ = "marketplace_change_events"

    platform: Mapped[MarketplacePlatform] = mapped_column(
        Enum(MarketplacePlatform, native_enum=False, length=20), nullable=False, index=True
    )
    change_type: Mapped[MarketplaceChangeType] = mapped_column(
        Enum(MarketplaceChangeType, native_enum=False, length=30), nullable=False, index=True
    )
    page_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), default="HIGH", nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<MarketplaceChangeEvent {self.platform.value} {self.change_type.value}>"
