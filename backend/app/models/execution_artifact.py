"""ExecutionArtifact — reference to a screenshot / download / snapshot artifact.

Only a reference + hash + retention policy is stored; the bytes live under
BROWSER_ARTIFACT_ROOT / BROWSER_DOWNLOAD_ROOT (never in the DB).
"""
from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel


class ExecutionArtifact(BaseModel):
    __tablename__ = "execution_artifacts"

    execution_request_id: Mapped[int | None] = mapped_column(
        ForeignKey("execution_requests.id"), nullable=True, index=True
    )
    artifact_type: Mapped[str] = mapped_column(String(30), nullable=False)  # SCREENSHOT / SNAPSHOT / DOWNLOAD / VERIFICATION
    reference: Mapped[str] = mapped_column(String(500), nullable=False)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    retention_days: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    redaction_applied: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ExecutionArtifact {self.artifact_type} {self.reference}>"
