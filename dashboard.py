import pandas as pd
import streamlit as st

st.set_page_config(page_title="Trade Reconciliation System", layout="wide")


# Load data
internal = pd.read_csv("internal_trades.csv")
broker = pd.read_csv("broker_trades.csv")

# Merge
recon = internal.merge(broker, on="TradeID", suffixes=("_internal", "_broker"))

# Match logic
recon["Quantity_match"] = recon["Quantity_internal"] == recon["Quantity_broker"]
recon["Price_match"] = recon["Price_internal"] == recon["Price_broker"]

# Status
recon["status"] = recon["Quantity_match"] & recon["Price_match"]

# ---------------- NEW ADDITIONS ----------------

# Issue Type
def classify(row):
    if not row["Price_match"] and row["Quantity_match"]:
        return "Price Mismatch"
    elif row["Price_match"] and not row["Quantity_match"]:
        return "Quantity Mismatch"
    elif not row["Price_match"] and not row["Quantity_match"]:
        return "Multiple Issues"
    else:
        return "No Issue"

recon["Issue_Type"] = recon.apply(classify, axis=1)

# Risk Level
def risk(row):
    if row["Issue_Type"] == "Multiple Issues":
        return "High"
    elif row["Issue_Type"] in ["Price Mismatch", "Quantity Mismatch"]:
        return "Medium"
    else:
        return "Low"

recon["Risk_Level"] = recon.apply(risk, axis=1)

# Suggested Action
def action(row):
    if row["Issue_Type"] == "Price Mismatch":
        return "Check pricing feed"
    elif row["Issue_Type"] == "Quantity Mismatch":
        return "Verify execution logs"
    elif row["Issue_Type"] == "Multiple Issues":
        return "Escalate issue"
    else:
        return "No action needed"

recon["Suggested_Action"] = recon.apply(action, axis=1)

# ✅ CREATE MISMATCHES (THIS WAS MISSING)
mismatches = recon[~recon["status"]]

# ---------------- KPIs ----------------

total_trades = len(recon)
total_mismatches = len(mismatches)
accuracy = (total_trades - total_mismatches) / total_trades * 100
high_risk = len(recon[recon["Risk_Level"] == "High"])

# ---------------- UI ----------------

st.title("💼 Trade Reconciliation Intelligence System")

# Sidebar Filter
st.sidebar.header("Filters")
instrument = st.sidebar.selectbox(
    "Select Instrument",
    ["All"] + list(recon["Instrument_internal"].unique())
)

if instrument != "All":
    recon = recon[recon["Instrument_internal"] == instrument]
    mismatches = mismatches[mismatches["Instrument_internal"] == instrument]

# KPI Row
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Trades", total_trades)
col2.metric("Mismatches", total_mismatches)
col3.metric("Accuracy %", f"{accuracy:.2f}%")
col4.metric("High Risk", high_risk)

# Alert
if total_mismatches > 5:
    st.error("🚨 High mismatch volume detected!")

# Tabs
tab1, tab2, tab3 = st.tabs(["📊 Overview", "⚠️ Issues", "🔍 Drilldown"])

# Overview
with tab1:
    st.subheader("Mismatch by Instrument")
    pattern = mismatches.groupby("Instrument_internal").size()
    st.bar_chart(pattern)

# Issues
with tab2:
    st.subheader("Issue Breakdown")
    issue_chart = mismatches.groupby("Issue_Type").size()
    st.bar_chart(issue_chart)

    st.subheader("Risk Distribution")
    risk_chart = recon.groupby("Risk_Level").size()
    st.bar_chart(risk_chart)

# Drilldown
with tab3:
    st.subheader("Detailed Mismatches")
    st.dataframe(
        mismatches[[
            "TradeID",
            "Instrument_internal",
            "Issue_Type",
            "Risk_Level",
            "Suggested_Action"
        ]],
        use_container_width=True
    )