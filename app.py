"""Streamlit app for the weekly sales anomaly agent. Run: streamlit run app.py"""
import os

import pandas as pd
import streamlit as st

from agent.loop import run_agent
from agent.tools import SALES, find_anomalies, get_overview

st.set_page_config(page_title="Weekly Sales Anomaly Agent", page_icon="📈", layout="wide")


def get_api_key():
    try:
        return st.secrets.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")
    except Exception:
        return os.environ.get("ANTHROPIC_API_KEY")


st.title("Weekly Sales Anomaly Agent")
st.caption("An AI agent that investigates this week's beverage sales, finds what changed and why, "
           "and writes a brief for the commercial team. Synthetic demo data. Built by Matthew Cheung.")

overview = get_overview()
c1, c2, c3 = st.columns(3)
c1.metric("Latest week", overview["latest_week"])
c2.metric("Sales (THB)", f"{overview['total_latest_thb']:,.0f}",
          f"{100 * (overview['total_latest_thb'] / overview['total_baseline_thb'] - 1):+.1f}% vs 8-wk avg")
c3.metric("Rows of data", f"{len(SALES):,}")

with st.expander("How it works"):
    st.markdown("""
1. Claude gets five analysis tools: overview, anomaly detection, drill-down, driver check
   (promotion and store availability) and a market-notes search.
2. It decides which tool to call next based on what it has found, step by step.
3. It writes a short brief that separates confirmed facts from hypotheses, with actions and owners.
""")

if st.button("Run this week's check", type="primary"):
    key = get_api_key()
    if not key:
        st.warning("No Anthropic API key set. Showing the anomaly table only.")
        st.dataframe(pd.DataFrame(find_anomalies()))
        st.stop()
    import anthropic
    client = anthropic.Anthropic(api_key=key)
    steps_box = st.container(border=True)
    steps_box.markdown("**Agent steps**")

    def show(step):
        args = ", ".join(f"{k}={v!r}" for k, v in step["input"].items())
        with steps_box.expander(f"{step['tool']}({args})"):
            st.json(step["output"])

    with st.spinner("Agent is investigating..."):
        brief, trace = run_agent(client, on_step=show)
    st.subheader("Brief for the commercial team")
    st.markdown(brief)
    st.caption(f"{len(trace)} tool calls")
