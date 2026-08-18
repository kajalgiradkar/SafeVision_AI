import requests
import time


class OSMService:

    OVERPASS_URLS = [
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter"
    ]

    def find_nearby_features(
        self,
        latitude,
        longitude,
        radius=100,
        max_retries=3
    ):

        query = f"""
        [out:json];

        (
            way["highway"="footway"](around:{radius},{latitude},{longitude});
            way["highway"="path"](around:{radius},{latitude},{longitude});
            way["footway"="sidewalk"](around:{radius},{latitude},{longitude});

            node["highway"="crossing"](around:{radius},{latitude},{longitude});
        );

        out center tags;
        """

        headers = {
            "User-Agent": "SafeVisionAI/1.0 (+https://github.com/kajalgiradkar)"
        }

        for server_idx, url in enumerate(self.OVERPASS_URLS):
            for attempt in range(max_retries):
                try:
                    print(f"[Attempt {attempt + 1}/{max_retries}] Querying {url}...", end=" ")
                    
                    response = requests.post(
                        url,
                        data=query,
                        headers=headers,
                        timeout=30
                    )

                    if response.ok:
                        print("Success!")
                        try:
                            return response.json()
                        except ValueError as err:
                            print(f"Failed to decode JSON: {err}")
                            return None
                    
                    # Handle retryable errors (5xx, 429)
                    if response.status_code in (429, 500, 502, 503, 504):
                        wait_time = (2 ** attempt)  # Exponential backoff: 1, 2, 4 seconds
                        print(f"HTTP {response.status_code} - retrying in {wait_time}s...")
                        if attempt < max_retries - 1:
                            time.sleep(wait_time)
                        continue
                    
                    # Handle non-retryable errors
                    print(f"Failed: HTTP {response.status_code}")
                    print("Response:", response.text[:500])
                    return None

                except requests.RequestException as error:
                    wait_time = (2 ** attempt)
                    print(f"Request failed: {error} - retrying in {wait_time}s...")
                    if attempt < max_retries - 1:
                        time.sleep(wait_time)
                    continue

            # Try next server after all retries exhausted for this one
            if server_idx < len(self.OVERPASS_URLS) - 1:
                print(f"Server {url} failed, trying alternate server...")
        
        print("All servers exhausted - returning None")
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
        # No further output when there are no features
        pass
    else:
        import json

        # Print all features (or change to elements[:N] to limit)
        for element in elements:
            typ = element.get("type")
            eid = element.get("id")
            tags = element.get("tags", {})

            # Show full tags as a compact JSON string
            tags_str = json.dumps(tags, ensure_ascii=False)

            print(f"{typ} {eid} {tags_str}")