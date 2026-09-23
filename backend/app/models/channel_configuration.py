"""ChannelConfiguration — runtime config/health for one human channel.

Secrets are NOT stored here — they live in backend env vars. Only mode, enabled
flag, non-secret config and health state are persisted.
"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import HumanChannelCode


class ChannelConfiguration(BaseModel):
    __tablename__ = "channel_configurations"

    channel_code: Mapped[HumanChannelCode] = mapped_column(
        Enum(HumanChannelCode, native_enum=False, length=20), unique=True, nullable=False, index=True
    )
    mode: Mapped[str] = mapped_column(String(20), default="MOCK", nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    configuration: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="UNKNOWN", nullable=False)
    last_health_check_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error_code: Mapped[str | None] = mapped_column(String(100), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ChannelConfiguration {self.channel_code.value} {self.mode}>"
