from datetime import date


def _actions_to_map(actions: list[dict] | None) -> dict[str, float]:
    out: dict[str, float] = {}
    for a in actions or []:
        action_type = a.get("action_type", "")
        try:
            out[action_type] = float(a.get("value", 0))
        except (TypeError, ValueError):
            out[action_type] = 0.0
    return out


def normalize_row(row: dict, fx_rate: float) -> dict:
    actions = _actions_to_map(row.get("actions"))
    action_values = _actions_to_map(row.get("action_values"))

    spend_original = float(row.get("spend", 0) or 0)
    purchases = int(actions.get("purchase", 0))
    revenue_original = float(action_values.get("purchase", 0))

    spend_egp = spend_original * fx_rate
    revenue_egp = revenue_original * fx_rate

    clicks = int(float(row.get("clicks", 0) or 0))
    impressions = int(float(row.get("impressions", 0) or 0))

    cpc_egp = spend_egp / clicks if clicks else 0.0
    cpm_egp = (spend_egp * 1000 / impressions) if impressions else 0.0
    roas = revenue_egp / spend_egp if spend_egp else 0.0

    platform = row.get("publisher_platform")
    placement = row.get("platform_position")

    return {
        "date_start": date.fromisoformat(row["date_start"]),
        "account_id": str(row.get("account_id", "")),
        "account_name": row.get("account_name", "Unknown Account"),
        "currency_original": row.get("currency", "USD"),
        "campaign_id": str(row.get("campaign_id", "")),
        "campaign_name": row.get("campaign_name", ""),
        "adset_id": str(row.get("adset_id", "")),
        "adset_name": row.get("adset_name", ""),
        "ad_id": str(row.get("ad_id", "")),
        "ad_name": row.get("ad_name", ""),
        "creative_id": str(row.get("creative_id", "")),
        "spend_original": spend_original,
        "revenue_original": revenue_original,
        "fx_rate_to_egp": fx_rate,
        "spend_egp": spend_egp,
        "revenue_egp": revenue_egp,
        "impressions": impressions,
        "reach": int(float(row.get("reach", 0) or 0)),
        "frequency": float(row.get("frequency", 0) or 0),
        "clicks": clicks,
        "ctr": float(row.get("ctr", 0) or 0),
        "cpc_egp": cpc_egp,
        "cpm_egp": cpm_egp,
        "landing_page_views": int(actions.get("landing_page_view", 0)),
        "adds_to_cart": int(actions.get("add_to_cart", 0)),
        "checkouts_initiated": int(actions.get("initiate_checkout", 0)),
        "purchases": purchases,
        "roas": roas,
        "platform": platform,
        "placement": placement,
        "country": row.get("country"),
        "format": infer_format(placement),
        "funnel_stage": infer_funnel_stage(actions),
    }


def infer_format(placement: str | None) -> str | None:
    if not placement:
        return None
    p = placement.lower()
    if "story" in p:
        return "Stories"
    if "reels" in p:
        return "Reels"
    if "feed" in p:
        return "Feed"
    return "Other"


def infer_funnel_stage(actions: dict[str, float]) -> str:
    if actions.get("purchase", 0) > 0:
        return "bottom"
    if actions.get("add_to_cart", 0) > 0 or actions.get("initiate_checkout", 0) > 0:
        return "mid"
    if actions.get("landing_page_view", 0) > 0:
        return "top"
    return "unknown"
