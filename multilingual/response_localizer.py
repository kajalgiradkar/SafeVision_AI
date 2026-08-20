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
    def localize_routes_found(cls, count: int, destination: str, lang: SupportedLanguage) -> str:
        return cls.localize("routes_found", lang, count=count, destination=destination)

    @classmethod
    def localize_route_summary(cls, route_id: int, summary: str, distance: str, score: int, lang: SupportedLanguage) -> str:
        return cls.localize("route_summary", lang, route_id=route_id, summary=summary, distance=distance, score=score)

    @classmethod
    def localize_route_recommended(cls, route_id: int, summary: str, score: int, lang: SupportedLanguage) -> str:
        return cls.localize("route_recommended", lang, route_id=route_id, summary=summary, score=score)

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
