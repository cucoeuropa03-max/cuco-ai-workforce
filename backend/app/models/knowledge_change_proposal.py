"""KnowledgeChangeProposal — a draft knowledge change derived from a lesson.

Approval and publication are kept strictly separate: an APPROVED proposal is
NOT yet published, and publication is always driven through the Phase 4
KnowledgePublicationService after human approval.
"""
from datetime import datetime

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import KnowledgeProposalStatus, ProposedChangeType, RiskLevel


class KnowledgeChangeProposal(BaseModel):
    __tablename__ = "knowledge_change_proposals"

    proposal_number: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True
    )
    source_lesson_id: Mapped[int | None] = mapped_column(
        ForeignKey("lesson_candidates.id"), nullable=True, index=True
    )
    source_case_id: Mapped[int | None] = mapped_column(
        ForeignKey("cases.id"), nullable=True
    )
    proposed_by_agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id"), nullable=True
    )
    proposal_type: Mapped[ProposedChangeType] = mapped_column(
        Enum(ProposedChangeType, native_enum=False, length=50),
        default=ProposedChangeType.NO_KNOWLEDGE_CHANGE,
        nullable=False,
    )
    target_scope_code: Mapped[str] = mapped_column(String(100), nullable=False)
    target_external_knowledge_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    target_version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    current_content_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    proposed_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    change_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    business_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_references: Mapped[list | None] = mapped_column(JSON, nullable=True)
    affected_sop_codes: Mapped[list | None] = mapped_column(JSON, nullable=True)
    affected_platforms: Mapped[list | None] = mapped_column(JSON, nullable=True)
    risk_level: Mapped[RiskLevel] = mapped_column(
        Enum(RiskLevel, native_enum=False, length=5),
        default=RiskLevel.L1,
        nullable=False,
    )
    status: Mapped[KnowledgeProposalStatus] = mapped_column(
        Enum(KnowledgeProposalStatus, native_enum=False, length=40),
        default=KnowledgeProposalStatus.DRAFT,
        nullable=False,
        index=True,
    )
    payload_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    approval_id: Mapped[int | None] = mapped_column(
        ForeignKey("approvals.id"), nullable=True, index=True
    )
    publication_id: Mapped[int | None] = mapped_column(
        ForeignKey("knowledge_publications.id"), nullable=True, index=True
    )
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<KnowledgeChangeProposal {self.proposal_number} {self.status.value}>"
