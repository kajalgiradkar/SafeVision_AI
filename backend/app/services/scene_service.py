# backend/app/services/scene_service.py
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from camera.ai.object_detector import detect
from camera.ai.depth_estimator import DepthEstimator
from camera.navigation.distance import DistanceEstimator
from camera.ai.hazard_engine import HazardEngine
from camera.ai.priority_engine import PriorityEngine
from camera.ai.decision_engine import DecisionEngine
from camera.ai.caption_formatter import CaptionFormatter
from camera.ai.scene_fusion import SceneFusion
from backend.app.schemas.scene import DetectedObject, SceneAnalysisResponse
from backend.app.schemas.safety_event import SafetyEvent


class SceneService:
    def __init__(self):
        self.depth_model = DepthEstimator()
        self.distance_engine = DistanceEstimator()
        self.hazard_engine = HazardEngine()
        self.priority_engine = PriorityEngine()
        self.decision_engine = DecisionEngine()
        self.caption_formatter = CaptionFormatter()
        self.fusion = SceneFusion()

        # Lazy / optional BLIP captioning
        try:
            from camera.ai.scene_caption import SceneCaption
            self.scene_caption = SceneCaption()
        except Exception as exc:
            print(f"[SceneService] Warning: Could not initialize SceneCaption: {exc}")
            self.scene_caption = None

    def analyze_frame(self, frame: np.ndarray, lang: str = "en") -> SceneAnalysisResponse:
        """Run complete Scene Understanding on a single image frame with multilingual support."""
        if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
            raise ValueError("Invalid image frame provided for analysis.")

        # 0. Pre-resize high-resolution frames to 640px max dimension for fast CPU inference
        import cv2
        import torch

        h, w = frame.shape[:2]
        max_dim = 640
        if max(h, w) > max_dim:
            scale = max_dim / float(max(h, w))
            new_w, new_h = int(w * scale), int(h * scale)
            proc_frame = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)
        else:
            proc_frame = frame

        try:
            from multilingual.language_config import SupportedLanguage, normalize_language
            from multilingual.response_localizer import ResponseLocalizer
            target_lang = normalize_language(lang)
        except Exception:
            target_lang = None
            ResponseLocalizer = None

        with torch.inference_mode():
            # 1. Depth map estimation
            depth_map = self.depth_model.estimate_depth(proc_frame)

            # 2. Object detection
            _, detected_raw = detect(proc_frame)

            # 3. Associate distance labels with detected objects
            detected_objects: list[DetectedObject] = []
            raw_objects_for_decision = []

            for obj in detected_raw:
                x = int(obj.get("center_x", 0))
                y = int(obj.get("center_y", 0))
                name = obj.get("name", "object")
                direction = obj.get("direction", "ahead")
                confidence = float(obj.get("confidence", 1.0))
                confidence_level = str(obj.get("confidence_level", "HIGH"))
                box_area = float(obj.get("box_area", 0.0)) if obj.get("box_area") is not None else None

                if 0 <= y < depth_map.shape[0] and 0 <= x < depth_map.shape[1]:
                    depth = depth_map[y][x]
                    distance = self.distance_engine.get_distance_label(depth)
                else:
                    distance = "unknown"

                is_hazard = self.hazard_engine.is_hazard(name)

                detected_objects.append(
                    DetectedObject(
                        name=name,
                        direction=direction,
                        distance=distance,
                        hazard=is_hazard,
                        center_x=float(x),
                        center_y=float(y),
                        confidence=confidence,
                        confidence_level=confidence_level,
                        box_area=box_area
                    )
                )

                raw_objects_for_decision.append({
                    "name": name,
                    "direction": direction,
                    "distance": distance,
                    "confidence": confidence,
                    "confidence_level": confidence_level,
                    "box_area": box_area
                })


            # 4. Filter & extract concise safety events (prioritize hazards and close obstacles)
            safety_events: list[SafetyEvent] = []
            for obj_dict in raw_objects_for_decision:
                name = obj_dict["name"]
                direction = obj_dict["direction"]
                distance = obj_dict["distance"]
                is_hazard = self.hazard_engine.is_hazard(name)

                if is_hazard:
                    if target_lang and ResponseLocalizer and target_lang.value != "en":
                        msg = ResponseLocalizer.localize_scene_alert(name, direction, distance, True, target_lang)
                    else:
                        msg = f"Warning! {name} is {distance} on your {direction}"
                    safety_events.append(
                        SafetyEvent(
                            type="hazard",
                            object=name,
                            direction=direction,
                            distance=distance,
                            priority="high",
                            message=msg
                        )
                    )
                elif distance in ("very close", "close"):
                    if target_lang and ResponseLocalizer and target_lang.value != "en":
                        msg = ResponseLocalizer.localize_scene_alert(name, direction, distance, False, target_lang)
                    else:
                        msg = f"{name} is {distance} on your {direction}"
                    safety_events.append(
                        SafetyEvent(
                            type="warning",
                            object=name,
                            direction=direction,
                            distance=distance,
                            priority="medium",
                            message=msg
                        )
                    )

            # 5. Concise warnings generation via DecisionEngine (top 2 obstacles only, localized)
            warnings = []
            decision_sentence = self.decision_engine.build_sentence(raw_objects_for_decision, ignore_memory=True, lang=lang)
            if decision_sentence:
                delims = [". ", "। "]
                sep = "। " if (target_lang and target_lang.value == "hi") else ". "
                warnings = [s.strip() for s in decision_sentence.split(sep) if s.strip()]
                if not warnings:
                    warnings = [decision_sentence.strip()]

            # 6. Scene caption generation via optimized BLIP
            if self.scene_caption is not None:
                try:
                    raw_caption = self.scene_caption.describe(proc_frame)
                    caption_text = self.caption_formatter.format(raw_caption)
                except Exception as e:
                    print(f"[SceneService] BLIP caption generation failed: {e}")
                    caption_text = "Unable to generate detailed caption."
            else:
                caption_text = "Scene captioning model unavailable."

            # 7. Scene fusion
            detected_names = [obj.name for obj in detected_objects]
            final_description = self.fusion.fuse(caption_text, detected_names)

        return SceneAnalysisResponse(
            caption=caption_text,
            objects=detected_objects,
            warnings=warnings,
            safety_events=safety_events,
            final_description=final_description
        )

