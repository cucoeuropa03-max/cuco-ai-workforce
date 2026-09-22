"""Knowledge admin API — /api/v1/knowledge (scope matrix + mapping status)."""
from fastapi import APIRouter

from app.schemas.knowledge import KnowledgeCollectionRead
from app.services.knowledge_service import KnowledgeService

router = APIRouter(prefix="/knowledge", tags=["knowledge-admin"])


@router.get("/scopes", response_model=list[KnowledgeCollectionRead])
def list_scopes() -> list[KnowledgeCollectionRead]:
    return KnowledgeService().list_collections()


@router.get("/mapping-status")
def mapping_status() -> dict:
    return KnowledgeService().mapping_status()
