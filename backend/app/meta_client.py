from __future__ import annotations

import time
from collections.abc import Iterable
import httpx

from .config import get_settings

settings = get_settings()


class MetaClient:
    def __init__(self) -> None:
        self.base = f"https://graph.facebook.com/{settings.meta_api_version}"
        self.token = settings.meta_access_token
        self.timeout = settings.meta_timeout_seconds

    def _request(self, path: str, params: dict, retries: int = 4) -> dict:
        wait = 1.0
        for attempt in range(retries):
            with httpx.Client(timeout=self.timeout) as client:
                res = client.get(f"{self.base}{path}", params=params)
            if res.status_code == 200:
                return res.json()
            if res.status_code in (429, 500, 502, 503, 504):
                time.sleep(wait)
                wait *= 2
                continue
            raise RuntimeError(f"Meta API request failed: {res.status_code} {res.text}")
        raise RuntimeError("Meta API request failed after retries")

    def iter_insights(
        self,
        account_id: str,
        date_from: str,
        date_to: str,
        level: str = "ad",
    ) -> Iterable[dict]:
        fields = [
            "date_start",
            "date_stop",
            "account_id",
            "account_name",
            "currency",
            "campaign_id",
            "campaign_name",
            "adset_id",
            "adset_name",
            "ad_id",
            "ad_name",
            "creative_id",
            "spend",
            "impressions",
            "reach",
            "frequency",
            "clicks",
            "ctr",
            "cpc",
            "cpm",
            "actions",
            "action_values",
            "publisher_platform",
            "platform_position",
            "country",
        ]
        params = {
            "access_token": self.token,
            "level": level,
            "fields": ",".join(fields),
            "time_increment": 1,
            "time_range": f'{{"since":"{date_from}","until":"{date_to}"}}',
            "limit": 500,
        }
        path = f"/act_{account_id}/insights"

        while True:
            payload = self._request(path, params)
            for row in payload.get("data", []):
                yield row

            next_page = payload.get("paging", {}).get("next")
            if not next_page:
                break
            path = next_page.replace(self.base, "")
            params = {}
