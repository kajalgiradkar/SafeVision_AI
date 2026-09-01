# backend/app/schemas/health.py
import time
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = Field(default="ok", description="Liveness status of the backend service")
    service: str = Field(default="SafeVision AI", description="Service name")
    version: str = Field(default="1.0.0", description="API version")
    timestamp: float = Field(default_factory=time.time, description="Unix timestamp of the response")
    environment: str = Field(default="production", description="Runtime environment")


class DependencyStatus(BaseModel):
    status: str = Field(description="Operational status of the dependency (ok / degraded / unavailable / unconfigured)")
    message: Optional[str] = Field(default=None, description="Detailed diagnostic message")


class ReadyResponse(BaseModel):
    status: str = Field(description="Readiness status ('ready' or 'not_ready')")
    service: str = Field(default="SafeVision AI", description="Service name")
    version: str = Field(default="1.0.0", description="API version")
    ready: bool = Field(description="Boolean flag indicating if the backend can serve traffic")
    dependencies: Dict[str, Any] = Field(default_factory=dict, description="Status of backend dependencies")

