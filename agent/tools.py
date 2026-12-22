"""Analysis tools the agent can call. Each returns plain JSON-friendly data."""
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
SALES = pd.read_csv(DATA / "weekly_sales.csv", parse_dates=["week"])
NOTES = pd.read_csv(DATA / "market_notes.csv")
LATEST = SALES["week"].max()
BASELINE_WEEKS = 8


def _compare(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Latest week vs. the average of the previous 8 weeks, grouped by `by`."""
    weekly = df.groupby(by + ["week"], as_index=False)["sales_thb"].sum()
    base_weeks = sorted(weekly["week"].unique())[-BASELINE_WEEKS - 1:-1]
    base = weekly[weekly["week"].isin(base_weeks)].groupby(by)["sales_thb"]
    out = pd.DataFrame({"latest_thb": weekly[weekly["week"] == LATEST].set_index(by)["sales_thb"],
                        "baseline_thb": base.mean(), "baseline_sd": base.std()})
    out["change_thb"] = out["latest_thb"] - out["baseline_thb"]
    out["change_pct"] = 100 * out["change_thb"] / out["baseline_thb"]
    out["z_score"] = out["change_thb"] / out["baseline_sd"]
    return out.round(1).reset_index()


def get_overview() -> dict:
    """Total sales in the latest week vs. the 8-week baseline, by category."""
    tab = _compare(SALES, ["category"])
    return {"latest_week": str(LATEST.date()),
            "total_latest_thb": float(tab["latest_thb"].sum()),
            "total_baseline_thb": float(tab["baseline_thb"].sum().round(0)),
            "by_category": tab[["category", "latest_thb", "change_thb", "change_pct"]].to_dict("records")}


def find_anomalies(min_abs_z: float = 3.0, top_n: int = 8) -> list[dict]:
    """Unusual changes vs. baseline at three levels: single cells (category x region x channel),
    and roll-ups across all regions (category x channel) and all channels (category x region).
    Roll-ups catch changes spread thinly across many cells."""
    levels = {"cell": ["category", "region", "channel"],
              "category x channel, all regions": ["category", "channel"],
              "category x region, all channels": ["category", "region"]}
    found = []
    for level, by in levels.items():
        tab = _compare(SALES, by)
        tab = tab[tab["z_score"].abs() >= min_abs_z]
        for row in tab.to_dict("records"):
            row.setdefault("region", "All")
            row.setdefault("channel", "All")
            found.append({"level": level, **{k: row[k] for k in
                          ["category", "region", "channel", "change_thb", "change_pct", "z_score"]}})
    found.sort(key=lambda r: abs(r["change_thb"]), reverse=True)
    return found[:top_n]


def drill_down(category: str, by: str, region: str | None = None, channel: str | None = None) -> list[dict]:
    """Break a category's change down by 'region' or 'channel', optionally filtered."""
    df = SALES[SALES["category"] == category]
    if region:
        df = df[df["region"] == region]
    if channel:
        df = df[df["channel"] == channel]
    tab = _compare(df, [by])
    return tab[[by, "latest_thb", "change_thb", "change_pct", "z_score"]].to_dict("records")


def check_drivers(category: str, region: str | None = None, channel: str | None = None) -> dict:
    """Promotion and distribution (store availability) in the latest week vs. baseline."""
    df = SALES[SALES["category"] == category]
    if region:
        df = df[df["region"] == region]
    if channel:
        df = df[df["channel"] == channel]
    weeks = sorted(df["week"].unique())
    latest, base = df[df["week"] == LATEST], df[df["week"].isin(weeks[-BASELINE_WEEKS - 1:-1])]
    return {"promo_share_latest": round(float(latest["promo_flag"].mean()), 2),
            "promo_share_baseline": round(float(base["promo_flag"].mean()), 2),
            "distribution_pct_latest": round(float(latest["distribution_pct"].mean()), 1),
            "distribution_pct_baseline": round(float(base["distribution_pct"].mean()), 1)}


def search_market_notes(keyword: str) -> list[dict]:
    """Search field and market notes (promotions, supply issues, competitor activity)."""
    k = keyword.lower()
    hit = NOTES[NOTES.apply(lambda r: k in " ".join(map(str, r.values)).lower(), axis=1)]
    return hit.to_dict("records")


TOOLS = {f.__name__: f for f in [get_overview, find_anomalies, drill_down, check_drivers,
                                  search_market_notes]}

TOOL_SPECS = [
    {"name": "get_overview", "description": get_overview.__doc__,
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "find_anomalies", "description": find_anomalies.__doc__,
     "input_schema": {"type": "object", "properties": {
         "min_abs_z": {"type": "number", "description": "Minimum absolute z-score, default 3"},
         "top_n": {"type": "integer", "description": "How many to return, default 8"}}}},
    {"name": "drill_down", "description": drill_down.__doc__,
     "input_schema": {"type": "object", "required": ["category", "by"], "properties": {
         "category": {"type": "string"}, "by": {"type": "string", "enum": ["region", "channel"]},
         "region": {"type": "string"}, "channel": {"type": "string"}}}},
    {"name": "check_drivers", "description": check_drivers.__doc__,
     "input_schema": {"type": "object", "required": ["category"], "properties": {
         "category": {"type": "string"}, "region": {"type": "string"}, "channel": {"type": "string"}}}},
    {"name": "search_market_notes", "description": search_market_notes.__doc__,
     "input_schema": {"type": "object", "required": ["keyword"], "properties": {
         "keyword": {"type": "string", "description": "e.g. a category, region or 'competitor'"}}}},
]
