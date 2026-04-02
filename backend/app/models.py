from datetime import datetime, date

from sqlalchemy import Date, DateTime, Float, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class RawMetaInsights(Base):
    __tablename__ = "raw_meta_insights"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sync_run_id: Mapped[int] = mapped_column(Integer, index=True)
    account_id: Mapped[str] = mapped_column(String(64), index=True)
    level: Mapped[str] = mapped_column(String(24), index=True)
    date_start: Mapped[date] = mapped_column(Date, index=True)
    date_stop: Mapped[date] = mapped_column(Date)
    payload: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class NormalizedPerformanceDaily(Base):
    __tablename__ = "normalized_performance_daily"
    __table_args__ = (
        UniqueConstraint("date_start", "account_id", "ad_id", name="uq_norm_daily"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    date_start: Mapped[date] = mapped_column(Date, index=True)
    account_id: Mapped[str] = mapped_column(String(64), index=True)
    account_name: Mapped[str] = mapped_column(String(255))
    currency_original: Mapped[str] = mapped_column(String(16))
    campaign_id: Mapped[str] = mapped_column(String(64), index=True)
    campaign_name: Mapped[str] = mapped_column(String(255))
    adset_id: Mapped[str] = mapped_column(String(64), index=True)
    adset_name: Mapped[str] = mapped_column(String(255))
    ad_id: Mapped[str] = mapped_column(String(64), index=True)
    ad_name: Mapped[str] = mapped_column(String(255))
    creative_id: Mapped[str] = mapped_column(String(64), index=True)
    spend_original: Mapped[float] = mapped_column(Float)
    revenue_original: Mapped[float] = mapped_column(Float)
    fx_rate_to_egp: Mapped[float] = mapped_column(Float)
    spend_egp: Mapped[float] = mapped_column(Float)
    revenue_egp: Mapped[float] = mapped_column(Float)
    impressions: Mapped[int] = mapped_column(Integer)
    reach: Mapped[int] = mapped_column(Integer)
    frequency: Mapped[float] = mapped_column(Float)
    clicks: Mapped[int] = mapped_column(Integer)
    ctr: Mapped[float] = mapped_column(Float)
    cpc_egp: Mapped[float] = mapped_column(Float)
    cpm_egp: Mapped[float] = mapped_column(Float)
    landing_page_views: Mapped[int] = mapped_column(Integer)
    adds_to_cart: Mapped[int] = mapped_column(Integer)
    checkouts_initiated: Mapped[int] = mapped_column(Integer)
    purchases: Mapped[int] = mapped_column(Integer)
    roas: Mapped[float] = mapped_column(Float)
    platform: Mapped[str | None] = mapped_column(String(64), nullable=True)
    placement: Mapped[str | None] = mapped_column(String(64), nullable=True)
    country: Mapped[str | None] = mapped_column(String(8), nullable=True)
    format: Mapped[str | None] = mapped_column(String(64), nullable=True)
    funnel_stage: Mapped[str | None] = mapped_column(String(32), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class CreativePerformanceDaily(Base):
    __tablename__ = "creative_performance_daily"
    __table_args__ = (
        UniqueConstraint("date_start", "account_id", "creative_id", name="uq_creative_daily"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    date_start: Mapped[date] = mapped_column(Date, index=True)
    account_id: Mapped[str] = mapped_column(String(64), index=True)
    creative_id: Mapped[str] = mapped_column(String(64), index=True)
    creative_name: Mapped[str] = mapped_column(String(255))
    spend_egp: Mapped[float] = mapped_column(Float)
    purchases: Mapped[int] = mapped_column(Integer)
    roas: Mapped[float] = mapped_column(Float)
    ctr: Mapped[float] = mapped_column(Float)
    cpc_egp: Mapped[float] = mapped_column(Float)
    frequency: Mapped[float] = mapped_column(Float)
    classification: Mapped[str] = mapped_column(String(32), index=True)
    diagnosis: Mapped[str] = mapped_column(String(64))
    notes: Mapped[str] = mapped_column(Text)


class SyncRun(Base):
    __tablename__ = "sync_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[str] = mapped_column(String(64), index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(32), index=True)
    date_from: Mapped[date] = mapped_column(Date)
    date_to: Mapped[date] = mapped_column(Date)
    records_fetched: Mapped[int] = mapped_column(Integer, default=0)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)


class FxRate(Base):
    __tablename__ = "fx_rates"
    __table_args__ = (UniqueConstraint("date", "base_currency", "quote_currency", name="uq_fx_daily"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    date: Mapped[date] = mapped_column(Date, index=True)
    base_currency: Mapped[str] = mapped_column(String(8), index=True)
    quote_currency: Mapped[str] = mapped_column(String(8), index=True)
    rate: Mapped[float] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String(64), default="exchangerate.host")
