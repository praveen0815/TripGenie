from fastapi import APIRouter, Depends

from app.core.config import get_settings
from app.domain.auth.dependencies import get_current_user
from app.domain.auth.models import User
from app.domain.external.factory import create_tool_registry
from app.domain.research.agent import DestinationResearchAgent
from app.domain.research.schemas import DestinationResearchRequest, DestinationResearchResult

router = APIRouter(prefix="/research", tags=["destination-research"])


@router.post("/destination", response_model=DestinationResearchResult)
def research_destination(
    payload: DestinationResearchRequest,
    current_user: User = Depends(get_current_user),
) -> DestinationResearchResult:
    registry = create_tool_registry(get_settings())
    return DestinationResearchAgent(registry).run(payload)
