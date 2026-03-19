# Purpose: File-based daily JSON cache to conserve Odds API quota

import json
import os
from datetime import date
from typing import Optional

CACHE_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "data", "cache")


class ApiCache:
    """File-based daily JSON cache in data/cache/."""

    def __init__(self, cache_dir: str = None):
        self.cache_dir = cache_dir or os.path.abspath(CACHE_DIR)
        os.makedirs(self.cache_dir, exist_ok=True)

    def _key(self, sport: str, market: str, event_id: Optional[str] = None) -> str:
        today = date.today().isoformat()
        if event_id:
            return f"{sport}_{market}_{today}_{event_id}.json"
        return f"{sport}_{market}_{today}.json"

    def get(self, sport: str, market: str, event_id: Optional[str] = None) -> Optional[list | dict]:
        path = os.path.join(self.cache_dir, self._key(sport, market, event_id))
        if not os.path.exists(path):
            return None
        with open(path, "r") as f:
            return json.load(f)

    def put(self, data, sport: str, market: str, event_id: Optional[str] = None) -> None:
        path = os.path.join(self.cache_dir, self._key(sport, market, event_id))
        with open(path, "w") as f:
            json.dump(data, f)
