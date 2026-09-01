from .memory_engine import MemoryEngine
from .hazard_engine import HazardEngine


class DecisionEngine:

    def __init__(self):
        self.memory = MemoryEngine()
        self.hazard = HazardEngine()

    def build_sentence(self, detected, ignore_memory=False, lang="en"):
        # Resolve target language
        try:
            from multilingual.language_config import SupportedLanguage, normalize_language
            from multilingual.response_localizer import ResponseLocalizer
            target_lang = normalize_language(lang)
        except Exception:
            target_lang = None
            ResponseLocalizer = None

        if not detected:
            if target_lang and ResponseLocalizer:
                return ResponseLocalizer.localize_path_clear(target_lang)
            return "Path ahead appears clear."

        # 1. Filter and score objects by urgency (Hazards and proximity first)
        distance_weights = {
            "very close": 4,
            "close": 3,
            "medium": 2,
            "far": 1,
            "unknown": 1
        }
        direction_weights = {
            "ahead": 3,
            "center": 3,
            "left": 2,
            "right": 2
        }

        scored_objects = []
        for obj in detected:
            name = obj.get("name", "object")
            conf = float(obj.get("confidence", 1.0))
            # Phase 19: Ignore detections below confidence threshold (0.50)
            if conf < 0.50:
                continue

            if not ignore_memory and not self.memory.should_speak(name):
                continue

            dist = obj.get("distance", "unknown")
            direction = obj.get("direction", "ahead")
            is_haz = self.hazard.is_hazard(name)
            box_area = float(obj.get("box_area", 0.0)) if obj.get("box_area") is not None else 0.0

            # Prioritize hazards, close proximity, larger bounding box area, and high confidence
            score = (
                (10 if is_haz else 0)
                + distance_weights.get(dist, 1) * 3
                + direction_weights.get(direction, 1)
                + min(box_area / 10000.0, 5.0)
                + (2.0 if conf >= 0.70 else 0.0)
            )
            scored_objects.append((score, is_haz, name, dist, direction, conf))

        if not scored_objects:
            if target_lang and ResponseLocalizer:
                return ResponseLocalizer.localize_path_clear(target_lang)
            return "Path ahead appears clear."

        # Sort by urgency descending
        scored_objects.sort(key=lambda x: x[0], reverse=True)

        # 2. Pick only top 2 most critical obstacles
        top_items = scored_objects[:2]

        sentences = []
        for _, is_haz, name, dist, direction, conf in top_items:
            is_medium_conf = (0.50 <= conf < 0.70)
            if target_lang and ResponseLocalizer and target_lang != SupportedLanguage.ENGLISH:
                if is_medium_conf:
                    if target_lang == SupportedLanguage.HINDI:
                        sentence = f"शायद सामने {name} है, {dist} {direction}"
                    elif target_lang == SupportedLanguage.MARATHI:
                        sentence = f"कदाचित {name} दिसत आहे, {dist} {direction}"
                    else:
                        sentence = ResponseLocalizer.localize_scene_alert(
                            obj=name, direction=direction, distance=dist, is_hazard=is_haz, lang=target_lang
                        )
                else:
                    sentence = ResponseLocalizer.localize_scene_alert(
                        obj=name,
                        direction=direction,
                        distance=dist,
                        is_hazard=is_haz,
                        lang=target_lang
                    )
            else:
                if is_medium_conf:
                    sentence = f"I may be seeing a {name}, {dist} on your {direction}"
                elif is_haz:
                    sentence = f"Warning! {name} is {dist} on your {direction}"
                else:
                    sentence = f"{name} is {dist} on your {direction}"

            sentences.append(sentence.rstrip(" .|।"))


            if ignore_memory:
                try:
                    self.memory.touch(name)
                except Exception:
                    pass

        if target_lang and target_lang.value == "hi":
            return "। ".join(sentences) + "।"
        elif target_lang and target_lang.value == "mr":
            return ". ".join(sentences) + "."
        return ". ".join(sentences) + "."
