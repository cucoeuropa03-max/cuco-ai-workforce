"""Pytest fixtures and test isolation."""
import sys
from pathlib import Path

# Ensure the backend package is importable regardless of cwd.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.database.session import get_db
from app.main import app


@pytest.fixture()
def db_engine():
    """In-memory SQLite engine with the foundation schema created."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture()
def client(db_engine):
    """Test client wired to an isolated in-memory database."""
    testing_session = sessionmaker(
        bind=db_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )

    def override_get_db():
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def seeded_org(db_engine):
    """Seed 9 permissions + 4 AI employees, returning their ids."""
    from app.models.employee import Employee
    from app.models.enums import AgentMode, AgentStatus
    from app.models.permission import Permission

    codes = [
        "CASE_VIEW", "CASE_CREATE", "CASE_ASSIGN", "TASK_CREATE", "TASK_ASSIGN",
        "APPROVAL_CREATE", "KNOWLEDGE_VIEW", "KNOWLEDGE_REVIEW", "AUDIT_VIEW",
    ]
    with Session(db_engine) as db:
        perms = {c: Permission(permission_code=c, name=c, description="") for c in codes}
        for p in perms.values():
            db.add(p)
        db.flush()

        def mk(code, name, department, perm_codes, manager=None):
            e = Employee(
                employee_code=code,
                name=name,
                department=department,
                status=AgentStatus.ACTIVE,
                mode=AgentMode.HUMAN_CONTROLLED,
                responsibilities=[f"Handle {department}"],
                restrictions=["No refunds"],
            )
            db.add(e)
            db.flush()
            e.permissions = [perms[c] for c in perm_codes]
            if manager is not None:
                e.manager = manager
            return e

        coo = mk("AGT-COO", "AI COO", "Operations", ["CASE_VIEW", "CASE_ASSIGN", "APPROVAL_CREATE", "KNOWLEDGE_VIEW"])
        ret = mk("AGT-RET", "Return Agent", "Returns", ["CASE_VIEW", "CASE_CREATE", "KNOWLEDGE_VIEW"], manager=coo)
        rfd = mk("AGT-RFD", "Refund Agent", "Refunds", ["CASE_VIEW", "CASE_CREATE", "KNOWLEDGE_VIEW"], manager=coo)
        dsp = mk("AGT-DSP", "Dispute Agent", "Disputes", ["CASE_VIEW", "CASE_CREATE", "KNOWLEDGE_VIEW"], manager=coo)
        db.commit()
        return {"coo": coo.id, "ret": ret.id, "rfd": rfd.id, "dsp": dsp.id}


@pytest.fixture(autouse=True)
def _hermetic_weknora(monkeypatch):
    """Tests always exercise the MOCK WeKnora client, independent of `.env`.

    The real `.env` may set WEKNORA_MODE=REMOTE (pointing at a live instance),
    which must not leak into the regression suite.
    """
    from app.core.config import settings

    monkeypatch.setattr(settings, "WEKNORA_MODE", "MOCK")
    monkeypatch.setattr(settings, "WEKNORA_ENABLE_WRITE", False)
