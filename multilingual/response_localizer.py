# multilingual/response_localizer.py
from typing import Optional
from multilingual.language_config import SupportedLanguage
from multilingual.translations import (
    TRANSLATIONS,
    DIRECTIONS,
    DISTANCES,
    OBJECT_NAMES,
)


class ResponseLocalizer:
    @classmethod
    def get_template(cls, key: str, lang: SupportedLanguage) -> str:
        """Fetch template string for key and language with fallback to English."""
        section = TRANSLATIONS.get(key, {})
        if lang in section:
            return section[lang]
        if SupportedLanguage.ENGLISH in section:
            return section[SupportedLanguage.ENGLISH]
        return ""

    @classmethod
    def localize(cls, key: str, lang: SupportedLanguage, **kwargs) -> str:
        """Format localized template with dynamic kwargs."""
        template = cls.get_template(key, lang)
        if not template:
            return ""
        try:
            return template.format(**kwargs)
        except Exception:
            return template

    @classmethod
    def localize_direction(cls, direction: str, lang: SupportedLanguage) -> str:
        d = direction.lower().strip()
        return DIRECTIONS.get(d, {}).get(lang, direction)

    @classmethod
    def localize_distance(cls, distance: str, lang: SupportedLanguage) -> str:
        dist = distance.lower().strip()
        return DISTANCES.get(dist, {}).get(lang, distance)

    @classmethod
    def localize_object_name(cls, name: str, lang: SupportedLanguage) -> str:
        obj = name.lower().strip()
        return OBJECT_NAMES.get(obj, {}).get(lang, name)

    @classmethod
    def localize_hazard(cls, obj: str, direction: str, distance: str, lang: SupportedLanguage) -> str:
        """Create fully localized hazard warning statement."""
        loc_obj = cls.localize_object_name(obj, lang)
        loc_dir = cls.localize_direction(direction, lang)
        loc_dist = cls.localize_distance(distance, lang)

        return cls.localize(
            "hazard_warning",
            lang,
            object=loc_obj,
            direction=loc_dir,
            distance=loc_dist
        )

    @classmethod
    def localize_scene_alert(cls, obj: str, direction: str, distance: str, is_hazard: bool, lang: SupportedLanguage) -> str:
        """Create concise, natural localized obstacle or hazard alert."""
        loc_obj = cls.localize_object_name(obj, lang)
        loc_dir = cls.localize_direction(direction, lang)
        loc_dist = cls.localize_distance(distance, lang)

        key = "scene_hazard_alert" if is_hazard else "scene_obstacle_alert"
        res = cls.localize(
            key,
            lang,
            object=loc_obj,
            direction=loc_dir,
            distance=loc_dist
        ).strip()
        # Clean up any duplicate spaces from empty distance
        import re
        return re.sub(r"\s{2,}", " ", res).strip()

    @classmethod
    def localize_path_clear(cls, lang: SupportedLanguage) -> str:
        return cls.localize("scene_path_clear", lang)


    @classmethod
    def localize_routes_found(cls, count: int, destination: str, lang: SupportedLanguage) -> str:
        return cls.localize("routes_found", lang, count=count, destination=destination)

    @classmethod
    def localize_route_summary(cls, route_id: int, summary: str, distance: str, score: int, lang: SupportedLanguage) -> str:
        return cls.localize("route_summary", lang, route_id=route_id, summary=summary, distance=distance, score=score)

    @classmethod
    def localize_route_recommended(cls, route_id: int, summary: str, score: int, lang: SupportedLanguage) -> str:
        return cls.localize("route_recommended", lang, route_id=route_id, summary=summary, score=score)

    @classmethod
    def clean_navigation_instruction(cls, instruction: str) -> str:
        """
        Defensively clean and format navigation instructions for crystal-clear TTS voice output.
        - Unescapes HTML entities (&amp;, &quot;, &#39;, &lt;, &gt;, &nbsp;, etc.)
        - Completely strips all HTML tags (<b>, </b>, <div>, <br>, <span>, <p>, etc.)
        - Strips clutter (Pass by..., Destination will be on..., at the traffic signal)
        - Simplifies multi-slash delimited road name strings
        - Deduplicates repeated consecutive words ("turn turn", "the the")
        - Normalizes spacing and punctuation
        """
        if not instruction or not isinstance(instruction, str):
            return str(instruction) if instruction is not None else ""
        import html
        import re

        text = instruction

        # 1. Unescape HTML entities
        text = html.unescape(text)

        # 2. Convert line break / block boundary tags to space
        text = re.sub(r'<\s*(br|div|p|li)[^>]*>', ' ', text, flags=re.IGNORECASE)

        # 3. Strip all remaining HTML tags
        text = re.sub(r'<[^>]+>', '', text)

        # 4. Remove clutter phrases
        text = re.sub(r"Pass by\s+[^,\.]*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"Destination will be on the (right|left)", "", text, flags=re.IGNORECASE)
        text = re.sub(r"Destination will be on (right|left)", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s+at the traffic signal", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s+at the roundabout", "", text, flags=re.IGNORECASE)

        # 5. Simplify slash delimited road names: "Ganesh Tekdi Rd/Railway Station Rd/Tekdi Rd" -> "Ganesh Tekdi Rd"
        parts = [p.strip() for p in text.split("/") if p.strip()]
        if len(parts) > 1:
            text = parts[0]

        # 6. Deduplicate repeated consecutive identical words (e.g. "turn turn", "the the", "road road")
        text = re.sub(r"\b(\w+)(?:\s+\1\b)+", r"\1", text, flags=re.IGNORECASE)

        # 7. Clean extra spaces and punctuation
        text = re.sub(r"\s{2,}", " ", text).strip()
        text = re.sub(r"\s+([,\.])", r"\1", text)
        text = re.sub(r"([,\.]){2,}", r"\1", text)
        text = text.strip(" ,.-")
        return text

    @classmethod
    def translate_maneuver(cls, instruction: str, lang: SupportedLanguage) -> str:
        """
        Convert English maneuver instructions into natural, concise Hindi or Marathi directives,
        preserving road names if present.
        """
        if not instruction or lang == SupportedLanguage.ENGLISH:
            return instruction

        inst_clean = cls.clean_navigation_instruction(instruction).rstrip(" .|।")
        inst_lower = inst_clean.lower()

        # Turn right / Turn left
        if "turn right" in inst_lower:
            if "onto" in inst_lower:
                road = inst_clean.split("onto", 1)[1].strip()
                if lang == SupportedLanguage.HINDI:
                    return f"{road} पर दाएँ मुड़ें"
                elif lang == SupportedLanguage.MARATHI:
                    return f"{road} वर उजवीकडे वळा"
            return "दाएँ मुड़ें" if lang == SupportedLanguage.HINDI else "उजवीकडे वळा"

        if "turn left" in inst_lower:
            if "onto" in inst_lower:
                road = inst_clean.split("onto", 1)[1].strip()
                if lang == SupportedLanguage.HINDI:
                    return f"{road} पर बाएँ मुड़ें"
                elif lang == SupportedLanguage.MARATHI:
                    return f"{road} वर डावीकडे वळा"
            return "बाएँ मुड़ें" if lang == SupportedLanguage.HINDI else "डावीकडे वळा"

        if "continue straight" in inst_lower or "keep straight" in inst_lower:
            return "सीधे चलते रहें" if lang == SupportedLanguage.HINDI else "सरळ पुढे चालत रहा"

        if "head north" in inst_lower or "head south" in inst_lower or "head east" in inst_lower or "head west" in inst_lower:
            return "आगे बढ़ें" if lang == SupportedLanguage.HINDI else "पुढे चला"

        return inst_clean

    @classmethod
    def localize_navigation_started(cls, destination: str, lang: SupportedLanguage) -> str:
        clean_dest = destination.split(",")[0].strip() if destination else "Destination"
        return cls.localize("navigation_started", lang, destination=clean_dest)

    @classmethod
    def localize_navigation_approach(cls, distance: int, instruction: str, lang: SupportedLanguage) -> str:
        clean_inst = cls.clean_navigation_instruction(instruction).rstrip(" .|।")
        if lang in (SupportedLanguage.HINDI, SupportedLanguage.MARATHI):
            translated = cls.translate_maneuver(clean_inst, lang)
            return cls.localize("navigation_approach", lang, distance=distance, instruction=translated)

        if lang == SupportedLanguage.ENGLISH and clean_inst:
            words = clean_inst.split(" ", 1)
            first_w = words[0]
            if first_w.lower() in ("turn", "head", "continue", "keep", "take", "walk", "make", "cross"):
                clean_inst = first_w.lower() + (" " + words[1] if len(words) > 1 else "")
        return cls.localize("navigation_approach", lang, distance=distance, instruction=clean_inst)

    @classmethod
    def localize_navigation_turn_now(cls, instruction: str, lang: SupportedLanguage) -> str:
        clean_inst = cls.clean_navigation_instruction(instruction).rstrip(" .|।")
        if lang in (SupportedLanguage.HINDI, SupportedLanguage.MARATHI):
            translated = cls.translate_maneuver(clean_inst, lang)
            return cls.localize("navigation_turn_now", lang, instruction=translated)
        return cls.localize("navigation_turn_now", lang, instruction=clean_inst)

    @classmethod
    def localize_navigation_turn_now_simple(cls, direction: str, lang: SupportedLanguage) -> str:
        loc_dir = cls.localize_direction(direction, lang)
        return cls.localize("navigation_turn_now_simple", lang, direction=loc_dir)

    @classmethod
    def localize_navigation_continue(cls, distance: int, lang: SupportedLanguage) -> str:
        return cls.localize("navigation_continue_straight", lang, distance=distance)

    @classmethod
    def localize_navigation_arrived(cls, destination: str, lang: SupportedLanguage) -> str:
        clean_dest = destination.split(",")[0].strip() if destination else "Destination"
        return cls.localize("navigation_arrived", lang, destination=clean_dest)

    @classmethod
    def localize_navigation_distance_to_dest(cls, destination: str, distance: str, lang: SupportedLanguage) -> str:
        clean_dest = destination.split(",")[0].strip() if destination else "Destination"
        return cls.localize("navigation_distance_to_dest", lang, destination=clean_dest, distance=distance)

    @classmethod
    def localize_navigation_off_route(cls, lang: SupportedLanguage) -> str:
        return cls.localize("navigation_off_route", lang)

    @classmethod
    def localize_navigation_rerouting(cls, destination: str, lang: SupportedLanguage) -> str:
        clean_dest = destination.split(",")[0].strip() if destination else "Destination"
        return cls.localize("navigation_rerouting", lang, destination=clean_dest)

    @classmethod
    def localize_navigation_reroute_unavailable(cls, lang: SupportedLanguage) -> str:
        return cls.localize("navigation_reroute_unavailable", lang)

    @classmethod
    def localize_navigation_gps_lost(cls, lang: SupportedLanguage) -> str:
        return cls.localize("navigation_gps_lost", lang)

    @classmethod
    def localize_navigation_gps_stale(cls, lang: SupportedLanguage) -> str:
        return cls.localize("navigation_gps_stale", lang)

    @classmethod
    def localize_navigation_progress(cls, destination: str, instruction: str, distance: str, lang: SupportedLanguage) -> str:
        clean_dest = destination.split(",")[0].strip() if destination else "Destination"
        clean_inst = cls.clean_navigation_instruction(instruction)
        return cls.localize("navigation_progress_query", lang, destination=clean_dest, instruction=clean_inst, distance=distance)

    @classmethod
    def localize_location(cls, address: Optional[str], lang: SupportedLanguage, provider: Optional[str] = None) -> str:
        if not address:
            return cls.localize("location_unavailable", lang)
        if provider == "REAL_GPS":
            return cls.localize("location_real_gps", lang, location=address)
        elif provider == "IP_GEOLOCATION":
            return cls.localize("location_ip_geolocation", lang, location=address)
        elif provider == "MOCK_GPS":
            return cls.localize("location_mock_gps", lang, location=address)
        return cls.localize("location_response", lang, location=address)

