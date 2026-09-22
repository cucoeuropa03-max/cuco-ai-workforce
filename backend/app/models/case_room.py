"""CaseRoom — the collaboration room mapped to a case (Phase 7)."""
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import CaseRoomStatus, CaseRoomType, SyncStatus


class CaseRoom(BaseModel):
    __tablename__ = "case_rooms"

    case_id: Mapped[int] = mapped_column(ForeignKey("cases.id"), nullable=False, index=True)
    room_code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    external_room_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    external_channel_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    room_type: Mapped[CaseRoomType] = mapped_column(
        Enum(CaseRoomType, native_enum=False, length=30),
        default=CaseRoomType.CASE, nullable=False,
    )
    status: Mapped[CaseRoomStatus] = mapped_column(
        Enum(CaseRoomStatus, native_enum=False, length=20),
        default=CaseRoomStatus.ACTIVE, nullable=False, index=True,
    )
    sync_status: Mapped[SyncStatus] = mapped_column(
        Enum(SyncStatus, native_enum=False, length=20),
        default=SyncStatus.PENDING, nullable=False, index=True,
    )
    created_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    last_activity_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<CaseRoom {self.room_code} {self.status.value}>"
