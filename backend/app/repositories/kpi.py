"""KPI definition persistence — interface + SQLAlchemy implementation."""
from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.kpi_definition import KpiDefinition


class KpiDefinitionRepository(ABC):
    @abstractmethod
    def create(self, db: Session, kpi: KpiDefinition) -> KpiDefinition: ...

    @abstractmethod
    def list_by_agent(self, db: Session, employee_id: int) -> list[KpiDefinition]: ...


class SQLAlchemyKpiDefinitionRepository(KpiDefinitionRepository):
    def create(self, db: Session, kpi: KpiDefinition) -> KpiDefinition:
        db.add(kpi)
        db.flush()
        return kpi

    def list_by_agent(self, db: Session, employee_id: int) -> list[KpiDefinition]:
        return list(
            db.scalars(
                select(KpiDefinition)
                .where(
                    KpiDefinition.employee_id == employee_id,
                    KpiDefinition.deleted_at.is_(None),
                )
                .order_by(KpiDefinition.id)
            )
        )
