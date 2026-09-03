# backend/app/api/v1/endpoints/currency.py
import cv2
import numpy as np
from fastapi import APIRouter, File, UploadFile, HTTPException, Depends, Query
from starlette.concurrency import run_in_threadpool
from backend.app.schemas.currency import CurrencyRecognitionResponse
from backend.app.services.currency_service import CurrencyService
from backend.app.services.scene_service import decode_image_with_exif

router = APIRouter()

_currency_service = None


def get_currency_service() -> CurrencyService:
    global _currency_service
    if _currency_service is None:
        _currency_service = CurrencyService()
    return _currency_service


@router.post(
    "/currency/recognize",
    response_model=CurrencyRecognitionResponse,
    summary="Recognize Currency & Coins",
    description="Accepts an image frame, assesses lighting/blur, evaluates chromatic profile & OCR tokens, and returns the recognized Indian Rupee denomination with confidence. Strictly avoids false guessing."
)
async def recognize_currency(
    file: UploadFile = File(..., description="Camera image frame (JPEG, PNG, WebP)"),
    lang: str = Query("en", description="Target language code (e.g. en, hi, mr)"),
    service: CurrencyService = Depends(get_currency_service)
) -> CurrencyRecognitionResponse:
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload an image.")

    try:
        contents = await file.read()
        if not contents:
            raise HTTPException(status_code=400, detail="Empty image file received.")

        frame = decode_image_with_exif(contents)

        if frame is None or frame.size == 0:
            raise HTTPException(status_code=400, detail="Could not decode image. Corrupted or unsupported image format.")

        result = await run_in_threadpool(service.recognize_currency, frame, lang)
        return result

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Currency recognition failed due to processing error: {str(exc)}"
        )
