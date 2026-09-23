"""OperationalReview — a generated daily / weekly / monthly operations review."""
from datetime import datetime

from sqlalchemy import DateTime, Enum, JSON, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import ReviewPeriod


class OperationalReview(BaseModel):
    __tablename__ = "operational_reviews"

    review_period: Mapped[ReviewPeriod] = mapped_column(
        Enum(ReviewPeriod, native_enum=False, length=10), nullable=False, index=True
    )
    period_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    period_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    findings: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<OperationalReview {self.review_period.value} {self.id}>"
