# backend/app/schemas/language.py
from typing import List
from pydantic import BaseModel, Field
from multilingual.language_config import SupportedLanguage, LanguageMetadata


class LanguageSetRequest(BaseModel):
    language: str = Field(description="Language code or alias, e.g. 'en-IN', 'hi-IN', 'mr-IN', 'hindi', 'marathi'")


class LanguageStatusResponse(BaseModel):
    current_language: SupportedLanguage
    display_name: str
    native_name: str
    supported_languages: List[LanguageMetadata]
