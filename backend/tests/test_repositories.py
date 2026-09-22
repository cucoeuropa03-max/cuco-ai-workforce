"""Repository-level tests for soft delete, filters and aggregation."""
from sqlalchemy.orm import Session

from app.models.case import Case
from app.models.enums import CaseStatus
from app.repositories.case import SQLAlchemyCaseRepository


def test_case_repository_soft_delete(db_engine):
    repo = SQLAlchemyCaseRepository()
    with Session(db_engine) as db:
        case = repo.create(db, Case(title="Soft delete me"))
        db.commit()
        case_id = case.id

    with Session(db_engine) as db:
        case = repo.get(db, case_id)
        assert case is not None
        repo.soft_delete(db, case)
        db.commit()

    with Session(db_engine) as db:
        assert repo.get(db, case_id) is None


def test_case_repository_count_by_status(db_engine):
    repo = SQLAlchemyCaseRepository()
    with Session(db_engine) as db:
        repo.create(db, Case(title="A", status=CaseStatus.NEW))
        repo.create(db, Case(title="B", status=CaseStatus.NEW))
        repo.create(db, Case(title="C", status=CaseStatus.CLOSED))
        db.commit()

        counts = repo.count_by_status(db)
        assert counts["NEW"] == 2
        assert counts["CLOSED"] == 1


def test_case_repository_list_excludes_deleted(db_engine):
    repo = SQLAlchemyCaseRepository()
    with Session(db_engine) as db:
        keep = repo.create(db, Case(title="Keep", status=CaseStatus.NEW))
        drop = repo.create(db, Case(title="Drop", status=CaseStatus.NEW))
        db.commit()
        repo.soft_delete(db, drop)
        db.commit()

        items, total = repo.list(db, skip=0, limit=50, case_type=None, status=None,
                                 risk_level=None, priority=None, platform=None, search=None)
        ids = {c.id for c in items}
        assert keep.id in ids
        assert drop.id not in ids
        assert total == 1
