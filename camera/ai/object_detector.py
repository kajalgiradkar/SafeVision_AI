import ultralytics

model = ultralytics.YOLO("yolov8n.pt")


def detect(frame):
    results = model(frame)
    result = results[0]
    annotated_frame = result.plot()
    detected_objects = []

    if result.boxes is not None:
        frame_width = frame.shape[1]
        for box in result.boxes:
            class_id = int(box.cls[0].item())
            x1, _, x2, _ = box.xyxy[0].tolist()
            detected_objects.append(
                {
                    "name": str(result.names[class_id]),
                    "center_x": (x1 + x2) / 2,
                    "frame_width": frame_width,
                }
            )

    return annotated_frame, detected_objects
