"""Marketplace session pool, evidence collector and file exchange (Phase 11)."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.browser_session import BrowserSession
from app.models.enums import BrowserSessionStatus
from app.models.execution_artifact import ExecutionArtifact
from app.repositories.execution import BrowserSessionRepository, ExecutionArtifactRepository
from app.services.audit import AuditService
from app.services.execution_config import download_rules_config


class SessionPoolService:
    """Named sessions — one platform, one agent, one case; never the default."""

    def __init__(self, session_repo: BrowserSessionRepository | None = None,
                 audit_service: AuditService | None = None) -> None:
        self._sessions = session_repo or BrowserSessionRepository()
        self._audit = audit_service or AuditService()

    def create_session(self, db: Session, *, platform: str, agent_id: int | None,
                       case_id: int | None) -> BrowserSession:
        session = self._sessions.create(db, BrowserSession(
            session_code=f"SESS-{platform.lower()}-{uuid.uuid4().hex[:8]}",
            agent_id=agent_id, platform=platform, case_id=case_id,
            browser_engine="mock", status=BrowserSessionStatus.CREATED,
            isolation_mode="NAMED",
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=settings.BROWSER_SESSION_TIMEOUT_MINUTES),
        ))
        self._audit.record(db, entity_type="browser_session", entity_id=session.id,
                           action="BROWSER_SESSION_CREATED",
                           after={"platform": platform, "case_id": case_id})
        db.commit()
        return session

    def list_active(self, db: Session) -> list[BrowserSession]:
        return [s for s in self._sessions.list(db) if s.status == BrowserSessionStatus.ACTIVE]

    def close(self, db: Session, session_id: int) -> BrowserSession:
        session = self._sessions.get(db, session_id)
        if session is None:
            raise ValueError(f"session not found: {session_id}")
        session.status = BrowserSessionStatus.CLOSED
        session.closed_at = datetime.now(timezone.utc)
        self._sessions.update(db, session)
        db.commit()
        return session


class EvidenceCollector:
    """Collects screenshots / downloads / documents and stores references."""

    def __init__(self, artifact_repo: ExecutionArtifactRepository | None = None,
                 audit_service: AuditService | None = None) -> None:
        self._artifacts = artifact_repo or ExecutionArtifactRepository()
        self._audit = audit_service or AuditService()

    def collect(self, db: Session, *, request_id: int | None, artifact_type: str,
                reference: str, content_hash: str | None = None, mime_type: str | None = None,
                source_url: str | None = None) -> ExecutionArtifact:
        artifact = self._artifacts.create(db, ExecutionArtifact(
            execution_request_id=request_id, artifact_type=artifact_type,
            reference=reference, content_hash=content_hash, mime_type=mime_type,
            source_url=source_url, retention_days=30, redaction_applied=True,
        ))
        self._audit.record(db, entity_type="execution_artifact", entity_id=artifact.id,
                           action="EVIDENCE_COLLECTED", after={"type": artifact_type})
        db.commit()
        return artifact


class FileExchangeService:
    """CSV/Excel/PDF/ZIP/images — import/export validation and hashing."""

    _ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "csv", "json", "xlsx", "zip"}

    def validate_import(self, filename: str, content_hash: str | None) -> dict:
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext not in self._ALLOWED_EXTENSIONS:
            return {"valid": False, "reason": f"unsupported extension: {ext}"}
        if not content_hash:
            return {"valid": False, "reason": "missing content hash"}
        return {"valid": True, "extension": ext, "hash": content_hash}
