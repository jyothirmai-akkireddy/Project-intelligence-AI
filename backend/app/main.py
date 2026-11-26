from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core import config

app = FastAPI(title=config.APP_NAME, version=config.VERSION)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[config.ORIGIN],
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["*"],
)
app.include_router(api_router, prefix=config.API_PREFIX)


@app.get("/")
def root():
    return {"message": "Project Intelligence API is running", "documentation": "/docs"}
