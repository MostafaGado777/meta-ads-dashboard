from datetime import date
import httpx
from sqlalchemy.orm import Session

from .config import get_settings
from . import storage

settings = get_settings()


class FXService:
    def get_rate(self, db: Session, fx_date: date, base_currency: str) -> float:
        quote = settings.reporting_currency
        if base_currency.upper() == quote.upper():
            return 1.0

        cached = storage.get_fx_rate(db, fx_date, base_currency.upper(), quote.upper())
        if cached:
            return cached

        url = f"{settings.fx_base_url}/{fx_date.isoformat()}"
        params = {"base": base_currency.upper(), "symbols": quote.upper()}
        res = httpx.get(url, params=params, timeout=20)
        res.raise_for_status()
        data = res.json()
        rate = float(data["rates"][quote.upper()])
        storage.upsert_fx_rate(db, fx_date, base_currency.upper(), quote.upper(), rate, "exchangerate.host")
        return rate
