# backend/app/main.py
import sys
import time
import uuid
import logging
from pathlib import Path
from contextlib import asynccontextmanager

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app.core.config import settings
from backend.app.api.v1.api import api_router

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
PORTAL_FILE = TEMPLATES_DIR / "portal.html"

# Configure structured logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("safevision.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.PROJECT_NAME} v{settings.VERSION} in {settings.ENVIRONMENT} mode...")
    try:
        import torch
        # Constrain PyTorch CPU threads to avoid starving FastAPI workers in cloud containers
        torch.set_num_threads(min(2, max(1, torch.get_num_threads())))
        logger.info(f"PyTorch CPU threads constrained to {torch.get_num_threads()} for cloud container efficiency.")
    except Exception as exc:
        logger.debug(f"PyTorch thread configuration skipped: {exc}")
    yield
    logger.info(f"Shutting down {settings.PROJECT_NAME} gracefully...")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="SafeVision AI Unified REST API — Real-time Scene Understanding, Accessibility Scoring, and Safe Path Navigation.",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Configure CORS for local development and mobile clients
is_wildcard = "*" in settings.ALLOWED_ORIGINS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=not is_wildcard,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Structured Request Logging Middleware
@app.middleware("http")
async def log_requests_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    start_time = time.perf_counter()
    
    response = None
    try:
        response = await call_next(request)
        process_time_ms = (time.perf_counter() - start_time) * 1000.0
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = f"{process_time_ms:.2f}ms"
        
        logger.info(
            f"[{request_id[:8]}] {request.method} {request.url.path} -> {response.status_code} ({process_time_ms:.1f}ms)"
        )
        return response
    except StarletteHTTPException as exc:
        process_time_ms = (time.perf_counter() - start_time) * 1000.0
        logger.warning(
            f"[{request_id[:8]}] {request.method} {request.url.path} -> HTTP {exc.status_code} ({process_time_ms:.1f}ms): {exc.detail}"
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.__class__.__name__,
                "detail": exc.detail,
                "status_code": exc.status_code
            },
            headers={"X-Request-ID": request_id}
        )
    except Exception as exc:
        process_time_ms = (time.perf_counter() - start_time) * 1000.0
        logger.error(
            f"[{request_id[:8]}] {request.method} {request.url.path} -> EXCEPTION ({process_time_ms:.1f}ms): {str(exc)}",
            exc_info=True
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "InternalServerError",
                "detail": "An unexpected server error occurred.",
                "request_id": request_id
            },
            headers={"X-Request-ID": request_id}
        )


# Global Exception Handlers
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.__class__.__name__,
            "detail": exc.detail,
            "status_code": exc.status_code
        }
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "ValidationError",
            "detail": jsonable_encoder(exc.errors()),
            "status_code": status.HTTP_422_UNPROCESSABLE_ENTITY
        }
    )


# Canonical API v1 route prefix (/api/v1/...)
app.include_router(api_router, prefix=settings.API_V1_STR)

# Backward-compatibility alias (/api/...)
if settings.API_V1_STR != "/api":
    app.include_router(api_router, prefix="/api")


@app.get("/", tags=["Root"])
def root(request: Request):
    accept_header = request.headers.get("accept", "")
    if "text/html" in accept_header and PORTAL_FILE.exists():
        return HTMLResponse(content=PORTAL_FILE.read_text(encoding="utf-8"))
    return {
        "name": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "docs": "/docs",
        "portal": "/app",
        "health": f"{settings.API_V1_STR}/health",
        "ready": f"{settings.API_V1_STR}/ready"
    }


@app.get("/app", tags=["Root"], response_class=HTMLResponse)
def web_portal():
    """Interactive Accessible Web Testing Console for teammates and mobile browsers."""
    if PORTAL_FILE.exists():
        return HTMLResponse(content=PORTAL_FILE.read_text(encoding="utf-8"))
    return HTMLResponse("<h2>SafeVision AI Web Portal template not found.</h2>", status_code=404)


@app.get("/health", tags=["Root"], include_in_schema=False)
def root_health():
    """Root health check endpoint for cloud load balancers and container probes."""
    return {"status": "ok", "service": settings.PROJECT_NAME, "version": settings.VERSION}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=False)

