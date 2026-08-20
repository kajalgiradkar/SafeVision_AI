# backend/app/schemas/health.py
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = Field(default="ok", description="Status of the backend service")
    service: str = Field(default="SafeVision AI", description="Service name")
