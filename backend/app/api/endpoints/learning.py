"""Learning API — /api/v1/learning (summary, metrics, agent profile)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.agent_learning_profile import AgentLearningProfileRead
from app.schemas.learning_metrics import LearningMetricsResponse, LearningSummaryResponse
from app.services.agent_learning_profile_service import AgentLearningProfileService
from app.services.learning_metrics_service import LearningMetricsService

router = APIRouter(prefix="/learning", tags=["learning"])


@router.get("/summary", response_model=LearningSummaryResponse)
def learning_summary(db: Session = Depends(get_db)) -> LearningSummaryResponse:
    return LearningMetricsService().summary(db)


@router.get("/metrics", response_model=LearningMetricsResponse)
def learning_metrics(db: Session = Depends(get_db)) -> LearningMetricsResponse:
    return LearningMetricsService().metrics(db)


@router.get("/agents/{agent_id}/profile", response_model=AgentLearningProfileRead)
def agent_profile(agent_id: int, db: Session = Depends(get_db)) -> AgentLearningProfileRead:
    return AgentLearningProfileService().recalculate(db, agent_id)
