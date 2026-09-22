"""CumoraChannelMapping — local logical channel → external channel mapping."""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import SyncStatus


class CumoraChannelMapping(BaseModel):
    __tablename__ = "cumora_channel_mappings"

    channel_code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    external_channel_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    read_only: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    write_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    auto_create: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sync_status: Mapped[SyncStatus] = mapped_column(
        Enum(SyncStatus, native_enum=False, length=20), default=SyncStatus.PENDING, nullable=False
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<CumoraChannelMapping {self.channel_code}>"
