# backend/app/schemas/text_reader.py
from typing import List, Optional
from pydantic import BaseModel, Field


class TextBlock(BaseModel):
    text: str
    confidence: float = Field(1.0, ge=0.0, le=1.0)
    bounding_box: Optional[List[int]] = Field(None, description="[x, y, w, h] pixel bounding box if available")


class ExtractedNumber(BaseModel):
    raw: str = Field(..., description="Raw string token as seen in OCR, e.g. '₹500'")
    normalized: str = Field(..., description="Normalized ASCII digits, e.g. '500'")
    category: str = Field("PLAIN_NUMBER", description="'PRICE', 'PHONE_NUMBER', 'DECIMAL', 'DATE', or 'PLAIN_NUMBER'")
    spoken_text: str = Field(..., description="Spoken pronunciation for the number, e.g. '500 rupees'")


class TextReaderResponse(BaseModel):
    text: str = Field("", description="Full extracted text in reading order")
    confidence: float = Field(0.0, ge=0.0, le=1.0, description="Overall OCR confidence score")
    reading_mode: str = Field("FULL_TEXT", description="'FULL_TEXT' or 'NUMBERS_ONLY'")
    blocks: List[TextBlock] = Field(default_factory=list, description="Individual extracted text blocks")
    numbers: List[ExtractedNumber] = Field(default_factory=list, description="Extracted and classified numbers")
    spoken_text: str = Field(..., description="Audio-ready spoken synthesis text")
    language: str = Field("en", description="Target language code (en, hi, mr)")
    has_text: bool = Field(False, description="True if readable text was found")
    guidance: Optional[str] = Field(None, description="Actionable camera framing guidance if needed")
    error: Optional[str] = Field(None, description="Error message if OCR failed")


class NumberReaderResponse(BaseModel):
    numbers: List[ExtractedNumber] = Field(default_factory=list, description="List of detected numbers with categories")
    total_count: int = Field(0, description="Total count of recognized numbers")
    spoken_text: str = Field(..., description="Spoken pronunciation of all extracted numbers")
    raw_text: str = Field("", description="Raw OCR text from which numbers were extracted")
    has_numbers: bool = Field(False, description="True if at least one number was found")
    guidance: Optional[str] = Field(None, description="Actionable camera guidance")
    error: Optional[str] = Field(None, description="Error message if processing failed")
