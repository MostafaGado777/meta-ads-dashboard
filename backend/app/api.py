from datetime import date, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .config import get_settings
from .db import get_db
from .schemas import AIAnalysisOut, DashboardOut, KPIOut, SyncRequest, SyncStatusOut, TrendPoint, FunnelOut, CreativeRow
from .sync_service import SyncService
from .analysis_engine import build_ai_analysis_payload, maybe_refine_with_ai
from . import storage

router = APIRouter(prefix="/api")
settings = get_settings()
service = SyncService()


@router.post("/sync")
def trigger_sync(req: SyncRequest, db: Session = Depends(get_db)):
    return service.sync_accounts(db, req.account_ids, req.date_from, req.date_to)


@router.get("/accounts")
def list_accounts(db: Session = Depends(get_db)):
    rows = storage.list_accounts(db)
    return [{"account_id": a, "account_name": n} for a, n in rows]


@router.get("/sync-status", response_model=list[SyncStatusOut])
def sync_status(db: Session = Depends(get_db)):
    rows = storage.list_sync_status(db)
    return rows


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(
    date_from: date | None = None,
    date_to: date | None = None,
    account_ids: str | None = None,
    db: Session = Depends(get_db),
):
    to_date = date_to or (date.today() - timedelta(days=1))
    from_date = date_from or (to_date - timedelta(days=6))
    accounts = account_ids.split(",") if account_ids else None

    rows = storage.fetch_dashboard_rows(db, from_date, to_date, accounts)
    creative = storage.fetch_creative_rows(db, from_date, to_date, accounts)

    spend = sum(r.spend_egp for r in rows)
    revenue = sum(r.revenue_egp for r in rows)
    purchases = sum(r.purchases for r in rows)
    clicks = sum(r.clicks for r in rows)
    impressions = sum(r.impressions for r in rows)

    kpis = KPIOut(
        spend_egp=spend,
        revenue_egp=revenue,
        roas=(revenue / spend) if spend else 0,
        cpa_egp=(spend / purchases) if purchases else 0,
        ctr=(clicks / impressions * 100) if impressions else 0,
        cpc_egp=(spend / clicks) if clicks else 0,
    )

    by_day: dict[date, dict] = {}
    for r in rows:
        bucket = by_day.setdefault(r.date_start, {"spend": 0.0, "revenue": 0.0})
        bucket["spend"] += r.spend_egp
        bucket["revenue"] += r.revenue_egp
    trend = [
        TrendPoint(date_start=d, spend_egp=v["spend"], roas=(v["revenue"] / v["spend"]) if v["spend"] else 0)
        for d, v in sorted(by_day.items(), key=lambda x: x[0])
    ]

    funnel = FunnelOut(
        impressions=impressions,
        clicks=clicks,
        landing_page_views=sum(r.landing_page_views for r in rows),
        adds_to_cart=sum(r.adds_to_cart for r in rows),
        checkouts_initiated=sum(r.checkouts_initiated for r in rows),
        purchases=purchases,
    )

    winners = [c for c in creative if c.classification in ("winner", "scaling candidate")]
    losers = [c for c in creative if c.classification in ("loser", "fatigue")]

    alerts = []
    if kpis.roas < 1.2:
        alerts.append("ROAS is below target. Review losers and landing flow.")
    if kpis.ctr < 0.9:
        alerts.append("CTR is weak. Test new hooks and first-frame concepts.")

    return DashboardOut(
        currency="EGP",
        kpis=kpis,
        trend=trend,
        funnel=funnel,
        winners=[CreativeRow.model_validate(c, from_attributes=True) for c in sorted(winners, key=lambda x: x.roas, reverse=True)[:15]],
        losers=[CreativeRow.model_validate(c, from_attributes=True) for c in sorted(losers, key=lambda x: x.spend_egp, reverse=True)[:15]],
        alerts=alerts,
        last_successful_sync=storage.latest_successful_sync(db),
    )


@router.get("/analysis", response_model=AIAnalysisOut)
def analysis(
    date_from: date | None = None,
    date_to: date | None = None,
    account_ids: str | None = None,
    db: Session = Depends(get_db),
):
    to_date = date_to or (date.today() - timedelta(days=1))
    from_date = date_from or (to_date - timedelta(days=6))
    accounts = account_ids.split(",") if account_ids else None

    rows = storage.fetch_dashboard_rows(db, from_date, to_date, accounts)
    creative = storage.fetch_creative_rows(db, from_date, to_date, accounts)
    spend = sum(r.spend_egp for r in rows)
    revenue = sum(r.revenue_egp for r in rows)
    payload = build_ai_analysis_payload(
        [
            {"creative_name": c.creative_name, "roas": c.roas}
            for c in sorted(creative, key=lambda x: x.roas, reverse=True)
            if c.classification in ("winner", "scaling candidate")
        ],
        [
            {"creative_name": c.creative_name, "diagnosis": c.diagnosis}
            for c in creative
            if c.classification in ("loser", "fatigue")
        ],
        {"spend_egp": spend, "revenue_egp": revenue, "roas": (revenue / spend if spend else 0)},
    )
    refined = maybe_refine_with_ai(payload)
    return AIAnalysisOut.model_validate(refined)
