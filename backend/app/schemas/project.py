from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=5000)


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)


class ProjectResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: UUID
    name: str
    description: str
    created_at: datetime
    updated_at: datetime


class ProjectEnvelope(BaseModel):
    data: ProjectResponse


class ProjectListEnvelope(BaseModel):
    data: list[ProjectResponse]


class DatabaseHealthData(BaseModel):
    status: str
    database: str
    storage: str
    bucket: str


class DatabaseHealthEnvelope(BaseModel):
    data: DatabaseHealthData
