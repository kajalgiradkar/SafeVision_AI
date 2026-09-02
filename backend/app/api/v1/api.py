# backend/app/api/v1/api.py
from fastapi import APIRouter
from backend.app.api.v1.endpoints import (
    health,
    scene,
    accessibility,
    navigation,
    emergency,
    language,
    location,
    user,
    currency,
    text_reader,
)

api_router = APIRouter()

api_router.include_router(health.router, tags=["Health"])
api_router.include_router(user.router, tags=["User Account"])
api_router.include_router(location.router, tags=["Location"])
api_router.include_router(scene.router, tags=["Scene Understanding"])
api_router.include_router(currency.router, tags=["Currency Recognition"])
api_router.include_router(text_reader.router, tags=["Text & Number Reader"])
api_router.include_router(accessibility.router, tags=["Accessibility"])
api_router.include_router(navigation.router, tags=["Navigation"])
api_router.include_router(emergency.router, tags=["Emergency SOS"])
api_router.include_router(language.router, tags=["Language"])

