# backend/app/api/v1/endpoints/scene.py
import cv2
import numpy as np
from fastapi import APIRouter, File, UploadFile, HTTPException, Depends, Query
from backend.app.schemas.scene import SceneAnalysisResponse
from backend.app.services.scene_service import SceneService

router = APIRouter()

# Singleton service instance
_scene_service = None


def get_scene_service() -> SceneService:
    global _scene_service
    if _scene_service is None:
        _scene_service = SceneService()
    return _scene_service


@router.post(
    "/scene/analyze",
    response_model=SceneAnalysisResponse,
    summary="Analyze Scene Frame",
    description="Accepts an image file from the camera stream, performs YOLOv8 detection, MiDaS depth estimation, BLIP captioning, and safety event extraction in the requested language."
)
async def analyze_scene(
    file: UploadFile = File(..., description="Camera image frame (JPEG, PNG, WebP)"),
    lang: str = Query("en", description="Target language code (e.g. en, hi, mr)"),
    service: SceneService = Depends(get_scene_service)
) -> SceneAnalysisResponse:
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

        from starlette.concurrency import run_in_threadpool
        result = await run_in_threadpool(service.analyze_frame, frame, lang)
        return result


    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Scene analysis failed due to model or processing error: {str(exc)}"
        )
