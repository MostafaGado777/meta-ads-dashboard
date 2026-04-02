from collections import defaultdict
import statistics
import httpx
from sqlalchemy.orm import Session

from .config import get_settings

settings = get_settings()


def classify_creative(row: dict, median_ctr: float, median_roas: float) -> tuple[str, str, str]:
    spend = row["spend_egp"]
    ctr = row["ctr"]
    roas = row["roas"]
    cpc = row["cpc_egp"]
    freq = row["frequency"]
    lpv = row["landing_page_views"]
    clicks = row["clicks"]
    purchases = row["purchases"]

    if spend < settings.min_creative_spend_egp:
        return "monitor", "insufficient_spend", "Below minimum spend threshold."

    if roas >= max(1.8, median_roas) and purchases >= 3:
        return "winner", "healthy", "Strong conversion efficiency with scale potential."
    if roas >= 1.4 and ctr > median_ctr and freq < 3.5:
        return "scaling candidate", "healthy", "Promising efficiency and room to scale."
    if freq > 3.8 and roas < median_roas:
        return "fatigue", "fatigue", "High frequency with deteriorating efficiency."
    if ctr < max(0.7, median_ctr * 0.7):
        return "loser", "hook problem", "Low CTR suggests weak hook/creative thumb-stop."
    if clicks > 0 and lpv / clicks < 0.55:
        return "loser", "click-to-page problem", "Significant drop between clicks and LPV."
    if clicks > 25 and purchases == 0:
        return "loser", "landing / offer mismatch", "Traffic generated but no downstream conversion."
    if cpc > 2.0 * (row.get("avg_cpc_group") or cpc):
        return "monitor", "conversion problem", "Costs elevated relative to peer set."
    return "monitor", "healthy", "Mixed signals; continue controlled testing."


def build_creative_daily(rows: list[dict]) -> list[dict]:
    grouped = defaultdict(list)
    for r in rows:
        key = (r["date_start"], r["account_id"], r["creative_id"])
        grouped[key].append(r)

    flattened: list[dict] = []
    ctrs = [r["ctr"] for r in rows if r["ctr"] > 0]
    roases = [r["roas"] for r in rows if r["spend_egp"] > 0]
    cpcs = [r["cpc_egp"] for r in rows if r["cpc_egp"] > 0]
    median_ctr = statistics.median(ctrs) if ctrs else 1.0
    median_roas = statistics.median(roases) if roases else 1.0
    avg_cpc = statistics.mean(cpcs) if cpcs else 0.0

    for (dt, account_id, creative_id), items in grouped.items():
        spend = sum(i["spend_egp"] for i in items)
        purchases = sum(i["purchases"] for i in items)
        clicks = sum(i["clicks"] for i in items)
        impressions = sum(i["impressions"] for i in items)
        lpv = sum(i["landing_page_views"] for i in items)
        revenue = sum(i["revenue_egp"] for i in items)
        ctr = (clicks / impressions * 100) if impressions else 0
        cpc_egp = (spend / clicks) if clicks else 0
        roas = (revenue / spend) if spend else 0
        freq = sum(i["frequency"] for i in items) / max(len(items), 1)
        seed = {
            "spend_egp": spend,
            "ctr": ctr,
            "roas": roas,
            "cpc_egp": cpc_egp,
            "frequency": freq,
            "landing_page_views": lpv,
            "clicks": clicks,
            "purchases": purchases,
            "avg_cpc_group": avg_cpc,
        }
        classification, diagnosis, notes = classify_creative(seed, median_ctr, median_roas)
        flattened.append(
            {
                "date_start": dt,
                "account_id": account_id,
                "creative_id": creative_id,
                "creative_name": items[0].get("ad_name") or f"Creative {creative_id}",
                "spend_egp": spend,
                "purchases": purchases,
                "roas": roas,
                "ctr": ctr,
                "cpc_egp": cpc_egp,
                "frequency": freq,
                "classification": classification,
                "diagnosis": diagnosis,
                "notes": notes,
            }
        )
    return flattened


def build_ai_analysis_payload(winners: list[dict], losers: list[dict], kpis: dict) -> dict:
    base = {
        "executive_snapshot": f"Spend {kpis['spend_egp']:.0f} EGP, revenue {kpis['revenue_egp']:.0f} EGP, ROAS {kpis['roas']:.2f}.",
        "top_insights": [
            "Winners show stronger CTR and conversion depth.",
            "Losers mostly fail at hook or post-click conversion.",
            "Keep reporting and optimization strictly in EGP."
        ],
        "creative_winners": [f"{w['creative_name']} (ROAS {w['roas']:.2f})" for w in winners[:5]],
        "creative_losers": [f"{l['creative_name']} ({l['diagnosis']})" for l in losers[:5]],
        "next_actions": [
            "Scale winners by 20% every 48 hours with ROAS guardrails.",
            "Refresh fatigue creatives with new hooks and first 3-second edits.",
            "Fix LPV drop-off by improving page speed and message match."
        ],
        "budget_reallocation": [
            "Shift 15% budget from loser/fatigue to winner/scaling candidate sets.",
            "Pause creatives below threshold after two consecutive low-efficiency days."
        ],
    }
    return base


def maybe_refine_with_ai(summary: dict) -> dict:
    if not settings.openai_api_key:
        return summary
    prompt = (
        "Rewrite the provided media-buying summary into concise sections A-F. "
        "Keep each bullet short and actionable. JSON only.\n"
        f"Input: {summary}"
    )
    try:
        res = httpx.post(
            "https://api.openai.com/v1/responses",
            headers={"Authorization": f"Bearer {settings.openai_api_key}"},
            json={"model": "gpt-4.1-mini", "input": prompt},
            timeout=25,
        )
        res.raise_for_status()
        data = res.json()
        text = data.get("output", [{}])[0].get("content", [{}])[0].get("text")
        if not text:
            return summary
        import json

        return json.loads(text)
    except Exception:
        return summary
