from datetime import date, timedelta
from sqlalchemy.orm import Session

from .config import get_settings
from .meta_client import MetaClient
from .fx_service import FXService
from .normalizer import normalize_row
from .analysis_engine import build_creative_daily
from . import storage

settings = get_settings()


class SyncService:
    def __init__(self) -> None:
        self.meta = MetaClient()
        self.fx = FXService()

    def sync_accounts(
        self,
        db: Session,
        account_ids: list[str] | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> dict:
        accounts = account_ids or settings.account_ids
        to_date = date_to or (date.today() - timedelta(days=1))
        from_date = date_from or to_date

        total_rows = 0
        normalized_batch: list[dict] = []

        for account_id in accounts:
            latest = storage.latest_sync_for_account(db, account_id)
            account_from = from_date
            if latest and not date_from:
                account_from = latest.date_to + timedelta(days=1)
                if account_from > to_date:
                    account_from = to_date

            run = storage.start_sync_run(db, account_id, account_from, to_date)
            try:
                fetched = list(
                    self.meta.iter_insights(
                        account_id=account_id,
                        date_from=account_from.isoformat(),
                        date_to=to_date.isoformat(),
                        level="ad",
                    )
                )
                storage.insert_raw_rows(db, run.id, account_id, fetched, "ad")
                transformed = []
                for row in fetched:
                    fx = self.fx.get_rate(db, date.fromisoformat(row["date_start"]), row.get("currency", "USD"))
                    transformed.append(normalize_row(row, fx))

                storage.upsert_normalized_rows(db, transformed)
                normalized_batch.extend(transformed)
                total_rows += len(fetched)
                storage.finish_sync_run(db, run.id, "success", len(fetched), "ok")
            except Exception as exc:
                storage.finish_sync_run(db, run.id, "failed", 0, str(exc))

        if normalized_batch:
            creative_rows = build_creative_daily(normalized_batch)
            storage.rebuild_creative_daily(db, from_date, to_date, accounts, creative_rows)

        return {
            "accounts": accounts,
            "date_from": from_date,
            "date_to": to_date,
            "rows": total_rows,
        }
