from fastapi import APIRouter
from app.core import config
from app.schemas.health import HealthResponse
router = APIRouter(tags=['Health'])
@router.get('/health', response_model=HealthResponse)
def health():
    return HealthResponse(status='healthy', service=config.APP_NAME, version=config.VERSION, environment=config.ENV)
