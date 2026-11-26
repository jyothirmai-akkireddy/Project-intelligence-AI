from fastapi import APIRouter

from app.api.v1 import analysis, assistant, blocker, database, documents, exports, health, projects, retrieval, risk, scope, report

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(database.router)
api_router.include_router(projects.router)
api_router.include_router(documents.router)
api_router.include_router(retrieval.router)
api_router.include_router(scope.router)
api_router.include_router(risk.router)
api_router.include_router(blocker.router)
api_router.include_router(analysis.router)
api_router.include_router(assistant.router)
api_router.include_router(exports.router)

api_router.include_router(report.router)
