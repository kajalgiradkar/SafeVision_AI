# backend/app/api/v1/endpoints/text_reader.py
import cv2
import numpy as np
from fastapi import APIRouter, File, UploadFile, HTTPException, Depends, Query
from starlette.concurrency import run_in_threadpool
from backend.app.schemas.text_reader import TextReaderResponse, NumberReaderResponse
from backend.app.services.text_reader_service import TextReaderService

router = APIRouter()

_text_reader_service = None


def get_text_reader_service() -> TextReaderService:
    global _text_reader_service
    if _text_reader_service is None:
        _text_reader_service = TextReaderService()
    return _text_reader_service


@router.post(
    "/text/read",
    response_model=TextReaderResponse,
    summary="Read Text Aloud (OCR)",
    description="Accepts an image frame, performs contrast normalization & OCR, extracts text blocks in reading order, and extracts numbers."
)
async def read_text(
    file: UploadFile = File(..., description="Camera image frame (JPEG, PNG, WebP)"),
    mode: str = Query("full_text", description="Reading mode: 'full_text' or 'numbers_only'"),
    lang: str = Query("en", description="Target language code (e.g. en, hi, mr)"),
    service: TextReaderService = Depends(get_text_reader_service)
) -> TextReaderResponse:
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload an image.")

    try:
        contents = await file.read()
        if not contents:
            raise HTTPException(status_code=400, detail="Empty image file received.")

        nparr = np.frombuffer(contents, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if frame is None or frame.size == 0:
            raise HTTPException(status_code=400, detail="Could not decode image. Corrupted or unsupported image format.")

        result = await run_in_threadpool(service.read_text, frame, mode, lang)
        return result

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Text reader processing failed: {str(exc)}"
        )


@router.post(
    "/text/read-numbers",
    response_model=NumberReaderResponse,
    summary="Read Numbers & Prices",
    description="Accepts an image frame, extracts and categorizes prices, phone numbers, decimals, and plain numbers with speech formatting."
)
async def read_numbers(
    file: UploadFile = File(..., description="Camera image frame (JPEG, PNG, WebP)"),
    lang: str = Query("en", description="Target language code (e.g. en, hi, mr)"),
    service: TextReaderService = Depends(get_text_reader_service)
) -> NumberReaderResponse:
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload an image.")

    try:
        contents = await file.read()
        if not contents:
            raise HTTPException(status_code=400, detail="Empty image file received.")

        nparr = np.frombuffer(contents, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if frame is None or frame.size == 0:
            raise HTTPException(status_code=400, detail="Could not decode image. Corrupted or unsupported image format.")

        result = await run_in_threadpool(service.read_numbers, frame, lang)
        return result

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Number reader processing failed: {str(exc)}"
        )
