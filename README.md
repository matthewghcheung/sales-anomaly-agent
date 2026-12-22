# Weekly Sales Anomaly Agent

An AI agent that investigates the latest week's beverage sales, finds what changed and why, and writes a short brief for the commercial team with actions and owners.

**Live demo:** [add your Streamlit link here](https://matthew-sales-anomaly-agent.streamlit.app/)

It mirrors weekly performance reviews I ran for FMCG clients at Kantar Worldpanel and Hypertrade, and the real-time trigger analytics I led at True Digital Group. Here, an agent does the first pass of the investigation automatically.

## How the agent works

Claude (Anthropic API, tool use) is given five analysis tools and decides for itself which to call next:

| Tool | What it does |
|---|---|
| `get_overview` | Latest week vs. 8-week average, by category |
| `find_anomalies` | Category × region × channel cells with unusual changes (z-score) |
| `drill_down` | Breaks a change down by region or channel |
| `check_drivers` | Promotion share and store availability vs. baseline |
| `search_market_notes` | Field notes on promotions, supply and competitors |

It loops (call a tool → read the result → decide the next step) until it has enough evidence, then writes a brief that separates confirmed facts from hypotheses and rates its confidence. The app shows every step, so the reasoning can be checked.

## Data

`data/weekly_sales.csv` is **synthetic**: 52 weeks × 4 regions × 4 categories × 4 channels (3,328 rows), made by `data/generate_data.py`. The latest week has three planted issues for the agent to find:

1. A promotion-driven coffee spike in Bangkok convenience stores
2. An energy-drink drop in the North caused by a distribution (supply) failure
3. An RTD tea decline online across all regions after a competitor's online launch

## Run it

```
pip install -r requirements.txt
export ANTHROPIC_API_KEY=your-key
streamlit run app.py
```

Without an API key, the app shows the anomaly table only.

Author: Matthew Cheung
