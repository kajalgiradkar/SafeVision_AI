# backend/app/schemas/currency.py
from typing import List, Optional
from pydantic import BaseModel, Field


class CurrencyRecognitionResponse(BaseModel):
    denomination: str = Field(..., description="Detected denomination label, e.g. '₹500 NOTE' or 'UNKNOWN'")
    value: int = Field(0, description="Numeric denomination value, e.g. 500, or 0 if unknown")
    currency_type: str = Field("UNKNOWN", description="'NOTE', 'COIN', or 'UNKNOWN'")
    currency_code: str = Field("INR", description="Three-letter currency code, e.g. INR")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score between 0.0 and 1.0")
    confidence_level: str = Field("LOW", description="'HIGH', 'MEDIUM', 'LOW', or 'UNCERTAIN'")
    recognized: bool = Field(False, description="True if denomination was recognized with confidence >= threshold")
    spoken_text: str = Field(..., description="Localized spoken announcement string in requested language")
    guidance: Optional[str] = Field(None, description="Actionable camera guidance, e.g. 'Hold camera steady' or 'Improve lighting'")
    color_detected: Optional[str] = Field(None, description="Dominant chromatic profile description")
    ocr_tokens: List[str] = Field(default_factory=list, description="Keywords and digits extracted from the currency frame")
    error: Optional[str] = Field(None, description="Error message if processing failed")
