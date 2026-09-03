from ultralytics import YOLO
import sys
from pathlib import Path

# Import DirectionDetector robustly so this module can be run as a script or as a package
try:
    from ..navigation.direction import DirectionDetector
except Exception:
    try:
        from camera.navigation.direction import DirectionDetector
    except Exception:
        project_root = Path(__file__).resolve().parents[2]
        if str(project_root) not in sys.path:
            sys.path.insert(0, str(project_root))
        from camera.navigation.direction import DirectionDetector

def _resolve_model_path() -> str:
    """Find yolov8n.pt in application root, current working directory, or container /app."""
    candidates = [
        Path(__file__).resolve().parents[2] / "yolov8n.pt",
        Path("/app") / "yolov8n.pt",
        Path.cwd() / "yolov8n.pt",
        Path(__file__).resolve().parents[1] / "yolov8n.pt"
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    return "yolov8n.pt"

_model = None

def get_yolo_model():
    global _model
    if _model is None:
        model_path = _resolve_model_path()
        _model = YOLO(model_path)
    return _model

direction_detector = DirectionDetector()


def detect(frame):
    """Run object detection on a frame and return annotated frame and detections.

    Returns (annotated_frame, detected_list). Each detected entry is a dict:
    {"name": str, "direction": str, "center_x": float, "frame_width": int}
    """
    model = get_yolo_model()
    results = model(frame)
    annotated = results[0].plot()

    detected = []
    names = results[0].names
    frame_width = int(frame.shape[1])

    for box in results[0].boxes:
        cls = int(box.cls)
        # names may be list or dict depending on model; handle both
        try:
            name = names[cls]
        except Exception:
            name = str(cls)

        conf = float(box.conf[0]) if hasattr(box, "conf") and len(box.conf) > 0 else 1.0
        # Phase 19: Ignore low-confidence detections below 0.50
        if conf < 0.50:
            continue

        # box.xyxy[0] is a tensor-like of (x1, y1, x2, y2)
        xyxy = box.xyxy[0]
        x1, y1, x2, y2 = [float(v) for v in xyxy]
        center_x = int(x1 + x2) / 2.0
        center_y = int(y1 + y2) / 2.0
        box_area = float(max(0.0, (x2 - x1)) * max(0.0, (y2 - y1)))

        direction = direction_detector.get_direction(center_x, frame_width)

        detected.append({
            "name": name,
            "center_x": center_x,
            "center_y": center_y,
            "direction": direction,
            "frame_width": frame_width,
            "confidence": conf,
            "confidence_level": "HIGH" if conf >= 0.70 else "MEDIUM",
            "box_area": box_area,
        })

    return annotated, detected