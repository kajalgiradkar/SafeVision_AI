import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cv2
import textwrap
import traceback
import camera.webcam
from camera.webcam import open_camera
from camera.ai.object_detector import detect
from camera.ai.scene_fusion import SceneFusion
from speech.speech_manager import SpeechManager
from camera.ai.depth_estimator import DepthEstimator
from camera.navigation.distance  import DistanceEstimator 
depth_model = DepthEstimator()
distance_engine = DistanceEstimator()
distance_model = DistanceEstimator()
speaker = SpeechManager()
fusion = SceneFusion()
try:
    from camera.ai.scene_caption import SceneCaption
except Exception as e:
    print("Warning: could not import SceneCaption:")
    traceback.print_exc()
    SceneCaption = None

from camera.ai.caption_formatter import CaptionFormatter

def draw_caption(frame, caption):
    lines = textwrap.wrap(caption, width=40)
    y = 30
    for line in lines:
        cv2.putText(
            frame,
            line,
            (10, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 255),
            2,
            cv2.LINE_AA,
        )
        y += 30
    return frame
def main():
    camera = open_camera()
    if camera is None:
        raise SystemExit("Error: Camera initialization failed.")

    scene = None
    if SceneCaption is not None:
        try:
            scene = SceneCaption()
        except Exception as e:
            print(f"Warning: could not initialize SceneCaption: {e}")
            scene = None

    frame_count = 0
    caption_text = None
    last_detected = set()

    while True:
        ret, frame = camera.read()
        if not ret:
            break

        depth_map = depth_model.estimate_depth(frame)
        detected_frame, detected_objects = detect(frame)

        # Add distance labels from the depth map to each detected object
        for obj in detected_objects:
            x = int(obj.get("center_x", 0))
            y = int(obj.get("center_y", 0))

            if 0 <= y < depth_map.shape[0] and 0 <= x < depth_map.shape[1]:
                depth = depth_map[y][x]
                obj["distance"] = distance_engine.get_distance_label(depth)
            else:
                obj["distance"] = "unknown"

        # Build a set of (name, direction) pairs to detect scene changes
        current_detected = set()
        for obj in detected_objects:
            name = obj.get("name")
            direction = obj.get("direction", "ahead")
            current_detected.add((name, direction))

        # If the detected set changed, announce immediately
        if current_detected and current_detected != last_detected:
            speaker.describe_objects(detected_objects)
            last_detected = current_detected

        frame_count += 1

        # Generate caption every 120 frames
        if frame_count % 120 == 0:
            speaker.describe_objects(detected_objects)
            if scene is None:
                caption_text = None
                print("SceneCaption not available; skipping caption generation.")
            else:
                try:
                    caption_text = scene.describe(frame)
                    caption_text = CaptionFormatter.format(caption_text)
                    print("\nScene Description:")
                    detected_names = [item["name"] for item in detected_objects]
                    final_scene = fusion.fuse(caption_text, detected_names)
                    print("\n=================")
                    print(final_scene)
                    print("=================")
                except Exception as e:
                    caption_text = None
                    import traceback
                    print(f"Warning: Florence-2 caption generation failed: {e}")
                    traceback.print_exc()

        if caption_text:
            detected_frame = draw_caption(detected_frame, caption_text)

        cv2.imshow("SafeVision AI", detected_frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    camera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
