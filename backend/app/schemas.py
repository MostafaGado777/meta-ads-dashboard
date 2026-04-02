from datetime import datetime, date
from pydantic import BaseModel


class SyncRequest(BaseModel):
    account_ids: list[str] | None = None
    date_from: date | None = None
    date_to: date | None = None


class SyncStatusOut(BaseModel):
    account_id: str
    status: str
    started_at: datetime
    completed_at: datetime | None
    records_fetched: int
    message: str | None


class KPIOut(BaseModel):
    spend_egp: float
    revenue_egp: float
    roas: float
    cpa_egp: float
    ctr: float
    cpc_egp: float


class TrendPoint(BaseModel):
    date_start: date
    spend_egp: float
    roas: float


class FunnelOut(BaseModel):
    impressions: int
    clicks: int
    landing_page_views: int
    adds_to_cart: int
    checkouts_initiated: int
    purchases: int


class CreativeRow(BaseModel):
    creative_id: str
    creative_name: str
    spend_egp: float
    purchases: int
    roas: float
    ctr: float
    cpc_egp: float
    frequency: float
    classification: str
    diagnosis: str
    notes: str


class DashboardOut(BaseModel):
    currency: str
    kpis: KPIOut
    trend: list[TrendPoint]
    funnel: FunnelOut
    winners: list[CreativeRow]
    losers: list[CreativeRow]
    alerts: list[str]
    last_successful_sync: datetime | None


class AIAnalysisOut(BaseModel):
    executive_snapshot: str
    top_insights: list[str]
    creative_winners: list[str]
    creative_losers: list[str]
    next_actions: list[str]
    budget_reallocation: list[str]
