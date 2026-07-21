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
speaker = SpeechManager()
fusion = SceneFusion()
try:
    from camera.ai.scene_caption import SceneCaption
except Exception as e:
    print("Warning: could not import SceneCaption:")
    traceback.print_exc()
    SceneCaption = None

from camera.ai.caption_formatter import CaptionFormatter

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

while True:

    ret, frame = camera.read()

    if not ret:
        break

    detected_frame, detected_objects = detect(frame)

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
                caption_text = CaptionFormatter.improve(caption_text)
                print("\nScene Description:")
                detected_names = [item["name"] for item in detected_objects]
                final_scene = fusion.fuse(caption_text, detected_names)
                print("\n=================")
                print(final_scene)
                print("=================")
            except Exception as e:
                caption_text = None
                print(f"Warning: BLIP caption generation failed: {e}")

    if caption_text:
        detected_frame = draw_caption(detected_frame, caption_text)

    cv2.imshow("SafeVision AI", detected_frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()
