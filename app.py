"""
app.py  -  VibeCheck AI  |  Cement Plant Dashboard
Member 3 responsibility: dashboard layout, charts, scenario simulator.
Run with:  py -m streamlit run app.py

NOTE: All readings and thresholds are SYNTHETIC / SIMULATED demo data only.
      Illustrative values for a cement plant — not certified operational limits.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from risk_engine import load_data, analyse_dataframe, get_factory_summary, score_single, THRESHOLDS
from recommendations import generate_alerts, generate_all_alerts, alerts_to_dataframe, PRIORITY_MAP

st.set_page_config(
    page_title="VibeCheck AI",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
  [data-testid="stAppViewContainer"] { background: #0d1b2a; color: #e0e6f0; }
  [data-testid="stSidebar"] { background: #112240; }
  .metric-card {
    background: linear-gradient(135deg, #1a2f4e, #0f2035);
    border: 1px solid #1e3a5f; border-radius: 12px;
    padding: 18px 20px; text-align: center; margin-bottom: 8px;
  }
  .metric-card .label { font-size: 0.78rem; color: #7fa8d0; text-transform: uppercase; letter-spacing: 1px; }
  .metric-card .value { font-size: 2rem; font-weight: 700; color: #e0e6f0; }
  .metric-card .sub   { font-size: 0.75rem; color: #5a8ab0; margin-top: 2px; }
  .alert-high   { background:#2d0f0f; border-left:4px solid #ff4444; border-radius:8px; padding:12px; margin:6px 0; }
  .alert-medium { background:#2d1f0a; border-left:4px solid #ffaa00; border-radius:8px; padding:12px; margin:6px 0; }
  .alert-low    { background:#0a2d1a; border-left:4px solid #00cc66; border-radius:8px; padding:12px; margin:6px 0; }
  .section-title { font-size:1.3rem; font-weight:700; color:#4da6ff; margin:18px 0 10px 0; border-bottom:1px solid #1e3a5f; padding-bottom:6px; }
  .synth-note { background:#1a2f4e; border:1px solid #2a4a6e; border-radius:6px; padding:6px 12px; font-size:0.78rem; color:#7fa8d0; margin-bottom:8px; }
  h1 { color: #4da6ff !important; }
  h2, h3 { color: #7fc4fd !important; }
  .stMetric label { color: #7fa8d0 !important; }
</style>
""", unsafe_allow_html=True)

SYNTH = '<div class="synth-note">&#9888; All readings and thresholds are <b>synthetic / simulated demo data</b> only. Illustrative values — not certified operational limits.</div>'

@st.cache_data(show_spinner="Analysing cement plant data...")
def get_analysed_data():
    df = load_data()
    df = analyse_dataframe(df)
    return df

df = get_analysed_data()
summary = get_factory_summary(df)
all_alerts = generate_all_alerts(df)
alerts_df = alerts_to_dataframe(all_alerts)

# ── sidebar ──────────────────────────────────────────────────────────────────
st.sidebar.markdown("## VibeCheck AI")
st.sidebar.markdown("**Cement Plant Early Warning System**")
st.sidebar.markdown("*Check the factory vibes before things go wrong.*")
st.sidebar.markdown("---")

PAGES = [
    "Executive Overview",
    "Machine Health",
    "Inventory Monitoring",
    "Quality Monitoring",
    "Workforce Monitoring",
    "Production Analytics",
    "AI Early Warning Centre",
    "Scenario Simulator",
]
page = st.sidebar.radio("Navigate", PAGES)

st.sidebar.markdown("---")
st.sidebar.markdown("**Dataset** *(synthetic demo data)*")
st.sidebar.markdown(f"Records: `{summary['total_records']}`")
st.sidebar.markdown(f"Equipment units: `{summary['total_machines']}`")
st.sidebar.markdown(f"Anomalies detected: `{summary['anomaly_count']}`")
st.sidebar.markdown("---")
st.sidebar.caption("VibeCheck AI | TCS AI Hackathon 2025")
st.sidebar.caption("All data is synthetic / simulated")

CAT_COLOR = {"HIGH": "#ff4444", "MEDIUM": "#ffaa00", "LOW": "#00cc66"}

def metric_card(label, value, sub=""):
    return (f'<div class="metric-card">'
            f'<div class="label">{label}</div>'
            f'<div class="value">{value}</div>'
            f'<div class="sub">{sub}</div>'
            f'</div>')

def fmt_factors(factors):
    """Format alert_factors list into readable HTML string."""
    if not factors:
        return ""
    parts = [f"<b>{f}</b>: {round(s, 1)}" for f, s in factors if s > 0]
    return " | ".join(parts[:4])

# ── equipment label helper ────────────────────────────────────────────────────
EQ_LABELS = {
    "EQ-101": "Rotary Kiln (EQ-101)",
    "EQ-102": "Cement Ball Mill (EQ-102)",
    "EQ-103": "Raw Mill (EQ-103)",
    "EQ-104": "Coal Mill (EQ-104)",
    "EQ-105": "Clinker Cooler (EQ-105)",
}

# ════════════════════════════════════════════════════════════════════════════
# A. EXECUTIVE OVERVIEW
# ════════════════════════════════════════════════════════════════════════════
if page == "Executive Overview":
    st.markdown("# VibeCheck AI — Cement Plant")
    st.markdown("### *Check the factory vibes before things go wrong.*")
    st.markdown(SYNTH, unsafe_allow_html=True)
    st.markdown("---")

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        st.markdown(metric_card("Equipment Monitored", summary["total_machines"], "active units"), unsafe_allow_html=True)
    with c2:
        eff = summary["avg_efficiency"]
        col = "#00cc66" if eff >= 90 else "#ffaa00" if eff >= 80 else "#ff4444"
        st.markdown(metric_card("Avg Efficiency", f'<span style="color:{col}">{eff}%</span>', "production"), unsafe_allow_html=True)
    with c3:
        st.markdown(metric_card("HIGH Risk Alerts", f'<span style="color:#ff4444">{summary["high_risk_count"]}</span>', "immediate action"), unsafe_allow_html=True)
    with c4:
        st.markdown(metric_card("MEDIUM Risk Alerts", f'<span style="color:#ffaa00">{summary["medium_risk_count"]}</span>', "monitor closely"), unsafe_allow_html=True)
    with c5:
        st.markdown(metric_card("LOW Risk Alerts", f'<span style="color:#00cc66">{summary["low_risk_count"]}</span>', "normal ops"), unsafe_allow_html=True)

    st.markdown("---")
    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown('<div class="section-title">Risk Distribution</div>', unsafe_allow_html=True)
        risk_counts = df["risk_category"].value_counts().reset_index()
        risk_counts.columns = ["Category", "Count"]
        fig = px.pie(risk_counts, names="Category", values="Count",
                     color="Category",
                     color_discrete_map={"HIGH": "#ff4444", "MEDIUM": "#ffaa00", "LOW": "#00cc66"},
                     hole=0.45)
        fig.update_layout(paper_bgcolor="#0d1b2a", plot_bgcolor="#0d1b2a",
                          font_color="#e0e6f0", legend_font_color="#e0e6f0",
                          margin=dict(t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        st.markdown('<div class="section-title">Risk Score Over Time</div>', unsafe_allow_html=True)
        plot_df = df.copy()
        plot_df["label"] = plot_df["machine_id"].map(EQ_LABELS).fillna(plot_df["machine_id"])
        fig2 = px.line(plot_df.sort_values("timestamp"), x="timestamp", y="risk_score",
                       color="label", line_shape="spline")
        fig2.add_hline(y=60, line_dash="dash", line_color="#ff4444", annotation_text="HIGH threshold")
        fig2.add_hline(y=30, line_dash="dash", line_color="#ffaa00", annotation_text="MEDIUM threshold")
        fig2.update_layout(paper_bgcolor="#0d1b2a", plot_bgcolor="#112240",
                           font_color="#e0e6f0", xaxis=dict(gridcolor="#1e3a5f"),
                           yaxis=dict(gridcolor="#1e3a5f"), margin=dict(t=20, b=20),
                           legend_title="Equipment")
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown('<div class="section-title">Equipment Health Snapshot (illustrative synthetic data)</div>', unsafe_allow_html=True)
    snap = df.groupby(["machine_id", "equipment_name"]).agg(
        avg_temp=("temperature", "mean"),
        avg_bearing=("bearing_temperature", "mean"),
        avg_vib=("vibration", "mean"),
        avg_risk=("risk_score", "mean"),
        risk_cat=("risk_category", lambda x: x.mode()[0])
    ).reset_index().round(2)
    snap["Status"] = snap["risk_cat"].map(
        lambda c: {"HIGH": "HIGH", "MEDIUM": "MEDIUM", "LOW": "LOW"}.get(c, c))
    st.dataframe(
        snap.rename(columns={
            "machine_id": "ID", "equipment_name": "Equipment",
            "avg_temp": "Avg Shell Temp (C)", "avg_bearing": "Avg Bearing Temp (C)",
            "avg_vib": "Avg Vibration (mm/s)", "avg_risk": "Avg Risk Score",
            "Status": "Status"
        }).drop(columns=["risk_cat"]),
        use_container_width=True, hide_index=True)


# ════════════════════════════════════════════════════════════════════════════
# B. MACHINE HEALTH
# ════════════════════════════════════════════════════════════════════════════
elif page == "Machine Health":
    st.markdown("# Machine Health Monitoring")
    st.markdown(SYNTH, unsafe_allow_html=True)
    st.markdown("---")

    eq_options = ["All"] + [f"{row['equipment_name']} ({row['machine_id']})"
                             for _, row in df[["machine_id", "equipment_name"]].drop_duplicates().iterrows()]
    eq_sel = st.selectbox("Select Equipment", eq_options)
    if eq_sel == "All":
        mdf = df
    else:
        sel_id = eq_sel.split("(")[-1].rstrip(")")
        mdf = df[df["machine_id"] == sel_id]

    c1, c2, c3, c4 = st.columns(4)
    with c1: st.metric("Avg Shell Temp (C)", f"{mdf['temperature'].mean():.1f}")
    with c2: st.metric("Avg Bearing Temp (C)", f"{mdf['bearing_temperature'].mean():.1f}")
    with c3: st.metric("Avg Vibration (mm/s)", f"{mdf['vibration'].mean():.2f}")
    with c4: st.metric("Avg Motor Current (A)", f"{mdf['motor_current'].mean():.1f}")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown('<div class="section-title">Shell Temperature by Equipment</div>', unsafe_allow_html=True)
        mdf2 = mdf.copy()
        mdf2["label"] = mdf2["machine_id"].map(EQ_LABELS).fillna(mdf2["machine_id"])
        fig = px.box(mdf2, x="label", y="temperature", color="label",
                     color_discrete_sequence=px.colors.qualitative.Bold)
        fig.add_hline(y=THRESHOLDS["temperature"]["warn"], line_dash="dash",
                      line_color="#ffaa00", annotation_text=f"Warn {THRESHOLDS['temperature']['warn']}C")
        fig.add_hline(y=THRESHOLDS["temperature"]["high"], line_dash="dash",
                      line_color="#ff4444", annotation_text=f"High {THRESHOLDS['temperature']['high']}C")
        fig.update_layout(paper_bgcolor="#0d1b2a", plot_bgcolor="#112240",
                          font_color="#e0e6f0", showlegend=False, margin=dict(t=20, b=20),
                          xaxis_title="Equipment")
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        st.markdown('<div class="section-title">Bearing Temperature by Equipment</div>', unsafe_allow_html=True)
        fig2 = px.box(mdf2, x="label", y="bearing_temperature", color="label",
                      color_discrete_sequence=px.colors.qualitative.Bold)
        fig2.add_hline(y=THRESHOLDS["bearing_temperature"]["warn"], line_dash="dash",
                       line_color="#ffaa00", annotation_text=f"Warn {THRESHOLDS['bearing_temperature']['warn']}C")
        fig2.add_hline(y=THRESHOLDS["bearing_temperature"]["high"], line_dash="dash",
                       line_color="#ff4444", annotation_text=f"High {THRESHOLDS['bearing_temperature']['high']}C")
        fig2.update_layout(paper_bgcolor="#0d1b2a", plot_bgcolor="#112240",
                           font_color="#e0e6f0", showlegend=False, margin=dict(t=20, b=20),
                           xaxis_title="Equipment")
        st.plotly_chart(fig2, use_container_width=True)

    col_c, col_d = st.columns(2)
    with col_c:
        st.markdown('<div class="section-title">Vibration by Equipment</div>', unsafe_allow_html=True)
        fig3 = px.box(mdf2, x="label", y="vibration", color="label",
                      color_discrete_sequence=px.colors.qualitative.Bold)
        fig3.add_hline(y=THRESHOLDS["vibration"]["warn"], line_dash="dash",
                       line_color="#ffaa00", annotation_text=f"Warn {THRESHOLDS['vibration']['warn']} mm/s")
        fig3.add_hline(y=THRESHOLDS["vibration"]["high"], line_dash="dash",
                       line_color="#ff4444", annotation_text=f"High {THRESHOLDS['vibration']['high']} mm/s")
        fig3.update_layout(paper_bgcolor="#0d1b2a", plot_bgcolor="#112240",
                           font_color="#e0e6f0", showlegend=False, margin=dict(t=20, b=20),
                           xaxis_title="Equipment")
        st.plotly_chart(fig3, use_container_width=True)

    with col_d:
        st.markdown('<div class="section-title">Motor Current by Equipment</div>', unsafe_allow_html=True)
        fig4 = px.box(mdf2, x="label", y="motor_current", color="label",
                      color_discrete_sequence=px.colors.qualitative.Bold)
        fig4.add_hline(y=THRESHOLDS["motor_current"]["warn"], line_dash="dash",
                       line_color="#ffaa00", annotation_text=f"Warn {THRESHOLDS['motor_current']['warn']} A")
        fig4.add_hline(y=THRESHOLDS["motor_current"]["high"], line_dash="dash",
                       line_color="#ff4444", annotation_text=f"High {THRESHOLDS['motor_current']['high']} A")
        fig4.update_layout(paper_bgcolor="#0d1b2a", plot_bgcolor="#112240",
                           font_color="#e0e6f0", showlegend=False, margin=dict(t=20, b=20),
                           xaxis_title="Equipment")
        st.plotly_chart(fig4, use_container_width=True)

    st.markdown('<div class="section-title">Equipment Status Table (synthetic demo data)</div>', unsafe_allow_html=True)
    status_df = mdf[["machine_id", "equipment_name", "temperature", "bearing_temperature",
                      "vibration", "motor_current", "downtime_hours",
                      "risk_score", "risk_category"]].copy()
    status_df["risk_category"] = status_df["risk_category"].map(
        lambda c: {"HIGH": "HIGH", "MEDIUM": "MEDIUM", "LOW": "LOW"}.get(c, c))
    st.dataframe(status_df.round(2), use_container_width=True, hide_index=True)


# ════════════════════════════════════════════════════════════════════════════
# C. INVENTORY MONITORING
# ════════════════════════════════════════════════════════════════════════════
elif page == "Inventory Monitoring":
    st.markdown("# Inventory Monitoring")
    st.markdown(SYNTH, unsafe_allow_html=True)
    st.markdown("---")

    c1, c2, c3 = st.columns(3)
    with c1: st.metric("Avg Limestone Stock (t)", f"{df['limestone_stock'].mean():.0f}")
    with c2: st.metric("Avg Gypsum Stock (t)", f"{df['gypsum_stock'].mean():.0f}")
    with c3: st.metric("Avg Fuel Stock (t)", f"{df['fuel_stock'].mean():.0f}")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown('<div class="section-title">Limestone Stock Over Time</div>', unsafe_allow_html=True)
        fig = px.line(df.sort_values("timestamp"), x="timestamp", y="limestone_stock",
                      color="equipment_name", line_shape="spline")
        fig.add_hline(y=THRESHOLDS["limestone_stock"]["warn"], line_dash="dash",
                      line_color="#ffaa00", annotation_text=f"Warn {THRESHOLDS['limestone_stock']['warn']}t")
        fig.add_hline(y=THRESHOLDS["limestone_stock"]["high"], line_dash="dash",
                      line_color="#ff4444", annotation_text=f"Critical {THRESHOLDS['limestone_stock']['high']}t")
        fig.update_layout(paper_bgcolor="#0d1b2a", plot_bgcolor="#112240",
                          font_color="#e0e6f0", margin=dict(t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        st.markdown('<div class="section-title">Gypsum & Fuel Stock Over Time</div>', unsafe_allow_html=True)
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=df["timestamp"], y=df["gypsum_stock"],
                                  mode="lines", name="Gypsum (t)", line=dict(color="#4da6ff")))
        fig2.add_trace(go.Scatter(x=df["timestamp"], y=df["fuel_stock"],
                                  mode="lines", name="Fuel (t)", line=dict(color="#ffaa00")))
        fig2.add_hline(y=THRESHOLDS["gypsum_stock"]["warn"], line_dash="dash",
                       line_color="#4da6ff", annotation_text=f"Gypsum warn {THRESHOLDS['gypsum_stock']['warn']}t")
        fig2.add_hline(y=THRESHOLDS["fuel_stock"]["warn"], line_dash="dash",
                       line_color="#ffaa00", annotation_text=f"Fuel warn {THRESHOLDS['fuel_stock']['warn']}t")
        fig2.update_layout(paper_bgcolor="#0d1b2a", plot_bgcolor="#112240",
                           font_color="#e0e6f0", margin=dict(t=20, b=20))
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown('<div class="section-title">Inventory Alerts</div>', unsafe_allow_html=True)
    inv_alerts = alerts_df[alerts_df["area"] == "Inventory"] if not alerts_df.empty else pd.DataFrame()
    if inv_alerts.empty:
        st.success("All inventory levels within safe limits.")
    else:
        for _, row in inv_alerts.iterrows():
            css = "alert-high" if row["risk_category"] == "HIGH" else "alert-medium"
            factors_html = fmt_factors(row.get("alert_factors", []))
            st.markdown(
                f'<div class="{css}"><b>[{row["priority"]}] {row["equipment_name"]} ({row["machine_id"]}) — {row["area"]}</b>'
                f'<br><small>&#9888; <b>Why:</b> {row["reason"]}</small>'
                f'<br>{"<small>&#128202; <b>Inventory factors:</b> " + factors_html + "</small><br>" if factors_html else ""}'
                f'&#128736; <b>Action:</b> {row["action"]}</div>',
                unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════════════
# D. QUALITY MONITORING
# ════════════════════════════════════════════════════════════════════════════
elif page == "Quality Monitoring":
    st.markdown("# Quality Monitoring")
    st.markdown(SYNTH, unsafe_allow_html=True)
    st.markdown("---")

    c1, c2, c3 = st.columns(3)
    with c1: st.metric("Avg Blaine Fineness (cm2/g)", f"{df['blaine_fineness'].mean():.0f}")
    with c2: st.metric("Avg Compressive Strength (MPa)", f"{df['compressive_strength_index'].mean():.1f}")
    with c3: st.metric("Avg Off-Spec Rate (%)", f"{df['defect_rate'].mean():.2f}")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown('<div class="section-title">Blaine Fineness Trend</div>', unsafe_allow_html=True)
        fig = px.line(df.sort_values("timestamp"), x="timestamp", y="blaine_fineness",
                      color="equipment_name", line_shape="spline")
        fig.add_hline(y=THRESHOLDS["blaine_fineness"]["warn"], line_dash="dash",
                      line_color="#ffaa00", annotation_text=f"Min {THRESHOLDS['blaine_fineness']['warn']} cm2/g")
        fig.add_hline(y=THRESHOLDS["blaine_fineness"]["high"], line_dash="dash",
                      line_color="#ff4444", annotation_text=f"Critical {THRESHOLDS['blaine_fineness']['high']} cm2/g")
        fig.update_layout(paper_bgcolor="#0d1b2a", plot_bgcolor="#112240",
                          font_color="#e0e6f0", margin=dict(t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        st.markdown('<div class="section-title">Compressive Strength Index Trend</div>', unsafe_allow_html=True)
        fig2 = px.line(df.sort_values("timestamp"), x="timestamp", y="compressive_strength_index",
                       color="equipment_name", line_shape="spline")
        fig2.add_hline(y=THRESHOLDS["compressive_strength_index"]["warn"], line_dash="dash",
                       line_color="#ffaa00", annotation_text=f"Min {THRESHOLDS['compressive_strength_index']['warn']} MPa")
        fig2.add_hline(y=THRESHOLDS["compressive_strength_index"]["high"], line_dash="dash",
                       line_color="#ff4444", annotation_text=f"Critical {THRESHOLDS['compressive_strength_index']['high']} MPa")
        fig2.update_layout(paper_bgcolor="#0d1b2a", plot_bgcolor="#112240",
                           font_color="#e0e6f0", margin=dict(t=20, b=20))
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown('<div class="section-title">Off-Spec Rate Trend</div>', unsafe_allow_html=True)
    fig3 = px.line(df.sort_values("timestamp"), x="timestamp", y="defect_rate",
                   color="equipment_name", line_shape="spline")
    fig3.add_hline(y=THRESHOLDS["defect_rate"]["warn"], line_dash="dash",
                   line_color="#ffaa00", annotation_text=f"Warn {THRESHOLDS['defect_rate']['warn']}%")
    fig3.add_hline(y=THRESHOLDS["defect_rate"]["high"], line_dash="dash",
                   line_color="#ff4444", annotation_text=f"High {THRESHOLDS['defect_rate']['high']}%")
    fig3.update_layout(paper_bgcolor="#0d1b2a", plot_bgcolor="#112240",
                       font_color="#e0e6f0", margin=dict(t=20, b=20))
    st.plotly_chart(fig3, use_container_width=True)

    st.markdown('<div class="section-title">Quality Alerts</div>', unsafe_allow_html=True)
    q_alerts = alerts_df[alerts_df["area"] == "Quality"] if not alerts_df.empty else pd.DataFrame()
    if q_alerts.empty:
        st.success("Cement quality indicators within acceptable limits.")
    else:
        for _, row in q_alerts.iterrows():
            css = "alert-high" if row["risk_category"] == "HIGH" else "alert-medium"
            factors_html = fmt_factors(row.get("alert_factors", []))
            st.markdown(
                f'<div class="{css}"><b>[{row["priority"]}] {row["equipment_name"]} ({row["machine_id"]}) | Score: {row["risk_score"]}</b>'
                f'<br><small>&#9888; <b>Why:</b> {row["reason"]}</small>'
                f'<br>{"<small>&#128202; <b>Quality factors:</b> " + factors_html + "</small><br>" if factors_html else ""}'
                f'&#128736; <b>Action:</b> {row["action"]}</div>',
                unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════════════
# E. WORKFORCE MONITORING
# ════════════════════════════════════════════════════════════════════════════
elif page == "Workforce Monitoring":
    st.markdown("# Workforce Monitoring")
    st.markdown(SYNTH, unsafe_allow_html=True)
    st.markdown("---")

    df["worker_shortage"] = df["workers_required"] - df["workers_available"]
    c1, c2, c3 = st.columns(3)
    with c1: st.metric("Avg Operators Available", f"{df['workers_available'].mean():.1f}")
    with c2: st.metric("Operators Required", "25 per shift")
    with c3:
        shortage_alerts = int((df["worker_shortage"] >= THRESHOLDS["worker_shortage"]["warn"]).sum())
        st.metric("Shortage Alerts", shortage_alerts)

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown('<div class="section-title">Operators Available vs Required</div>', unsafe_allow_html=True)
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df["timestamp"], y=df["workers_available"],
                                 mode="lines", name="Available", line=dict(color="#4da6ff")))
        fig.add_trace(go.Scatter(x=df["timestamp"], y=df["workers_required"],
                                 mode="lines", name="Required", line=dict(color="#ff4444", dash="dash")))
        fig.update_layout(paper_bgcolor="#0d1b2a", plot_bgcolor="#112240",
                          font_color="#e0e6f0", margin=dict(t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        st.markdown('<div class="section-title">Avg Operator Shortage by Equipment</div>', unsafe_allow_html=True)
        wf = df.groupby("equipment_name")["worker_shortage"].mean().reset_index()
        fig2 = px.bar(wf, x="equipment_name", y="worker_shortage",
                      color="worker_shortage",
                      color_continuous_scale=["#00cc66", "#ffaa00", "#ff4444"])
        fig2.update_layout(paper_bgcolor="#0d1b2a", plot_bgcolor="#112240",
                           font_color="#e0e6f0", margin=dict(t=20, b=20),
                           xaxis_title="Equipment")
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown('<div class="section-title">Workforce Alerts</div>', unsafe_allow_html=True)
    wf_alerts = alerts_df[alerts_df["area"] == "Workforce"] if not alerts_df.empty else pd.DataFrame()
    if wf_alerts.empty:
        st.success("Workforce levels are adequate.")
    else:
        for _, row in wf_alerts.iterrows():
            css = "alert-high" if row["risk_category"] == "HIGH" else "alert-medium"
            factors_html = fmt_factors(row.get("alert_factors", []))
            st.markdown(
                f'<div class="{css}"><b>[{row["priority"]}] {row["equipment_name"]} ({row["machine_id"]})</b>'
                f'<br><small>&#9888; <b>Why:</b> {row["reason"]}</small>'
                f'<br>{"<small>&#128202; <b>Staffing factors:</b> " + factors_html + "</small><br>" if factors_html else ""}'
                f'&#128736; <b>Action:</b> {row["action"]}</div>',
                unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════════════
# F. PRODUCTION ANALYTICS
# ════════════════════════════════════════════════════════════════════════════
elif page == "Production Analytics":
    st.markdown("# Production Analytics")
    st.markdown(SYNTH, unsafe_allow_html=True)
    st.markdown("---")

    c1, c2, c3, c4 = st.columns(4)
    with c1: st.metric("Avg Production Efficiency", f"{df['production_efficiency'].mean():.1f}%")
    with c2: st.metric("Avg Clinker Output (t/shift)", f"{df['actual_production'].mean():.0f}")
    with c3: st.metric("Avg Cement Output (t/shift)", f"{df['cement_output'].mean():.0f}")
    with c4: st.metric("Avg Demand Change", f"{df['demand_change_pct'].mean():.1f}%")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown('<div class="section-title">Clinker: Target vs Actual (t/shift)</div>', unsafe_allow_html=True)
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df["timestamp"], y=df["production_target"],
                                 mode="lines", name="Target", line=dict(color="#4da6ff", dash="dash")))
        fig.add_trace(go.Scatter(x=df["timestamp"], y=df["actual_production"],
                                 mode="lines", name="Actual Clinker", line=dict(color="#00cc66")))
        fig.update_layout(paper_bgcolor="#0d1b2a", plot_bgcolor="#112240",
                          font_color="#e0e6f0", margin=dict(t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        st.markdown('<div class="section-title">Cement Demand Change % Over Time</div>', unsafe_allow_html=True)
        fig2 = px.bar(df.sort_values("timestamp"), x="timestamp", y="demand_change_pct",
                      color="demand_change_pct",
                      color_continuous_scale=["#00cc66", "#ffaa00", "#ff4444"])
        fig2.add_hline(y=THRESHOLDS["demand_change_pct"]["warn"], line_dash="dash",
                       line_color="#ffaa00", annotation_text=f"Warn {THRESHOLDS['demand_change_pct']['warn']}%")
        fig2.add_hline(y=THRESHOLDS["demand_change_pct"]["high"], line_dash="dash",
                       line_color="#ff4444", annotation_text=f"High {THRESHOLDS['demand_change_pct']['high']}%")
        fig2.update_layout(paper_bgcolor="#0d1b2a", plot_bgcolor="#112240",
                           font_color="#e0e6f0", margin=dict(t=20, b=20))
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown('<div class="section-title">Production Efficiency by Equipment</div>', unsafe_allow_html=True)
    eff_df = df.groupby("equipment_name")["production_efficiency"].mean().reset_index().round(2)
    fig3 = px.bar(eff_df, x="equipment_name", y="production_efficiency",
                  color="production_efficiency",
                  color_continuous_scale=["#ff4444", "#ffaa00", "#00cc66"],
                  range_color=[70, 105])
    fig3.add_hline(y=THRESHOLDS["production_eff"]["warn"], line_dash="dash",
                   line_color="#ffaa00", annotation_text=f"Target {THRESHOLDS['production_eff']['warn']}%")
    fig3.update_layout(paper_bgcolor="#0d1b2a", plot_bgcolor="#112240",
                       font_color="#e0e6f0", margin=dict(t=20, b=20),
                       xaxis_title="Equipment")
    st.plotly_chart(fig3, use_container_width=True)


# ════════════════════════════════════════════════════════════════════════════
# G. AI EARLY WARNING CENTRE
# ════════════════════════════════════════════════════════════════════════════
elif page == "AI Early Warning Centre":
    st.markdown("# AI Early Warning Centre")
    st.markdown("> *Powered by Isolation Forest anomaly detection + rule-based risk scoring.*")
    st.markdown(SYNTH, unsafe_allow_html=True)
    st.markdown("---")

    with st.expander("How alerts are generated — click to expand", expanded=False):
        st.markdown("""
**Why can there be more alerts than dataset records?**
Each dataset record is one equipment reading at one point in time.
A single reading can trigger *multiple* independent rules simultaneously
(e.g. high bearing temperature AND high vibration = two separate alerts,
each with its own cement-specific action).
After generating all rule matches, alerts are **deduplicated** so each
equipment unit shows at most one alert per issue type — the worst-case
reading for that equipment is kept.

**Contributing factors are scoped per alert type:**
- Machine alerts show: Shell Temp, Bearing Temp, Vibration, Motor Current, Downtime
- Inventory alerts show: Limestone Stock, Gypsum Stock, Fuel Stock
- Quality alerts show: Blaine Fineness, Compressive Strength, Off-Spec Rate
- Workforce alerts show: Operator availability vs requirement
- Production alerts show: Demand Surge, Production Efficiency

**Priority is always consistent with risk category:**
| Risk Category | Alert Priority | Meaning |
|---|---|---|
| HIGH | IMMEDIATE | Act now — production at risk |
| MEDIUM | URGENT | Investigate within the shift |
| LOW | MONITOR | Watch — no immediate action needed |

**Data notice:** All readings are *synthetic / simulated* demo data.
Thresholds are illustrative only — not certified operational limits.
IsolationForest flags statistical outliers — not guaranteed failures.
        """)

    if alerts_df.empty:
        st.success("No active warnings. Cement plant is operating normally.")
    else:
        imm = alerts_df[alerts_df["priority"] == "IMMEDIATE"]
        urg = alerts_df[alerts_df["priority"] == "URGENT"]
        mon = alerts_df[alerts_df["priority"] == "MONITOR"]
        col_a, col_b, col_c, col_d = st.columns(4)
        with col_a: st.markdown(metric_card("IMMEDIATE", len(imm), "HIGH risk — act now"), unsafe_allow_html=True)
        with col_b: st.markdown(metric_card("URGENT", len(urg), "MEDIUM risk — this shift"), unsafe_allow_html=True)
        with col_c: st.markdown(metric_card("MONITOR", len(mon), "LOW risk — watch"), unsafe_allow_html=True)
        with col_d: st.markdown(metric_card("Total Unique Alerts", len(alerts_df), "deduplicated"), unsafe_allow_html=True)

        st.markdown("---")

        fc1, fc2, fc3 = st.columns(3)
        with fc1:
            priority_filter = st.selectbox("Filter by Priority", ["All", "IMMEDIATE", "URGENT", "MONITOR"])
        with fc2:
            area_filter = st.selectbox("Filter by Area", ["All"] + sorted(alerts_df["area"].unique().tolist()))
        with fc3:
            eq_list = sorted(alerts_df["equipment_name"].unique().tolist()) if "equipment_name" in alerts_df.columns else []
            eq_filter = st.selectbox("Filter by Equipment", ["All"] + eq_list)

        filtered = alerts_df.copy()
        if priority_filter != "All":
            filtered = filtered[filtered["priority"] == priority_filter]
        if area_filter != "All":
            filtered = filtered[filtered["area"] == area_filter]
        if eq_filter != "All" and "equipment_name" in filtered.columns:
            filtered = filtered[filtered["equipment_name"] == eq_filter]

        order_map = {"IMMEDIATE": 0, "URGENT": 1, "MONITOR": 2}
        filtered = filtered.copy()
        filtered["_ord"] = filtered["priority"].map(order_map)
        filtered = filtered.sort_values(["_ord", "risk_score"], ascending=[True, False]).drop(columns="_ord")

        st.markdown(f"**Showing {len(filtered)} alert(s)** — *Synthetic demo data only*")
        st.markdown("")

        for _, row in filtered.iterrows():
            cat  = row["risk_category"]
            pri  = row["priority"]
            css  = "alert-high" if cat == "HIGH" else ("alert-medium" if cat == "MEDIUM" else "alert-low")
            icon = "HIGH" if cat == "HIGH" else ("MEDIUM" if cat == "MEDIUM" else "LOW")
            eq_name = row.get("equipment_name", row["machine_id"])

            factors_html = ""
            raw_factors = row.get("alert_factors", [])
            if raw_factors:
                try:
                    flist = raw_factors if isinstance(raw_factors, list) else eval(str(raw_factors))
                    ftext = fmt_factors(flist)
                    if ftext:
                        area = row["area"]
                        label = ("Machine factors" if "Machine" in area
                                 else "Inventory factors" if area == "Inventory"
                                 else "Quality factors" if area == "Quality"
                                 else "Staffing factors" if area == "Workforce"
                                 else "Production factors")
                        factors_html = f'<br><small>&#128202; <b>{label}:</b> {ftext}</small>'
                except Exception:
                    pass

            st.markdown(
                f'<div class="{css}">'
                f'<b>[{pri}] [{icon}] {eq_name} ({row["machine_id"]}) — {row["area"]}</b>'
                f' | Risk Score: <b>{row["risk_score"]}</b>'
                f'{factors_html}'
                f'<br><small>&#9888; <b>Why:</b> {row["reason"]}</small>'
                f'<br>&#128736; <b>Recommended Action:</b> {row["action"]}'
                f'</div>',
                unsafe_allow_html=True,
            )

        st.markdown("---")
        st.markdown('<div class="section-title">Alert Distribution by Area</div>', unsafe_allow_html=True)
        area_counts = alerts_df["area"].value_counts().reset_index()
        area_counts.columns = ["Area", "Count"]
        fig = px.bar(area_counts, x="Area", y="Count", color="Count",
                     color_continuous_scale=["#00cc66", "#ffaa00", "#ff4444"])
        fig.update_layout(paper_bgcolor="#0d1b2a", plot_bgcolor="#112240",
                          font_color="#e0e6f0", margin=dict(t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)


# ════════════════════════════════════════════════════════════════════════════
# H. SCENARIO SIMULATOR
# ════════════════════════════════════════════════════════════════════════════
elif page == "Scenario Simulator":
    st.markdown("# Scenario Simulator")
    st.markdown("> Adjust cement plant parameters and instantly see the risk score, category, contributing factors and recommended actions.")
    st.markdown(SYNTH, unsafe_allow_html=True)
    st.markdown("---")

    SCENARIOS = {
        "Custom (manual)": None,
        "Scenario 1 - Normal Operations":       dict(temp=180, bear=65, vib=2.5, cur=120, ls=1500, gy=200, fu=300, bl=3400, cs=42, def_=3.0, wk=24, dc=5),
        "Scenario 2 - Kiln Overheating":        dict(temp=340, bear=65, vib=2.5, cur=120, ls=1500, gy=200, fu=300, bl=3400, cs=42, def_=3.0, wk=24, dc=5),
        "Scenario 3 - Bearing Failure Risk":    dict(temp=180, bear=105, vib=6.5, cur=120, ls=1500, gy=200, fu=300, bl=3400, cs=42, def_=3.0, wk=24, dc=5),
        "Scenario 4 - Limestone Shortage":      dict(temp=180, bear=65, vib=2.5, cur=120, ls=60, gy=200, fu=300, bl=3400, cs=42, def_=3.0, wk=24, dc=5),
        "Scenario 5 - Cement Quality Drop":     dict(temp=180, bear=65, vib=2.5, cur=120, ls=1500, gy=200, fu=300, bl=2750, cs=29, def_=18.0, wk=24, dc=5),
    }

    chosen = st.selectbox("Load a Demo Scenario", list(SCENARIOS.keys()))
    preset = SCENARIOS[chosen]
    d = preset if preset else SCENARIOS["Scenario 1 - Normal Operations"]

    st.markdown("### Adjust Parameters")
    col1, col2, col3 = st.columns(3)
    with col1:
        temp  = st.slider("Shell/Process Temp (C)",  80.0,  420.0, float(d["temp"]),  1.0)
        bear  = st.slider("Bearing Temp (C)",         40.0,  140.0, float(d["bear"]),  0.5)
        vib   = st.slider("Vibration (mm/s)",          0.5,   12.0, float(d["vib"]),   0.1)
        cur   = st.slider("Motor Current (A)",         60.0,  250.0, float(d["cur"]),   1.0)
    with col2:
        ls    = st.slider("Limestone Stock (t)",       10.0, 3000.0, float(d["ls"]),   10.0)
        gy    = st.slider("Gypsum Stock (t)",           2.0,  400.0, float(d["gy"]),    2.0)
        fu    = st.slider("Fuel Stock (t)",             5.0,  600.0, float(d["fu"]),    5.0)
    with col3:
        bl    = st.slider("Blaine Fineness (cm2/g)", 2400.0, 4200.0, float(d["bl"]),  50.0)
        cs    = st.slider("Compressive Strength (MPa)", 20.0, 60.0,  float(d["cs"]),   0.5)
        def_  = st.slider("Off-Spec Rate (%)",           0.5,  30.0, float(d["def_"]), 0.5)
        wk    = st.slider("Operators Available",          5,    30,   int(d["wk"]),      1)
        dc    = st.slider("Demand Change (%)",          -10.0,  80.0, float(d["dc"]),   1.0)

    result = score_single(
        temperature=temp, bearing_temperature=bear, vibration=vib,
        motor_current=cur, limestone_stock=ls, gypsum_stock=gy,
        fuel_stock=fu, blaine_fineness=bl,
        compressive_strength_index=cs, defect_rate=def_,
        workers_available=wk, demand_change_pct=dc,
    )

    score = result["risk_score"]
    cat   = result["risk_category"]
    color = CAT_COLOR.get(cat, "#aaa")

    st.markdown("---")
    st.markdown("### Live Risk Assessment")
    m1, m2, m3 = st.columns(3)
    with m1:
        st.markdown(metric_card("Risk Score", f'<span style="color:{color}">{score}</span>', "out of 100 (synthetic)"),
                    unsafe_allow_html=True)
    with m2:
        st.markdown(metric_card("Risk Category", f'<span style="color:{color}">{cat}</span>', "classification"),
                    unsafe_allow_html=True)
    with m3:
        top = result["top_factors"][0][0] if result["top_factors"] else "—"
        st.markdown(metric_card("Top Risk Factor", top, "primary driver"), unsafe_allow_html=True)

    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        title={"text": "Risk Score (illustrative)", "font": {"color": "#e0e6f0"}},
        gauge={
            "axis": {"range": [0, 100], "tickcolor": "#e0e6f0"},
            "bar":  {"color": color},
            "steps": [
                {"range": [0,  30], "color": "#0a2d1a"},
                {"range": [30, 60], "color": "#2d1f0a"},
                {"range": [60, 100], "color": "#2d0f0f"},
            ],
            "threshold": {"line": {"color": color, "width": 4}, "value": score},
        },
        number={"font": {"color": color}},
    ))
    fig.update_layout(paper_bgcolor="#0d1b2a", font_color="#e0e6f0",
                      height=280, margin=dict(t=30, b=10))
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("### Factor Breakdown (all domains)")
    factors = result["factor_scores"]
    fdf = pd.DataFrame({"Factor": list(factors.keys()), "Score": list(factors.values())})
    fig2 = px.bar(fdf.sort_values("Score", ascending=True), x="Score", y="Factor",
                  orientation="h", color="Score",
                  color_continuous_scale=["#00cc66", "#ffaa00", "#ff4444"],
                  range_color=[0, 100])
    fig2.update_layout(paper_bgcolor="#0d1b2a", plot_bgcolor="#112240",
                       font_color="#e0e6f0", margin=dict(t=10, b=10), height=420)
    st.plotly_chart(fig2, use_container_width=True)

    st.markdown("### Recommended Actions")
    sim_row = pd.Series({
        "temperature": temp, "bearing_temperature": bear,
        "vibration": vib, "motor_current": cur,
        "limestone_stock": ls, "gypsum_stock": gy, "fuel_stock": fu,
        "blaine_fineness": bl, "compressive_strength_index": cs,
        "defect_rate": def_, "workers_available": wk, "workers_required": 25,
        "demand_change_pct": dc, "production_target": 500,
        "actual_production": 480, "downtime_hours": 1.0,
        "operating_hours": 1000, "worker_shortage": 25 - wk,
        "production_efficiency": 480 / 500 * 100,
    })
    sim_alerts = generate_alerts(sim_row, machine_id="SIM", equipment_name="Simulator")
    if not sim_alerts:
        st.success("All parameters within safe limits. No actions required.")
    else:
        for a in sim_alerts:
            css  = "alert-high" if a["risk_category"] == "HIGH" else (
                   "alert-medium" if a["risk_category"] == "MEDIUM" else "alert-low")
            ftext = fmt_factors(a.get("alert_factors", []))
            area  = a["area"]
            flabel = ("Machine factors" if "Machine" in area
                      else "Inventory factors" if area == "Inventory"
                      else "Quality factors" if area == "Quality"
                      else "Staffing factors" if area == "Workforce"
                      else "Production factors")
            factors_html = f'<br><small>&#128202; <b>{flabel}:</b> {ftext}</small>' if ftext else ""
            st.markdown(
                f'<div class="{css}">'
                f'<b>[{a["priority"]}] {a["area"]}</b>'
                f'{factors_html}'
                f'<br><small>&#9888; <b>Why:</b> {a["reason"]}</small>'
                f'<br>&#128736; <b>Action:</b> {a["action"]}'
                f'</div>',
                unsafe_allow_html=True,
            )
