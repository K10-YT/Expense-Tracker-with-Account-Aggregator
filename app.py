import os
import json
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from transpiler import query_aa
from nlp_engine import natural_language_to_query

# 1. Page Configuration
st.set_page_config(
    page_title="FinTranspile | AA Intelligence",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 2. Apple x Razorpay 'Fix My Itch' Theme Styling (CSS Injection)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    /* Global Background & Typography */
    html, body, [class*="css"] {
        font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Inter", sans-serif;
        background-color: #0A0D14 !important;
        color: #F1F5F9 !important;
        letter-spacing: -0.01em;
    }

    /* Top Header Bar */
    .hero-container {
        padding: 32px 0 24px 0;
        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
        margin-bottom: 28px;
    }
    .hero-badge {
        display: inline-flex;
        align-items: center;
        background: rgba(59, 130, 246, 0.1);
        border: 1px solid rgba(59, 130, 246, 0.25);
        color: #60A5FA;
        padding: 4px 12px;
        border-radius: 9999px;
        font-size: 11px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 12px;
    }
    .hero-title {
        font-size: 2.2rem;
        font-weight: 700;
        letter-spacing: -0.03em;
        background: linear-gradient(135deg, #FFFFFF 30%, #94A3B8 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
        line-height: 1.2;
    }
    .hero-subtitle {
        color: #94A3B8;
        font-size: 0.95rem;
        margin-top: 6px;
        font-weight: 400;
    }

    /* Metric Cards */
    .metric-card {
        background: #111622;
        border: 1px solid rgba(255, 255, 255, 0.07);
        border-radius: 14px;
        padding: 20px;
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    .metric-card:hover {
        border-color: rgba(59, 130, 246, 0.4);
    }
    .metric-label {
        font-size: 11px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #64748B;
        margin-bottom: 8px;
    }
    .metric-value {
        font-size: 1.8rem;
        font-weight: 700;
        color: #F8FAFC;
        letter-spacing: -0.03em;
    }
    .metric-sub {
        font-size: 12px;
        color: #38BDF8;
        margin-top: 4px;
    }

    /* Custom Input Box */
    .stTextInput > div > div > input {
        background-color: #111622 !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 10px !important;
        color: #F8FAFC !important;
        padding: 12px 16px !important;
        font-size: 0.95rem !important;
    }
    .stTextInput > div > div > input:focus {
        border-color: #3B82F6 !important;
        box-shadow: 0 0 0 1px #3B82F6 !important;
    }

    /* Buttons */
    .stButton > button {
        background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%) !important;
        color: #FFFFFF !important;
        border: 1px solid rgba(255, 255, 255, 0.15) !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        padding: 12px 24px !important;
        letter-spacing: -0.01em !important;
        transition: all 0.2s ease !important;
    }
    .stButton > button:hover {
        opacity: 0.9;
        transform: translateY(-1px);
        box-shadow: 0 4px 14px rgba(37, 99, 235, 0.35);
    }

    /* Anomaly Banner */
    .anomaly-banner {
        background: rgba(239, 68, 68, 0.07);
        border: 1px solid rgba(239, 68, 68, 0.25);
        border-radius: 12px;
        padding: 16px 20px;
        margin: 20px 0;
    }
    .anomaly-title {
        color: #F87171;
        font-size: 0.9rem;
        font-weight: 600;
        display: flex;
        align-items: center;
        gap: 8px;
    }

    /* Radio / Tabs */
    .stRadio [role="radiogroup"] {
        background: #111622;
        padding: 4px;
        border-radius: 10px;
        border: 1px solid rgba(255, 255, 255, 0.06);
    }

    /* Clean Streamlit Table */
    [data-testid="stDataFrame"] {
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        overflow: hidden;
    }
</style>
""", unsafe_allow_html=True)

# 3. Header Section
st.markdown("""
<div class="hero-container">
    <div class="hero-badge">ACCOUNT AGGREGATOR TRANSPILER</div>
    <div class="hero-title">Financial Intelligence Engine</div>
    <div class="hero-subtitle">Unified transaction transpilation across SBI and IOB with Z-Score statistical anomaly detection.</div>
</div>
""", unsafe_allow_html=True)

# 4. Load Data
data_file = "real_aa_data.json" if os.path.exists("real_aa_data.json") else "sample_aa.json"
with open(data_file, "r", encoding="utf-8") as f:
    raw_payload = json.load(f)

total_in_vault = len(raw_payload.get("Account", {}).get("Transactions", {}).get("Transaction", []))

# 5. Query Input Section
col_left, col_right = st.columns([3, 1])

with col_left:
    input_mode = st.radio(
        "Mode Selection",
        ["Natural Language (Plain English)", "Raw Transpiler Query"],
        horizontal=True,
        label_visibility="collapsed"
    )

    if input_mode == "Natural Language (Plain English)":
        user_input = st.text_input(
            "Search Command",
            value="Show my debit spends above 200 in SBI",
            placeholder="e.g. Show IOB spends over 100, or Show all debits",
            label_visibility="collapsed"
        )
        final_query = natural_language_to_query(user_input)
    else:
        final_query = st.text_input(
            "Raw Query",
            value="GET merchant, amount, bank, txnTimestamp FROM transactions WHERE type = 'DEBIT' AND amount > 200",
            label_visibility="collapsed"
        )

with col_right:
    run_btn = st.button("Transpile & Execute", use_container_width=True)

# Show translated AST query in sleek badge
st.markdown(f"""
<div style="font-size: 12px; color: #64748B; margin-bottom: 24px; display: flex; align-items: center; gap: 8px;">
    <span style="background: rgba(255,255,255,0.06); padding: 2px 8px; border-radius: 6px; font-family: monospace; color: #38BDF8;">AST TARGET</span>
    <span style="font-family: monospace; color: #94A3B8;">{final_query}</span>
</div>
""", unsafe_allow_html=True)

# 6. Execute Query
try:
    df = query_aa(final_query, raw_payload)

    if df.empty:
        st.info("No matching records found for the given criteria.")
    else:
        # Key Metrics Row
        total_volume = df["amount"].sum()
        avg_val = df["amount"].mean()
        anomalies = df[df.get("is_anomaly", False) == True] if "is_anomaly" in df.columns else pd.DataFrame()

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Total Outflow</div>
                <div class="metric-value">₹{total_volume:,.2f}</div>
                <div class="metric-sub">{len(df)} transactions matched</div>
            </div>
            """, unsafe_allow_html=True)
        with m2:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Average Ticket Size</div>
                <div class="metric-value">₹{avg_val:,.2f}</div>
                <div class="metric-sub">Across filtered volume</div>
            </div>
            """, unsafe_allow_html=True)
        with m3:
            sbi_vol = df[df["bank"] == "SBI"]["amount"].sum() if "bank" in df.columns else 0
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">SBI Volume</div>
                <div class="metric-value">₹{sbi_vol:,.2f}</div>
                <div class="metric-sub">{len(df[df.get('bank') == 'SBI'])} items</div>
            </div>
            """, unsafe_allow_html=True)
        with m4:
            st.markdown(f"""
            <div class="metric-card" style="border-color: {'rgba(239, 68, 68, 0.4)' if not anomalies.empty else 'rgba(255,255,255,0.07)'};">
                <div class="metric-label" style="color: {'#F87171' if not anomalies.empty else '#64748B'};">Statistical Outliers</div>
                <div class="metric-value" style="color: {'#F87171' if not anomalies.empty else '#F8FAFC'};">{len(anomalies)}</div>
                <div class="metric-sub" style="color: {'#F87171' if not anomalies.empty else '#64748B'};">Z-Score &gt; 1.5 (&sigma;)</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<div style='height: 24px;'></div>", unsafe_allow_html=True)

        # 7. Redesigned Visual Charts (Apple-Style Interactive Plotly)
        c1, c2 = st.columns([2, 1])

        with c1:
            st.markdown("<div style='font-size: 13px; font-weight: 600; text-transform: uppercase; color: #94A3B8; margin-bottom: 12px; letter-spacing: 0.05em;'>Spending Timeline</div>", unsafe_allow_html=True)
            if "txnTimestamp" in df.columns and df["txnTimestamp"].notnull().any():
                df_time = df.copy()
                df_time["date_only"] = df_time["txnTimestamp"].dt.date
                daily_spend = df_time.groupby("date_only")["amount"].sum().reset_index()

                fig_line = go.Figure()
                fig_line.add_trace(go.Scatter(
                    x=daily_spend["date_only"],
                    y=daily_spend["amount"],
                    mode="lines",
                    line=dict(color="#3B82F6", width=2.5, shape="spline"),
                    fill="tozeroy",
                    fillcolor="rgba(59, 130, 246, 0.08)",
                    hoverinfo="x+y"
                ))
                fig_line.update_layout(
                    paper_bgcolor="#111622",
                    plot_bgcolor="#111622",
                    margin=dict(l=10, r=10, t=10, b=10),
                    height=240,
                    xaxis=dict(showgrid=False, color="#64748B", tickfont=dict(size=10)),
                    yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.04)", color="#64748B", tickprefix="₹", tickfont=dict(size=10)),
                )
                st.plotly_chart(fig_line, use_container_width=True, config={'displayModeBar': False})
            else:
                st.caption("No temporal data available for timeline plot.")

        with c2:
            st.markdown("<div style='font-size: 13px; font-weight: 600; text-transform: uppercase; color: #94A3B8; margin-bottom: 12px; letter-spacing: 0.05em;'>Account Allocation</div>", unsafe_allow_html=True)
            if "bank" in df.columns:
                bank_agg = df.groupby("bank")["amount"].sum().reset_index()
                fig_donut = px.pie(
                    bank_agg,
                    values="amount",
                    names="bank",
                    hole=0.68,
                    color="bank",
                    color_discrete_map={"SBI": "#2563EB", "IOB": "#8B5CF6"}
                )
                fig_donut.update_layout(
                    paper_bgcolor="#111622",
                    plot_bgcolor="#111622",
                    margin=dict(l=0, r=0, t=10, b=10),
                    height=240,
                    showlegend=True,
                    legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5, font=dict(color="#94A3B8", size=10))
                )
                fig_donut.update_traces(textinfo="percent", textfont_size=11)
                st.plotly_chart(fig_donut, use_container_width=True, config={'displayModeBar': False})

        # 8. Outlier Spends Section
        if not anomalies.empty:
            st.markdown("""
            <div class="anomaly-banner">
                <div class="anomaly-title">
                    <span style="background: #EF4444; width: 8px; height: 8px; border-radius: 50%; display: inline-block;"></span>
                    HIGH SEVERITY ANOMALIES DETECTED
                </div>
                <div style="font-size: 12px; color: #94A3B8; margin-top: 4px;">
                    These transactions deviate significantly from your baseline distribution.
                </div>
            </div>
            """, unsafe_allow_html=True)

            anomaly_display = anomalies[["merchant", "amount", "bank", "z_score", "txnTimestamp"]].copy()
            st.dataframe(anomaly_display, use_container_width=True)

        # 9. Clean Transaction Ledger
        st.markdown("<div style='font-size: 13px; font-weight: 600; text-transform: uppercase; color: #94A3B8; margin: 24px 0 12px 0; letter-spacing: 0.05em;'>Transaction Ledger</div>", unsafe_allow_html=True)
        
        display_df = df.copy()
        if "txnTimestamp" in display_df.columns:
            display_df["txnTimestamp"] = display_df["txnTimestamp"].dt.strftime("%Y-%m-%d %H:%M")
        
        st.dataframe(display_df, use_container_width=True)

except Exception as err:
    st.error(f"Transpilation Failed: {err}")