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

model = YOLO("yolov8n.pt")
direction_detector = DirectionDetector()


def detect(frame):
    """Run object detection on a frame and return annotated frame and detections.

    Returns (annotated_frame, detected_list). Each detected entry is a dict:
    {"name": str, "direction": str, "center_x": float, "frame_width": int}
    """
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

        # box.xyxy[0] is a tensor-like of (x1, y1, x2, y2)
        xyxy = box.xyxy[0]
        x1, y1, x2, y2 = [float(v) for v in xyxy]
        center_x = int(x1 + x2) / 2.0
        center_y = int(y1 + y2) / 2.0

        direction = direction_detector.get_direction(center_x, frame_width)

        detected.append({
            "name": name,
            "center_x": center_x,
            "center_y": center_y,
            "direction": direction,
            "center_x": float(center_x),
            "center_y": float(center_y),
            "frame_width": frame_width,
        })

    return annotated, detected