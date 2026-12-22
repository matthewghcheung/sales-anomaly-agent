"""Creates a synthetic weekly sales dataset with three planted anomalies in the latest week.
All brands, numbers and events are made up for the demo."""
import numpy as np
import pandas as pd

rng = np.random.default_rng(7)
weeks = pd.date_range("2025-12-29", periods=52, freq="W-MON")
regions = ["Bangkok", "Central", "North", "South"]
categories = {"RTD Tea": 120, "Coffee": 95, "Energy Drinks": 80, "Water": 60}  # base THB '000 per week
channels = {"Convenience": 0.45, "Hypermarket": 0.20, "Online": 0.10, "Traditional": 0.25}
region_size = {"Bangkok": 1.6, "Central": 1.0, "North": 0.8, "South": 0.7}
price = {"RTD Tea": 20, "Coffee": 25, "Energy Drinks": 15, "Water": 10}

rows = []
for w_i, week in enumerate(weeks):
    season = 1 + 0.08 * np.sin(2 * np.pi * w_i / 52)
    for r in regions:
        for c, base in categories.items():
            for ch, share in channels.items():
                promo = int(rng.random() < 0.08) if w_i < len(weeks) - 1 else 0
                dist = float(np.clip(rng.normal(92, 1.5), 85, 99))
                sales = base * 1000 * region_size[r] * share * season * (1.25 if promo else 1)
                sales *= rng.normal(1, 0.04)
                rows.append([week.date(), r, c, ch, promo, dist, sales])

df = pd.DataFrame(rows, columns=["week", "region", "category", "channel",
                                 "promo_flag", "distribution_pct", "sales_thb"])
last = df["week"] == df["week"].max()

# 1. Promotion spike: Coffee, Bangkok, Convenience
m = last & (df.category == "Coffee") & (df.region == "Bangkok") & (df.channel == "Convenience")
df.loc[m, "sales_thb"] *= 1.45; df.loc[m, "promo_flag"] = 1
# 2. Supply problem: Energy Drinks, North, all channels (distribution collapses)
m = last & (df.category == "Energy Drinks") & (df.region == "North")
df.loc[m, "sales_thb"] *= 0.62; df.loc[m, "distribution_pct"] = 58.0; df.loc[m, "promo_flag"] = 0
# 3. Unexplained online decline: RTD Tea, Online, all regions
m = last & (df.category == "RTD Tea") & (df.channel == "Online")
df.loc[m, "sales_thb"] *= 0.78; df.loc[m, "promo_flag"] = 0

df["units"] = (df["sales_thb"] / df["category"].map(price)).round().astype(int)
df["sales_thb"] = df["sales_thb"].round(0)
df["distribution_pct"] = df["distribution_pct"].round(1)
df.to_csv("data/weekly_sales.csv", index=False)

notes = pd.DataFrame([
    [str(weeks[-1].date()), "Coffee", "Bangkok", "Promotion", "Buy-2-save-20% coffee promotion ran in Bangkok convenience stores this week."],
    [str(weeks[-1].date()), "Energy Drinks", "North", "Supply", "Distributor in Chiang Mai reported a warehouse system outage; deliveries to North stores delayed 5 days."],
    [str(weeks[-2].date()), "RTD Tea", "All", "Competitor", "Competitor brand 'LeafCo' launched a new RTD green tea exclusively online with a 15% launch discount on Shopee and Lazada."],
    [str(weeks[-6].date()), "Water", "South", "Weather", "Heavy rain in the South reduced store footfall for two weeks."],
], columns=["week", "category", "region", "type", "note"])
notes.to_csv("data/market_notes.csv", index=False)
print(df.shape, "rows; latest week", df["week"].max())
