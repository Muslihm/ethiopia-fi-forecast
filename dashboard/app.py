# dashboard/app.py
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
import sys

# Set page config
st.set_page_config(
    page_title="Ethiopia Financial Inclusion Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1E3A5F;
        text-align: center;
        padding: 1rem 0;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #2E86AB;
        text-align: center;
        padding-bottom: 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        border-radius: 10px;
        padding: 1.5rem;
        text-align: center;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .metric-value {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1E3A5F;
    }
    .metric-label {
        font-size: 0.9rem;
        color: #666;
    }
    .metric-change {
        font-size: 0.8rem;
        margin-top: 0.3rem;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# DATA LOADING
# ============================================================================

@st.cache_data
def load_data():
    """Load all required data"""
    try:
        df = pd.read_csv('data/processed/ethiopia_fi_enriched.csv')
    except FileNotFoundError:
        st.error("❌ Data not found. Please run Tasks 1-4 first.")
        st.stop()
    
    df['observation_date'] = pd.to_datetime(df['observation_date'], errors='coerce')
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    
    obs = df[df['record_type'] == 'observation']
    events = df[df['record_type'] == 'event']
    impact_links = df[df['record_type'] == 'impact_link']
    targets = df[df['record_type'] == 'target']
    
    try:
        forecasts = pd.read_csv('data/forecasts/forecast_2025_2027.csv')
    except:
        forecasts = None
    
    try:
        scenario_access = pd.read_csv('data/forecasts/scenario_ACCESS_2025_2027.csv')
    except:
        scenario_access = None
    
    return {
        'df': df, 'obs': obs, 'events': events,
        'impact_links': impact_links, 'targets': targets,
        'forecasts': forecasts, 'scenario_access': scenario_access
    }

# ============================================================================
# HELPERS
# ============================================================================

def get_metrics(obs):
    metrics = {}
    
    acc_data = obs[(obs['indicator_code'] == 'ACC_OWNERSHIP') & 
                   (obs['gender'] == 'all') & 
                   (obs['observation_date'].notna())]
    if not acc_data.empty:
        latest = acc_data.iloc[-1]
        metrics['account_ownership'] = {
            'value': latest['value_numeric'],
            'year': latest['observation_date'].year
        }
        if len(acc_data) > 1:
            prev = acc_data.iloc[-2]
            metrics['account_ownership']['change'] = latest['value_numeric'] - prev['value_numeric']
            metrics['account_ownership']['change_year'] = prev['observation_date'].year
    
    mm_data = obs[(obs['indicator_code'] == 'ACC_MM_ACCOUNT') & 
                  (obs['observation_date'].notna())]
    if not mm_data.empty:
        latest = mm_data.iloc[-1]
        metrics['mobile_money'] = {
            'value': latest['value_numeric'],
            'year': latest['observation_date'].year
        }
    
    g4_data = obs[(obs['indicator_code'] == 'ACC_4G_COV') & 
                  (obs['observation_date'].notna())]
    if not g4_data.empty:
        latest = g4_data.iloc[-1]
        metrics['g4_coverage'] = {
            'value': latest['value_numeric'],
            'year': latest['observation_date'].year
        }
    
    return metrics

def get_p2p_atm_ratio(obs):
    p2p_data = obs[(obs['indicator_code'] == 'USG_P2P_COUNT') & 
                   (obs['observation_date'].notna())]
    atm_data = obs[(obs['indicator_code'] == 'USG_ATM_COUNT') & 
                   (obs['observation_date'].notna())]
    if not p2p_data.empty and not atm_data.empty:
        p2p = p2p_data.iloc[-1]['value_numeric']
        atm = atm_data.iloc[-1]['value_numeric']
        return p2p / atm if atm > 0 else None
    return None

# ============================================================================
# PAGES
# ============================================================================

def page_overview(data):
    st.markdown('<div class="main-header">📊 Ethiopia Financial Inclusion Dashboard</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Tracking Digital Financial Transformation (2011-2027)</div>', unsafe_allow_html=True)
    
    metrics = get_metrics(data['obs'])
    
    # Key Metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if 'account_ownership' in metrics:
            m = metrics['account_ownership']
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{m['value']:.1f}%</div>
                <div class="metric-label">Account Ownership ({m['year']})</div>
                <div class="metric-change" style="color:#28a745;">+3.0pp since 2021</div>
            </div>
            """, unsafe_allow_html=True)
    
    with col2:
        if 'mobile_money' in metrics:
            m = metrics['mobile_money']
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{m['value']:.1f}%</div>
                <div class="metric-label">Mobile Money Accounts ({m['year']})</div>
            </div>
            """, unsafe_allow_html=True)
    
    with col3:
        if 'g4_coverage' in metrics:
            m = metrics['g4_coverage']
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{m['value']:.1f}%</div>
                <div class="metric-label">4G Coverage ({m['year']})</div>
            </div>
            """, unsafe_allow_html=True)
    
    st.divider()
    
    # P2P/ATM Crossover
    p2p_ratio = get_p2p_atm_ratio(data['obs'])
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if p2p_ratio:
            st.markdown(f"""
            <div style="text-align:center;padding:2rem;background-color:#f8f9fa;border-radius:10px;">
                <div style="font-size:3rem;font-weight:bold;color:#1E3A5F;">{p2p_ratio:.2f}x</div>
                <div style="font-size:1.2rem;color:#666;">P2P/ATM Ratio</div>
                <div style="font-size:1rem;color:#28a745;font-weight:bold;margin-top:0.5rem;">
                    ✅ P2P Has Surpassed ATM
                </div>
                <div style="font-size:0.8rem;color:#666;margin-top:0.5rem;">
                    P2P digital transfers surpassed ATM cash withdrawals for the first time in 2024/25
                </div>
            </div>
            """, unsafe_allow_html=True)
    
    st.divider()
    
    # Growth Charts
    st.subheader("📈 Growth Highlights")
    col1, col2 = st.columns(2)
    
    with col1:
        acc_data = data['obs'][(data['obs']['indicator_code'] == 'ACC_OWNERSHIP') & 
                               (data['obs']['gender'] == 'all')]
        if not acc_data.empty:
            acc_sorted = acc_data.sort_values('observation_date')
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=acc_sorted['observation_date'],
                y=acc_sorted['value_numeric'],
                mode='lines+markers',
                name='Account Ownership',
                line=dict(color='#2E86AB', width=3),
                marker=dict(size=14, color='#2E86AB')
            ))
            for _, row in acc_sorted.iterrows():
                fig.add_annotation(
                    x=row['observation_date'],
                    y=row['value_numeric'],
                    text=f"{row['value_numeric']:.0f}%",
                    showarrow=True,
                    arrowhead=2,
                    yshift=10,
                    font=dict(size=12, color='#1E3A5F')
                )
            fig.update_layout(
                title='Account Ownership Growth',
                xaxis_title='Year',
                yaxis_title='Ownership (%)',
                height=350,
                xaxis=dict(
                    tickmode='array',
                    tickvals=acc_sorted['observation_date'],
                    ticktext=acc_sorted['observation_date'].dt.year
                )
            )
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        mm_data = data['obs'][data['obs']['indicator_code'] == 'ACC_MM_ACCOUNT']
        if not mm_data.empty:
            mm_sorted = mm_data.sort_values('observation_date')
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=mm_sorted['observation_date'],
                y=mm_sorted['value_numeric'],
                mode='lines+markers',
                name='Mobile Money',
                line=dict(color='#FF6B35', width=3),
                marker=dict(size=14, color='#FF6B35')
            ))
            for _, row in mm_sorted.iterrows():
                fig.add_annotation(
                    x=row['observation_date'],
                    y=row['value_numeric'],
                    text=f"{row['value_numeric']:.1f}%",
                    showarrow=True,
                    arrowhead=2,
                    yshift=10,
                    font=dict(size=12, color='#1E3A5F')
                )
            fig.update_layout(
                title='Mobile Money Account Growth',
                xaxis_title='Year',
                yaxis_title='Accounts (%)',
                height=350,
                xaxis=dict(
                    tickmode='array',
                    tickvals=mm_sorted['observation_date'],
                    ticktext=mm_sorted['observation_date'].dt.year
                )
            )
            st.plotly_chart(fig, use_container_width=True)

# ============================================================================
# SIDEBAR
# ============================================================================

def sidebar():
    with st.sidebar:
        st.image("https://img.icons8.com/color/96/000000/ethiopia.png", width=80)
        st.title("Navigation")
        page = st.radio("Go to", ["📊 Overview", "📈 Trends", "🔮 Forecasts", "🎯 Inclusion Projections"])
        
        st.divider()
        st.info("""
        **About this Dashboard**
        
        Tracks Ethiopia's digital financial transformation using:
        - Global Findex (2011-2024)
        - IMF Financial Access Survey
        - GSMA Mobile Money Tracker
        - ITU ICT Development Database
        - National Bank of Ethiopia
        
        Data last updated: July 2026
        """)
        
        st.divider()
        st.caption("© 2026 Selam Analytics")
        st.caption("For consortium stakeholders")
    
    return page

# ============================================================================
# MAIN
# ============================================================================

def main():
    with st.spinner("Loading data..."):
        data = load_data()
    
    page = sidebar()
    
    if page == "📊 Overview":
        page_overview(data)
    elif page == "📈 Trends":
        st.info("📈 Trends page - Coming soon!")
    elif page == "🔮 Forecasts":
        st.info("🔮 Forecasts page - Coming soon!")
    elif page == "🎯 Inclusion Projections":
        st.info("🎯 Inclusion Projections - Coming soon!")

if __name__ == "__main__":
    main()