"""Persistence for the Phase 10 Execution Governance Layer."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.browser_command_record import BrowserCommandRecord
from app.models.browser_domain_policy import BrowserDomainPolicy
from app.models.browser_profile_reference import BrowserProfileReference
from app.models.browser_session import BrowserSession
from app.models.execution_action_definition import ExecutionActionDefinition
from app.models.execution_artifact import ExecutionArtifact
from app.models.execution_lock import ExecutionLock
from app.models.execution_plan import ExecutionPlan
from app.models.execution_policy_decision import ExecutionPolicyDecision
from app.models.execution_replay_record import ExecutionReplayRecord
from app.models.execution_request import ExecutionRequest
from app.models.execution_token import OneTimeExecutionToken
from app.models.execution_verification import ExecutionVerification


class ExecutionActionDefinitionRepository:
    def list(self, db: Session) -> list[ExecutionActionDefinition]:
        return list(db.scalars(select(ExecutionActionDefinition).where(
            ExecutionActionDefinition.deleted_at.is_(None)).order_by(ExecutionActionDefinition.id)))

    def get_by_code(self, db: Session, action_code: str) -> ExecutionActionDefinition | None:
        return db.scalar(select(ExecutionActionDefinition).where(
            ExecutionActionDefinition.action_code == action_code,
            ExecutionActionDefinition.deleted_at.is_(None)))

    def upsert(self, db: Session, action_code: str, **fields) -> ExecutionActionDefinition:
        row = self.get_by_code(db, action_code)
        if row is None:
            row = ExecutionActionDefinition(action_code=action_code, **fields)
            db.add(row)
        else:
            for key, value in fields.items():
                setattr(row, key, value)
        db.flush()
        return row


class ExecutionRequestRepository:
    def create(self, db: Session, request: ExecutionRequest) -> ExecutionRequest:
        db.add(request)
        db.flush()
        return request

    def get(self, db: Session, request_id: int) -> ExecutionRequest | None:
        return db.scalar(select(ExecutionRequest).where(
            ExecutionRequest.id == request_id, ExecutionRequest.deleted_at.is_(None)))

    def list(self, db: Session, *, skip: int = 0, limit: int = 50) -> list[ExecutionRequest]:
        return list(db.scalars(select(ExecutionRequest).where(
            ExecutionRequest.deleted_at.is_(None)).order_by(ExecutionRequest.id.desc()).offset(skip).limit(limit)))

    def update(self, db: Session, request: ExecutionRequest) -> ExecutionRequest:
        db.flush()
        return request


class ExecutionPlanRepository:
    def create(self, db: Session, plan: ExecutionPlan) -> ExecutionPlan:
        db.add(plan)
        db.flush()
        return plan

    def get(self, db: Session, plan_id: int) -> ExecutionPlan | None:
        return db.scalar(select(ExecutionPlan).where(
            ExecutionPlan.id == plan_id, ExecutionPlan.deleted_at.is_(None)))

    def get_latest_for_request(self, db: Session, request_id: int) -> ExecutionPlan | None:
        return db.scalar(select(ExecutionPlan).where(
            ExecutionPlan.execution_request_id == request_id,
            ExecutionPlan.deleted_at.is_(None)).order_by(ExecutionPlan.plan_version.desc()).limit(1))


class ExecutionPolicyDecisionRepository:
    def create(self, db: Session, decision: ExecutionPolicyDecision) -> ExecutionPolicyDecision:
        db.add(decision)
        db.flush()
        return decision

    def get_latest_for_request(self, db: Session, request_id: int) -> ExecutionPolicyDecision | None:
        return db.scalar(select(ExecutionPolicyDecision).where(
            ExecutionPolicyDecision.execution_request_id == request_id,
            ExecutionPolicyDecision.deleted_at.is_(None)).order_by(ExecutionPolicyDecision.id.desc()).limit(1))


class ExecutionArtifactRepository:
    def create(self, db: Session, artifact: ExecutionArtifact) -> ExecutionArtifact:
        db.add(artifact)
        db.flush()
        return artifact

    def list_by_request(self, db: Session, request_id: int) -> list[ExecutionArtifact]:
        return list(db.scalars(select(ExecutionArtifact).where(
            ExecutionArtifact.execution_request_id == request_id,
            ExecutionArtifact.deleted_at.is_(None))))


class ExecutionVerificationRepository:
    def create(self, db: Session, verification: ExecutionVerification) -> ExecutionVerification:
        db.add(verification)
        db.flush()
        return verification

    def get_latest_for_request(self, db: Session, request_id: int) -> ExecutionVerification | None:
        return db.scalar(select(ExecutionVerification).where(
            ExecutionVerification.execution_request_id == request_id,
            ExecutionVerification.deleted_at.is_(None)).order_by(ExecutionVerification.id.desc()).limit(1))


class OneTimeExecutionTokenRepository:
    def create(self, db: Session, token: OneTimeExecutionToken) -> OneTimeExecutionToken:
        db.add(token)
        db.flush()
        return token

    def get_by_hash(self, db: Session, token_hash: str) -> OneTimeExecutionToken | None:
        return db.scalar(select(OneTimeExecutionToken).where(
            OneTimeExecutionToken.token_hash == token_hash,
            OneTimeExecutionToken.deleted_at.is_(None)))

    def update(self, db: Session, token: OneTimeExecutionToken) -> OneTimeExecutionToken:
        db.flush()
        return token


class BrowserSessionRepository:
    def create(self, db: Session, session: BrowserSession) -> BrowserSession:
        db.add(session)
        db.flush()
        return session

    def get(self, db: Session, session_id: int) -> BrowserSession | None:
        return db.scalar(select(BrowserSession).where(
            BrowserSession.id == session_id, BrowserSession.deleted_at.is_(None)))

    def get_by_code(self, db: Session, code: str) -> BrowserSession | None:
        return db.scalar(select(BrowserSession).where(
            BrowserSession.session_code == code, BrowserSession.deleted_at.is_(None)))

    def list(self, db: Session, *, skip: int = 0, limit: int = 50) -> list[BrowserSession]:
        return list(db.scalars(select(BrowserSession).where(
            BrowserSession.deleted_at.is_(None)).order_by(BrowserSession.id.desc()).offset(skip).limit(limit)))

    def update(self, db: Session, session: BrowserSession) -> BrowserSession:
        db.flush()
        return session


class BrowserProfileReferenceRepository:
    def create(self, db: Session, profile: BrowserProfileReference) -> BrowserProfileReference:
        db.add(profile)
        db.flush()
        return profile

    def list(self, db: Session) -> list[BrowserProfileReference]:
        return list(db.scalars(select(BrowserProfileReference).where(
            BrowserProfileReference.deleted_at.is_(None))))


class BrowserCommandRecordRepository:
    def create(self, db: Session, record: BrowserCommandRecord) -> BrowserCommandRecord:
        db.add(record)
        db.flush()
        return record

    def list_by_request(self, db: Session, request_id: int) -> list[BrowserCommandRecord]:
        return list(db.scalars(select(BrowserCommandRecord).where(
            BrowserCommandRecord.execution_request_id == request_id,
            BrowserCommandRecord.deleted_at.is_(None)).order_by(BrowserCommandRecord.step_number)))


class ExecutionReplayRecordRepository:
    def create(self, db: Session, replay: ExecutionReplayRecord) -> ExecutionReplayRecord:
        db.add(replay)
        db.flush()
        return replay

    def get_for_request(self, db: Session, request_id: int) -> ExecutionReplayRecord | None:
        return db.scalar(select(ExecutionReplayRecord).where(
            ExecutionReplayRecord.execution_request_id == request_id,
            ExecutionReplayRecord.deleted_at.is_(None)).order_by(ExecutionReplayRecord.id.desc()).limit(1))


class ExecutionLockRepository:
    def get_by_key(self, db: Session, lock_key: str) -> ExecutionLock | None:
        return db.scalar(select(ExecutionLock).where(
            ExecutionLock.lock_key == lock_key, ExecutionLock.deleted_at.is_(None)))

    def acquire(self, db: Session, lock_key: str, request_id: int, ttl_minutes: int = 30) -> ExecutionLock:
        lock = self.get_by_key(db, lock_key)
        now = datetime.now(timezone.utc)
        if lock is None:
            lock = ExecutionLock(lock_key=lock_key, execution_request_id=request_id,
                                 locked_by="execution", expires_at=now + timedelta(minutes=ttl_minutes))
            db.add(lock)
            db.flush()
            return lock
        # Lock is free if expired; otherwise it is held.
        if lock.expires_at is not None and lock.expires_at <= now:
            lock.execution_request_id = request_id
            lock.expires_at = now + timedelta(minutes=ttl_minutes)
            db.flush()
            return lock
        return lock

    def is_held(self, db: Session, lock_key: str) -> bool:
        lock = self.get_by_key(db, lock_key)
        if lock is None:
            return False
        return lock.expires_at is not None and lock.expires_at > datetime.now(timezone.utc)

    def release(self, db: Session, lock_key: str) -> None:
        lock = self.get_by_key(db, lock_key)
        if lock is not None:
            lock.released_at = datetime.now(timezone.utc)
            lock.expires_at = datetime.now(timezone.utc)
            db.flush()


class BrowserDomainPolicyRepository:
    def list(self, db: Session) -> list[BrowserDomainPolicy]:
        return list(db.scalars(select(BrowserDomainPolicy).where(
            BrowserDomainPolicy.deleted_at.is_(None))))

    def get_by_domain(self, db: Session, domain: str) -> BrowserDomainPolicy | None:
        return db.scalar(select(BrowserDomainPolicy).where(
            BrowserDomainPolicy.domain == domain, BrowserDomainPolicy.deleted_at.is_(None)))
