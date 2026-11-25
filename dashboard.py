import os
import json
import streamlit as st
import pandas as pd
import plotly.express as px

# PAGE CONFIG
st.set_page_config(
    page_title="AstraMesh Audit Dashboard",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# PROFESSIONAL STYLING (NO EMOJIS)
st.markdown("""
<style>

html, body, [data-testid="stApp"] {
    background-color: #f5f7fa;
    font-family: "Segoe UI", system-ui;
}

.header-title {
    font-size: 28px;
    font-weight: 700;
    color: #1f2937;
}

.header-subtitle {
    font-size: 14px;
    color: #6b7280;
    margin-bottom: 20px;
}

.metric-card {
    background-color: #ffffff;
    border-left: 6px solid #2563eb;
    border-radius: 14px;
    padding: 22px;
    text-align: center;
    box-shadow: 0 10px 25px rgba(0,0,0,0.06);
}

.metric-title {
    font-size: 12px;
    letter-spacing: 1px;
    font-weight: 600;
    color: #6b7280;
}

.metric-value {
    font-size: 32px;
    font-weight: 800;
    color: #1e40af;
    margin-top: 6px;
}

.section-box {
    background-color: #ffffff;
    border-radius: 16px;
    padding: 22px;
    box-shadow: 0 14px 35px rgba(0,0,0,0.06);
}

</style>
""", unsafe_allow_html=True)

# HEADER
st.markdown('<div class="header-title">AstraMesh Zero-Trust Audit Dashboard</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="header-subtitle">Security decision visibility for controlled RAG systems</div>',
    unsafe_allow_html=True
)

st.divider()

# LOAD AUDIT LOGS
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_DIR, "audit_logs.jsonl")

records = []

if os.path.exists(LOG_FILE):
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))
else:
    st.error("Audit log file not found.")
    st.stop()

if not records:
    st.warning("Audit log is empty.")
    st.stop()

df = pd.DataFrame(records)
df = df[df["decision"].isin(["ALLOW", "BLOCK"])]
df = df[["timestamp", "query", "decision"]]

# METRICS
total = len(df)
allowed = len(df[df["decision"] == "ALLOW"])
blocked = len(df[df["decision"] == "BLOCK"])
risk_rate = round((blocked / total) * 100, 2) if total else 0

c1, c2, c3, c4 = st.columns(4)

with c1:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">TOTAL QUERIES</div>
        <div class="metric-value">{total}</div>
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">ALLOWED QUERIES</div>
        <div class="metric-value">{allowed}</div>
    </div>
    """, unsafe_allow_html=True)

with c3:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">BLOCKED QUERIES</div>
        <div class="metric-value">{blocked}</div>
    </div>
    """, unsafe_allow_html=True)

with c4:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">BLOCK RATE (%)</div>
        <div class="metric-value">{risk_rate}</div>
    </div>
    """, unsafe_allow_html=True)

st.divider()

# MAIN CONTENT
left, right = st.columns([2, 3])

# DECISION DISTRIBUTION
with left:
    st.markdown('<div class="section-box">', unsafe_allow_html=True)
    st.subheader("Decision Distribution")

    decision_counts = df["decision"].value_counts().reset_index()
    decision_counts.columns = ["Decision", "Count"]

    fig = px.pie(
        decision_counts,
        names="Decision",
        values="Count",
        hole=0.5,
        color="Decision",
        color_discrete_map={
            "ALLOW": "#2563eb",
            "BLOCK": "#93c5fd"
        }
    )

    fig.update_traces(textinfo="percent+label", textfont_size=13)
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        font_color="#1f2937",
        showlegend=True
    )

    st.plotly_chart(fig, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

# AUDIT TABLE
with right:
    st.markdown('<div class="section-box">', unsafe_allow_html=True)
    st.subheader("Audit Log")

    st.dataframe(
        df.sort_index(ascending=False),
        use_container_width=True,
        height=620
    )

    st.markdown('</div>', unsafe_allow_html=True)
