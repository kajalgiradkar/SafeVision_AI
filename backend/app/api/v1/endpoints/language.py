# backend/app/api/v1/endpoints/language.py
from fastapi import APIRouter, HTTPException
from multilingual.language_config import (
    SupportedLanguage,
    LANGUAGE_REGISTRY,
    normalize_language,
    get_supported_languages,
)
from backend.app.schemas.language import LanguageSetRequest, LanguageStatusResponse

router = APIRouter()

# In-memory active system language preference
_active_language: SupportedLanguage = SupportedLanguage.ENGLISH


@router.get(
    "/language",
    response_model=LanguageStatusResponse,
    summary="Get Language Settings",
    description="Retrieve the active assistant language and all supported languages (English, Hindi, Marathi)."
)
async def get_language() -> LanguageStatusResponse:
    meta = LANGUAGE_REGISTRY[_active_language]
    return LanguageStatusResponse(
        current_language=_active_language,
        display_name=meta.display_name,
        native_name=meta.native_name,
        supported_languages=get_supported_languages()
    )


@router.post(
    "/language/set",
    response_model=LanguageStatusResponse,
    summary="Set Preferred Language",
    description="Update the assistant's spoken and recognition language (en-IN, hi-IN, mr-IN)."
)
async def set_language(request: LanguageSetRequest) -> LanguageStatusResponse:
    global _active_language
    norm_lang = normalize_language(request.language, default=None)
    if norm_lang is None:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported language '{request.language}'. Supported languages: en-IN (English), hi-IN (Hindi), mr-IN (Marathi)."
        )

    _active_language = norm_lang
    meta = LANGUAGE_REGISTRY[_active_language]
    return LanguageStatusResponse(
        current_language=_active_language,
        display_name=meta.display_name,
        native_name=meta.native_name,
        supported_languages=get_supported_languages()
    )
