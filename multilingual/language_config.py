# multilingual/language_config.py
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field


class SupportedLanguage(str, Enum):
    ENGLISH = "en-IN"
    HINDI = "hi-IN"
    MARATHI = "mr-IN"


class LanguageMetadata(BaseModel):
    code: SupportedLanguage
    display_name: str
    native_name: str
    short_code: str
    bcp47: str


LANGUAGE_REGISTRY = {
    SupportedLanguage.ENGLISH: LanguageMetadata(
        code=SupportedLanguage.ENGLISH,
        display_name="English (India)",
        native_name="English",
        short_code="en",
        bcp47="en-IN"
    ),
    SupportedLanguage.HINDI: LanguageMetadata(
        code=SupportedLanguage.HINDI,
        display_name="Hindi",
        native_name="हिन्दी",
        short_code="hi",
        bcp47="hi-IN"
    ),
    SupportedLanguage.MARATHI: LanguageMetadata(
        code=SupportedLanguage.MARATHI,
        display_name="Marathi",
        native_name="मराठी",
        short_code="mr",
        bcp47="mr-IN"
    ),
}


def normalize_language(lang_input: Optional[str], default: SupportedLanguage = SupportedLanguage.ENGLISH) -> SupportedLanguage:
    """Normalize user or API language string into SupportedLanguage enum."""
    if not lang_input:
        return default

    clean = str(lang_input).strip().lower()

    if clean in ("en", "en-in", "en_in", "english", "eng"):
        return SupportedLanguage.ENGLISH
    if clean in ("hi", "hi-in", "hi_in", "hindi", "हिंदी", "हिन्दी"):
        return SupportedLanguage.HINDI
    if clean in ("mr", "mr-in", "mr_in", "marathi", "मराठी"):
        return SupportedLanguage.MARATHI

    return default


def get_supported_languages() -> List[LanguageMetadata]:
    """Return list of supported language metadata."""
    return list(LANGUAGE_REGISTRY.values())
