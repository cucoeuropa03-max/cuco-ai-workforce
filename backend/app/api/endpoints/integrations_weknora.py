"""WeKnora integration API — /api/v1/integrations/weknora."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.weknora import WeKnoraHealthResponse, WeKnoraKnowledgeBaseRead
from app.services.knowledge_service import KnowledgeService

router = APIRouter(prefix="/integrations/weknora", tags=["weknora"])


@router.get("/health", response_model=WeKnoraHealthResponse)
def weknora_health(db: Session = Depends(get_db)) -> WeKnoraHealthResponse:
    return KnowledgeService().health(db)


@router.get("/knowledge-bases", response_model=list[WeKnoraKnowledgeBaseRead])
def weknora_knowledge_bases(db: Session = Depends(get_db)) -> list[WeKnoraKnowledgeBaseRead]:
    return KnowledgeService().list_knowledge_bases()
