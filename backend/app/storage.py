from datetime import date, datetime
from collections import defaultdict
from sqlalchemy import and_, desc, func, select
from sqlalchemy.orm import Session

from .models import CreativePerformanceDaily, FxRate, NormalizedPerformanceDaily, RawMetaInsights, SyncRun


def start_sync_run(db: Session, account_id: str, date_from: date, date_to: date) -> SyncRun:
    run = SyncRun(
        account_id=account_id,
        status="running",
        date_from=date_from,
        date_to=date_to,
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def finish_sync_run(db: Session, run_id: int, status: str, records_fetched: int, message: str | None = None) -> None:
    run = db.get(SyncRun, run_id)
    if not run:
        return
    run.status = status
    run.records_fetched = records_fetched
    run.message = message
    run.completed_at = datetime.utcnow()
    db.commit()


def latest_sync_for_account(db: Session, account_id: str) -> SyncRun | None:
    stmt = (
        select(SyncRun)
        .where(and_(SyncRun.account_id == account_id, SyncRun.status == "success"))
        .order_by(desc(SyncRun.completed_at))
        .limit(1)
    )
    return db.execute(stmt).scalar_one_or_none()


def upsert_fx_rate(db: Session, fx_date: date, base: str, quote: str, rate: float, source: str) -> None:
    stmt = select(FxRate).where(
        and_(FxRate.date == fx_date, FxRate.base_currency == base, FxRate.quote_currency == quote)
    )
    rec = db.execute(stmt).scalar_one_or_none()
    if rec:
        rec.rate = rate
        rec.source = source
    else:
        db.add(FxRate(date=fx_date, base_currency=base, quote_currency=quote, rate=rate, source=source))
    db.commit()


def get_fx_rate(db: Session, fx_date: date, base: str, quote: str) -> float | None:
    stmt = select(FxRate.rate).where(
        and_(FxRate.date == fx_date, FxRate.base_currency == base, FxRate.quote_currency == quote)
    )
    return db.execute(stmt).scalar_one_or_none()


def insert_raw_rows(db: Session, sync_run_id: int, account_id: str, rows: list[dict], level: str) -> None:
    for row in rows:
        db.add(
            RawMetaInsights(
                sync_run_id=sync_run_id,
                account_id=account_id,
                level=level,
                date_start=date.fromisoformat(row["date_start"]),
                date_stop=date.fromisoformat(row["date_stop"]),
                payload=row,
            )
        )
    db.commit()


def upsert_normalized_rows(db: Session, rows: list[dict]) -> None:
    for r in rows:
        stmt = select(NormalizedPerformanceDaily).where(
            and_(
                NormalizedPerformanceDaily.date_start == r["date_start"],
                NormalizedPerformanceDaily.account_id == r["account_id"],
                NormalizedPerformanceDaily.ad_id == r["ad_id"],
            )
        )
        rec = db.execute(stmt).scalar_one_or_none()
        if rec:
            for key, value in r.items():
                setattr(rec, key, value)
        else:
            db.add(NormalizedPerformanceDaily(**r))
    db.commit()


def rebuild_creative_daily(db: Session, date_from: date, date_to: date, account_ids: list[str], creative_rows: list[dict]) -> None:
    db.query(CreativePerformanceDaily).filter(
        and_(
            CreativePerformanceDaily.date_start >= date_from,
            CreativePerformanceDaily.date_start <= date_to,
            CreativePerformanceDaily.account_id.in_(account_ids),
        )
    ).delete(synchronize_session=False)
    for row in creative_rows:
        db.add(CreativePerformanceDaily(**row))
    db.commit()


def fetch_dashboard_rows(db: Session, date_from: date, date_to: date, account_ids: list[str] | None):
    stmt = select(NormalizedPerformanceDaily).where(
        and_(
            NormalizedPerformanceDaily.date_start >= date_from,
            NormalizedPerformanceDaily.date_start <= date_to,
        )
    )
    if account_ids:
        stmt = stmt.where(NormalizedPerformanceDaily.account_id.in_(account_ids))
    return db.execute(stmt).scalars().all()


def fetch_creative_rows(db: Session, date_from: date, date_to: date, account_ids: list[str] | None):
    stmt = select(CreativePerformanceDaily).where(
        and_(
            CreativePerformanceDaily.date_start >= date_from,
            CreativePerformanceDaily.date_start <= date_to,
        )
    )
    if account_ids:
        stmt = stmt.where(CreativePerformanceDaily.account_id.in_(account_ids))
    return db.execute(stmt).scalars().all()


def latest_successful_sync(db: Session) -> datetime | None:
    stmt = select(func.max(SyncRun.completed_at)).where(SyncRun.status == "success")
    return db.execute(stmt).scalar_one_or_none()


def list_accounts(db: Session) -> list[tuple[str, str]]:
    stmt = (
        select(NormalizedPerformanceDaily.account_id, NormalizedPerformanceDaily.account_name)
        .group_by(NormalizedPerformanceDaily.account_id, NormalizedPerformanceDaily.account_name)
        .order_by(NormalizedPerformanceDaily.account_name)
    )
    return db.execute(stmt).all()


def list_sync_status(db: Session) -> list[SyncRun]:
    sub = (
        select(SyncRun.account_id, func.max(SyncRun.started_at).label("max_started"))
        .group_by(SyncRun.account_id)
        .subquery()
    )
    stmt = (
        select(SyncRun)
        .join(sub, and_(SyncRun.account_id == sub.c.account_id, SyncRun.started_at == sub.c.max_started))
        .order_by(SyncRun.account_id)
    )
    return db.execute(stmt).scalars().all()
