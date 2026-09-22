"""Evidence — checklist management driven by evidence_templates.yaml."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.enums import EvidenceStatus
from app.models.evidence import Evidence
from app.repositories.evidence import EvidenceRepository, SQLAlchemyEvidenceRepository
from app.services.errors import NotFoundError
from app.services.workflow_config import WorkflowConfigService


class EvidenceService:
    def __init__(
        self,
        repository: EvidenceRepository | None = None,
        config: WorkflowConfigService | None = None,
    ) -> None:
        self._repo = repository or SQLAlchemyEvidenceRepository()
        self._config = config or WorkflowConfigService()

    def template_for(self, case_type: str | None) -> list[str]:
        return self._config.evidence_template(case_type or "OTHER")

    def initialize(self, db: Session, case_id: int, case_type: str | None) -> list[Evidence]:
        """Create REQUIRED checklist items from the template (idempotent)."""
        for name in self.template_for(case_type):
            if self._repo.get_by_name(db, case_id, name) is None:
                self._repo.create(
                    db, Evidence(case_id=case_id, name=name, status=EvidenceStatus.REQUIRED)
                )
        db.flush()
        return self._repo.list_by_case(db, case_id)

    def provide(
        self,
        db: Session,
        *,
        case_id: int,
        name: str,
        provided_by: str | None = None,
        note: str | None = None,
    ) -> Evidence:
        evidence = self._repo.get_by_name(db, case_id, name)
        if evidence is None:
            raise NotFoundError("Evidence", name)
        evidence.status = EvidenceStatus.PROVIDED
        evidence.provided_by = provided_by
        evidence.note = note
        return self._repo.update(db, evidence)

    def list_for_case(self, db: Session, case_id: int) -> list[Evidence]:
        return self._repo.list_by_case(db, case_id)

    def is_complete(self, db: Session, case_id: int) -> bool:
        items = self._repo.list_by_case(db, case_id)
        return bool(items) and all(i.status == EvidenceStatus.PROVIDED for i in items)
