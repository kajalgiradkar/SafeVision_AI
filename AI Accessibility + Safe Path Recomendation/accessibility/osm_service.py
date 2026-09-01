import requests
import time


class OSMService:

    OVERPASS_URLS = [
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter"
    ]
    _cache = {}
    CACHE_TTL_SECONDS = 43200.0  # 12 hours

    def find_nearby_features(
        self,
        latitude,
        longitude,
        radius=150,
        max_retries=1,
        timeout=(1.5, 2.5)
    ):
        # Round coordinates to ~100m for spatial caching
        cache_key = (round(float(latitude), 3), round(float(longitude), 3), radius)
        now = time.time()
        if cache_key in self._cache:
            cached_data, cached_time = self._cache[cache_key]
            if now - cached_time < self.CACHE_TTL_SECONDS:
                return cached_data

        query = f"""
        [out:json][timeout:{timeout}];

        (
            way["highway"~"footway|path|pedestrian|steps|sidewalk|residential|living_street|primary|secondary|tertiary|trunk"](around:{radius},{latitude},{longitude});
            way["footway"="sidewalk"](around:{radius},{latitude},{longitude});
            way["sidewalk"~"both|left|right|yes"](around:{radius},{latitude},{longitude});
            node["highway"="crossing"](around:{radius},{latitude},{longitude});
            node["crossing"](around:{radius},{latitude},{longitude});
            way["highway"="construction"](around:{radius},{latitude},{longitude});
            way["construction"](around:{radius},{latitude},{longitude});
            way["waterway"~"drain|ditch"](around:{radius},{latitude},{longitude});
            node["barrier"~"ditch|bollard|cycle_barrier"](around:{radius},{latitude},{longitude});
        );

        out center tags;
        """

        headers = {
            "User-Agent": "SafeVisionAI/1.0 (+https://github.com/kajalgiradkar)"
        }

        for server_idx, url in enumerate(self.OVERPASS_URLS):
            for attempt in range(max_retries):
                try:
                    response = requests.post(
                        url,
                        data=query,
                        headers=headers,
                        timeout=timeout
                    )

                    if response.ok:
                        try:
                            parsed_json = response.json()
                            self._cache[cache_key] = (parsed_json, now)
                            return parsed_json
                        except ValueError:
                            return None

                    # Handle retryable errors (5xx including 504 Gateway Timeout, 429)
                    if response.status_code in (429, 500, 502, 503, 504):
                        wait_time = min(1.0, 0.5 * (2 ** attempt))  # Bounded backoff
                        if attempt < max_retries - 1:
                            time.sleep(wait_time)
                        continue

                    # Non-retryable error
                    return None

                except requests.RequestException:
                    wait_time = min(1.0, 0.5 * (2 ** attempt))
                    if attempt < max_retries - 1:
                        time.sleep(wait_time)
                    continue

        # If all servers fail or timeout, return None for graceful fallback handling
        return None


if __name__ == "__main__":
    # Demo / simple CLI usage for local testing
    osm = OSMService()
    latitude = 21.1458
    longitude = 79.0882

    data = osm.find_nearby_features(latitude, longitude)
    elements = data.get("elements", []) if data else []
    count = len(elements)

    print("\nOSM Data Retrieved Successfully")
    print("Number of features:", count)

    if count == 0:
        pass
    else:
        import json
        for element in elements:
            typ = element.get("type")
            eid = element.get("id")
            tags = element.get("tags", {})
            tags_str = json.dumps(tags, ensure_ascii=False)
            print(f"{typ} {eid} {tags_str}")