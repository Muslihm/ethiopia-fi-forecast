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
    .highlight-box {
        background-color: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 4px solid #2E86AB;
        margin: 1rem 0;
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
    
    try:
        scenario_usage = pd.read_csv('data/forecasts/scenario_USAGE_2025_2027.csv')
    except:
        scenario_usage = None
    
    return {
        'df': df, 'obs': obs, 'events': events,
        'impact_links': impact_links, 'targets': targets,
        'forecasts': forecasts, 
        'scenario_access': scenario_access,
        'scenario_usage': scenario_usage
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
# PAGE: OVERVIEW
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
# PAGE: TRENDS
# ============================================================================

def page_trends(data):
    st.markdown('<div class="main-header">📈 Trends Analysis</div>', unsafe_allow_html=True)
    
    obs = data['obs'][data['obs']['observation_date'].notna()]
    if not obs.empty:
        min_date = obs['observation_date'].min()
        max_date = obs['observation_date'].max()
        
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input("Start Date", min_date, min_value=min_date, max_value=max_date)
        with col2:
            end_date = st.date_input("End Date", max_date, min_value=min_date, max_value=max_date)
        
        start_date = pd.Timestamp(start_date)
        end_date = pd.Timestamp(end_date)
        filtered_obs = obs[(obs['observation_date'] >= start_date) & (obs['observation_date'] <= end_date)]
        
        indicators = filtered_obs['indicator_code'].unique()
        selected_indicators = st.multiselect(
            "Select Indicators to Display",
            indicators,
            default=['ACC_OWNERSHIP', 'ACC_MM_ACCOUNT', 'ACC_4G_COV']
        )
        
        if selected_indicators:
            fig = go.Figure()
            colors = ['#2E86AB', '#FF6B35', '#4CAF50', '#9B59B6', '#E74C3C', '#F39C12']
            
            for i, indicator in enumerate(selected_indicators):
                indicator_data = filtered_obs[filtered_obs['indicator_code'] == indicator]
                if not indicator_data.empty:
                    indicator_sorted = indicator_data.sort_values('observation_date')
                    color = colors[i % len(colors)]
                    fig.add_trace(go.Scatter(
                        x=indicator_sorted['observation_date'],
                        y=indicator_sorted['value_numeric'],
                        mode='lines+markers',
                        name=indicator,
                        line=dict(color=color, width=2),
                        marker=dict(size=8)
                    ))
            
            fig.update_layout(
                title='Financial Inclusion Indicators Over Time',
                xaxis_title='Year',
                yaxis_title='Value',
                hovermode='x unified',
                height=500,
                legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1)
            )
            st.plotly_chart(fig, use_container_width=True)
            
            with st.expander("📋 View Data Table"):
                st.dataframe(filtered_obs[filtered_obs['indicator_code'].isin(selected_indicators)][
                    ['observation_date', 'indicator_code', 'value_numeric', 'source_name']
                ].sort_values('observation_date'))
        else:
            st.info("Please select at least one indicator to display.")

# ============================================================================
# PAGE: FORECASTS
# ============================================================================

def page_forecasts(data):
    st.markdown('<div class="main-header">🔮 Forecasts (2025-2027)</div>', unsafe_allow_html=True)
    
    # Check if forecast data exists
    if data['forecasts'] is None:
        st.warning("⚠️ Forecast data not found. Please run Task 4 first.")
        st.info("To generate forecasts: python task4_fixed.py")
        return
    
    # Model selection - THIS IS THE FIXED SECTION
    st.subheader("📊 Select Forecast Scenario")
    model_type = st.selectbox(
        "Choose a scenario to visualize",
        ["Base Scenario", "Optimistic Scenario", "Pessimistic Scenario"],
        help="Base: Moderate growth with expected events | Optimistic: All events succeed | Pessimistic: Slow growth with event delays"
    )
    
    # Map selection to columns
    model_map = {
        "Base Scenario": "Account_Ownership_Base",
        "Optimistic Scenario": "Account_Ownership_Optimistic",
        "Pessimistic Scenario": "Account_Ownership_Pessimistic"
    }
    
    forecast_col = model_map[model_type]
    
    # Get historical data
    acc_data = data['obs'][(data['obs']['indicator_code'] == 'ACC_OWNERSHIP') & 
                           (data['obs']['gender'] == 'all')]
    acc_sorted = acc_data.sort_values('observation_date')
    
    # Get forecast data
    forecast_data = data['forecasts']
    
    # Create forecast figure
    fig = go.Figure()
    
    # Historical
    fig.add_trace(go.Scatter(
        x=acc_sorted['observation_date'],
        y=acc_sorted['value_numeric'],
        mode='lines+markers',
        name='Historical Data',
        line=dict(color='#2E86AB', width=3),
        marker=dict(size=12, color='#2E86AB')
    ))
    
    # Forecast
    fig.add_trace(go.Scatter(
        x=forecast_data['Year'],
        y=forecast_data[forecast_col],
        mode='lines+markers',
        name=model_type,
        line=dict(color='#28a745', width=3, dash='dash'),
        marker=dict(size=14, color='#28a745')
    ))
    
    # Add data labels for forecast
    for _, row in forecast_data.iterrows():
        fig.add_annotation(
            x=row['Year'],
            y=row[forecast_col],
            text=f"{row[forecast_col]:.1f}%",
            showarrow=True,
            arrowhead=2,
            yshift=15,
            font=dict(size=12, color='#28a745')
        )
    
    # Add confidence intervals for base
    if model_type == "Base Scenario":
        fig.add_trace(go.Scatter(
            x=list(forecast_data['Year']) + list(forecast_data['Year'])[::-1],
            y=(forecast_data[forecast_col] + 3).tolist() + (forecast_data[forecast_col] - 3).tolist()[::-1],
            fill='toself',
            fillcolor='rgba(40,167,69,0.2)',
            line=dict(color='rgba(255,255,255,0)'),
            name='Uncertainty (±3pp)'
        ))
    
    # Add milestone lines
    fig.add_hline(y=50, line_dash="dash", line_color="gray", annotation_text="50% Milestone (Achieved 2024)")
    fig.add_hline(y=60, line_dash="dash", line_color="gold", annotation_text="🎯 60% Target (NFIS-II)")
    
    fig.update_layout(
        title='Account Ownership Forecast (2025-2027)',
        xaxis_title='Year',
        yaxis_title='Account Ownership (%)',
        hovermode='x unified',
        height=500,
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1)
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Scenario Comparison
    st.subheader("📊 Scenario Comparison")
    
    if data['scenario_access'] is not None:
        scenario_data = data['scenario_access']
        
        fig = go.Figure()
        
        scenarios = ['Optimistic', 'Base', 'Pessimistic']
        colors = ['#28a745', '#2E86AB', '#dc3545']
        
        for scenario, color in zip(scenarios, colors):
            if scenario in scenario_data.columns:
                fig.add_trace(go.Scatter(
                    x=scenario_data['Year'],
                    y=scenario_data[scenario],
                    mode='lines+markers',
                    name=f'{scenario} Scenario',
                    line=dict(color=color, width=2.5),
                    marker=dict(size=10)
                ))
        
        # Add data labels for all scenarios
        for _, row in scenario_data.iterrows():
            year = row['Year']
            for scenario in ['Optimistic', 'Base', 'Pessimistic']:
                if scenario in row:
                    fig.add_annotation(
                        x=year,
                        y=row[scenario],
                        text=f"{row[scenario]:.1f}%",
                        showarrow=True,
                        arrowhead=2,
                        yshift=10 if scenario != 'Pessimistic' else -15,
                        font=dict(size=10)
                    )
        
        fig.add_hline(y=60, line_dash="dash", line_color="gold", annotation_text="🎯 60% Target")
        fig.add_hline(y=50, line_dash="dash", line_color="gray", annotation_text="50% Milestone")
        
        fig.update_layout(
            title='Account Ownership: Scenario Comparison (2025-2027)',
            xaxis_title='Year',
            yaxis_title='Account Ownership (%)',
            hovermode='x unified',
            height=400,
            legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1)
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    # Digital Payment Forecast
    st.subheader("💳 Digital Payment Usage Forecast")
    
    if data['scenario_usage'] is not None:
        usage_data = data['scenario_usage']
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=usage_data['Year'],
            y=usage_data['Base'],
            mode='lines+markers',
            name='Base Forecast',
            line=dict(color='#FF6B35', width=3),
            marker=dict(size=12, color='#FF6B35')
        ))
        
        # Add confidence interval
        fig.add_trace(go.Scatter(
            x=list(usage_data['Year']) + list(usage_data['Year'])[::-1],
            y=(usage_data['Base'] + 5).tolist() + (usage_data['Base'] - 5).tolist()[::-1],
            fill='toself',
            fillcolor='rgba(255,107,53,0.2)',
            line=dict(color='rgba(255,255,255,0)'),
            name='Uncertainty (±5pp)'
        ))
        
        # Add data labels
        for _, row in usage_data.iterrows():
            fig.add_annotation(
                x=row['Year'],
                y=row['Base'],
                text=f"{row['Base']:.1f}%",
                showarrow=True,
                arrowhead=2,
                yshift=15,
                font=dict(size=12, color='#FF6B35')
            )
        
        fig.update_layout(
            title='Digital Payment Usage Forecast (2025-2027)',
            xaxis_title='Year',
            yaxis_title='Digital Payment Usage (%)',
            hovermode='x unified',
            height=350
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    # Key Projected Milestones
    st.subheader("🎯 Key Projected Milestones")
    
    if data['scenario_access'] is not None:
        base_data = data['scenario_access']
        
        base_2025 = base_data[base_data['Year'] == 2025]['Base'].values[0] if not base_data[base_data['Year'] == 2025].empty else None
        base_2026 = base_data[base_data['Year'] == 2026]['Base'].values[0] if not base_data[base_data['Year'] == 2026].empty else None
        base_2027 = base_data[base_data['Year'] == 2027]['Base'].values[0] if not base_data[base_data['Year'] == 2027].empty else None
        opt_2027 = base_data[base_data['Year'] == 2027]['Optimistic'].values[0] if not base_data[base_data['Year'] == 2027].empty else None
        pess_2027 = base_data[base_data['Year'] == 2027]['Pessimistic'].values[0] if not base_data[base_data['Year'] == 2027].empty else None
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value" style="font-size:1.8rem;">{base_2025:.1f}%</div>
                <div class="metric-label">2025 (Base)</div>
                <div style="font-size:0.8rem;color:#666;">+{base_2025 - 49:.1f}pp from 2024</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value" style="font-size:1.8rem;">{base_2026:.1f}%</div>
                <div class="metric-label">2026 (Base)</div>
                <div style="font-size:0.8rem;color:#666;">+{base_2026 - base_2025:.1f}pp from 2025</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown(f"""
            <div class="metric-card" style="border: 2px solid #28a745;">
                <div class="metric-value" style="font-size:1.8rem;color:#28a745;">{base_2027:.1f}%</div>
                <div class="metric-label">2027 (Base)</div>
                <div style="font-size:0.8rem;color:#28a745;">+{base_2027 - base_2026:.1f}pp from 2026</div>
            </div>
            """, unsafe_allow_html=True)
        
        # Scenario range
        st.markdown(f"""
        <div class="highlight-box">
            <strong>📊 Scenario Range (2027):</strong><br>
            Pessimistic: <strong>{pess_2027:.1f}%</strong> | 
            Base: <strong>{base_2027:.1f}%</strong> | 
            Optimistic: <strong>{opt_2027:.1f}%</strong>
            <br><br>
            <strong>🎯 Progress to 60% Target:</strong><br>
            Base scenario achieves <strong>{base_2027/60*100:.0f}%</strong> of the 60% target by 2027.
            Optimistic scenario could reach or exceed the target.
        </div>
        """, unsafe_allow_html=True)
    
    # Data Download
    st.subheader("📥 Download Forecast Data")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if data['forecasts'] is not None:
            csv = data['forecasts'].to_csv(index=False)
            st.download_button(
                label="📊 Download Forecast (CSV)",
                data=csv,
                file_name="ethiopia_forecast_2025_2027.csv",
                mime="text/csv"
            )
    
    with col2:
        if data['scenario_access'] is not None:
            csv = data['scenario_access'].to_csv(index=False)
            st.download_button(
                label="📊 Download Scenarios (CSV)",
                data=csv,
                file_name="ethiopia_scenarios_2025_2027.csv",
                mime="text/csv"
            )

# ============================================================================
# PAGE: INCLUSION PROJECTIONS
# ============================================================================

def page_projections(data):
    st.markdown('<div class="main-header">🎯 Inclusion Projections</div>', unsafe_allow_html=True)
    
    if data['scenario_access'] is None:
        st.warning("⚠️ Scenario data not found. Please run Task 4 first.")
        return
    
    # Progress toward 60% target
    st.subheader("📊 Progress Toward 60% Target")
    
    acc_data = data['obs'][(data['obs']['indicator_code'] == 'ACC_OWNERSHIP') & 
                           (data['obs']['gender'] == 'all')]
    current_val = acc_data.iloc[-1]['value_numeric'] if not acc_data.empty else 49
    
    # Gauge chart
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=current_val,
        title={'text': f"Current Progress (2024)"},
        delta={'reference': 60},
        gauge={
            'axis': {'range': [0, 100]},
            'bar': {'color': "#2E86AB"},
            'steps': [
                {'range': [0, 50], 'color': "lightgray"},
                {'range': [50, 60], 'color': "lightblue"},
                {'range': [60, 100], 'color': "lightgreen"}
            ],
            'threshold': {
                'line': {'color': "gold", 'width': 4},
                'thickness': 0.75,
                'value': 60
            }
        }
    ))
    
    fig.update_layout(height=300)
    st.plotly_chart(fig, use_container_width=True)
    
    # Projection to target
    st.subheader("📈 Projection to Target")
    
    col1, col2 = st.columns(2)
    
    with col1:
        scenario_choice = st.selectbox(
            "Select Scenario",
            ["Base", "Optimistic", "Pessimistic"],
            help="Base: Moderate growth | Optimistic: All events succeed | Pessimistic: Slow growth"
        )
    
    with col2:
        year_choice = st.selectbox(
            "Select Year",
            [2025, 2026, 2027]
        )
    
    scenario_map = {
        "Base": "Base",
        "Optimistic": "Optimistic",
        "Pessimistic": "Pessimistic"
    }
    
    scenario_col = scenario_map[scenario_choice]
    projection = data['scenario_access'][data['scenario_access']['Year'] == year_choice][scenario_col].values[0] if not data['scenario_access'][data['scenario_access']['Year'] == year_choice].empty else None
    
    if projection:
        gap = 60 - projection
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{projection:.1f}%</div>
                <div class="metric-label">Projected ({year_choice})</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value" style="color:{'#28a745' if gap <= 0 else '#dc3545'};">{gap:.1f}%</div>
                <div class="metric-label">Gap to 60% Target</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            progress_pct = (projection / 60) * 100
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{progress_pct:.0f}%</div>
                <div class="metric-label">Progress to Target</div>
            </div>
            """, unsafe_allow_html=True)
    
    # Answers to key questions
    st.subheader("❓ Key Questions Answered")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div style="background-color:#f8f9fa;padding:1rem;border-radius:10px;height:100%;">
            <h4>What drives financial inclusion?</h4>
            <ul style="font-size:0.9rem;">
                <li><strong>Mobile Money:</strong> Telebirr (54.8M) and M-Pesa (10.8M)</li>
                <li><strong>Infrastructure:</strong> 4G (70.8%), Agent networks (380/100k)</li>
                <li><strong>Policy:</strong> NFIS-II/III, Digital ID, Payment switches</li>
                <li><strong>Competition:</strong> Multiple providers drive adoption</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div style="background-color:#f8f9fa;padding:1rem;border-radius:10px;height:100%;">
            <h4>Why did growth slow (2021-2024)?</h4>
            <ul style="font-size:0.9rem;">
                <li><strong>Saturation:</strong> Easy-to-reach population included</li>
                <li><strong>Definition:</strong> Mobile-only users rare (~0.5%)</li>
                <li><strong>Usage Gap:</strong> Registration ≠ active use</li>
                <li><strong>Digital Divide:</strong> Rural access limited</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div style="background-color:#f8f9fa;padding:1rem;border-radius:10px;height:100%;">
            <h4>What will happen by 2027?</h4>
            <ul style="font-size:0.9rem;">
                <li><strong>Base:</strong> 55-57% account ownership</li>
                <li><strong>Optimistic:</strong> 58-60% (target achievable)</li>
                <li><strong>Pessimistic:</strong> 52-54% (slower growth)</li>
                <li><strong>Key Drivers:</strong> NFIS-III, interoperability</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

# ============================================================================
# SIDEBAR
# ============================================================================

def sidebar():
    with st.sidebar:
        st.image("https://img.icons8.com/color/96/000000/ethiopia.png", width=80)
        st.title("Navigation")
        
        page = st.radio(
            "Go to",
            ["📊 Overview", "📈 Trends", "🔮 Forecasts", "🎯 Inclusion Projections"]
        )
        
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
        page_trends(data)
    elif page == "🔮 Forecasts":
        page_forecasts(data)
    elif page == "🎯 Inclusion Projections":
        page_projections(data)

if __name__ == "__main__":
    main()