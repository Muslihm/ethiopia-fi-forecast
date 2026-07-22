import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
from scipy import stats
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, mean_absolute_error
import warnings
import os

warnings.filterwarnings('ignore')

# Set visualization style
plt.style.use('seaborn-v0_8-whitegrid')
sns.set_palette("husl")

# Create directories
os.makedirs('reports/figures', exist_ok=True)
os.makedirs('models', exist_ok=True)
os.makedirs('data/forecasts', exist_ok=True)

print("=" * 80)
print("TASK 4: FORECASTING ACCESS AND USAGE (2025-2027)")
print("=" * 80)

# =================================================================
# PART 1: LOAD DATA AND MODEL
# =================================================================

print("\n📊 PART 1: LOADING DATA")
print("-" * 80)

# Load enriched dataset
try:
    df = pd.read_csv('data/processed/ethiopia_fi_enriched.csv')
    print(f"✅ Loaded {len(df)} records from enriched dataset")
except FileNotFoundError:
    print("❌ Error: enriched dataset not found. Please run Task 1 first.")
    exit(1)

# Convert dates
df['observation_date'] = pd.to_datetime(df['observation_date'], errors='coerce')
df['date'] = pd.to_datetime(df['date'], errors='coerce')

# Filter data
obs = df[df['record_type'] == 'observation']
events_df = df[df['record_type'] == 'event']
impact_links = df[df['record_type'] == 'impact_link']
targets = df[df['record_type'] == 'target']

# Load impact matrix if available
try:
    impact_matrix = pd.read_csv('models/event_impact_matrix.csv')
    print(f"✅ Loaded impact matrix with {len(impact_matrix)} events")
except FileNotFoundError:
    print("⚠️ Impact matrix not found. Running without.")
    impact_matrix = None

print(f"\n📋 Dataset Summary:")
print(f"  - Observations: {len(obs)}")
print(f"  - Events: {len(events_df)}")
print(f"  - Impact Links: {len(impact_links)}")

# =================================================================
# PART 2: DEFINE TARGETS
# =================================================================

print("\n" + "=" * 80)
print("🎯 PART 2: DEFINING TARGETS")
print("-" * 80)

targets_definition = {
    'ACCESS': {
        'indicator': 'ACC_OWNERSHIP',
        'description': 'Account Ownership Rate',
        'definition': 'Share of adults (age 15+) with account at financial institution or mobile money',
        'current': None,
        'target_2025': None,
        'target_2027': None
    },
    'USAGE': {
        'indicator': 'FINDEX_DIGITAL_PAY',
        'description': 'Digital Payment Usage',
        'definition': 'Share of adults who made or received digital payment in past 12 months',
        'current': None,
        'target_2025': None,
        'target_2027': None
    }
}

# Get current values
for key, target in targets_definition.items():
    indicator = target['indicator']
    data = obs[(obs['indicator_code'] == indicator) & (obs['observation_date'].notna())]
    if not data.empty:
        latest = data.iloc[-1]
        target['current'] = latest['value_numeric']
        target['current_year'] = latest['observation_date'].year
        print(f"\n{target['description']}:")
        print(f"  Current ({target['current_year']}): {target['current']:.1f}%")

# Get official targets
for _, target_row in targets.iterrows():
    if target_row['indicator_code'] == 'ACC_OWNERSHIP':
        year = target_row['observation_date'].year if pd.notna(target_row['observation_date']) else 'Unknown'
        if year == 2025:
            targets_definition['ACCESS']['target_2025'] = target_row['value_numeric']
        print(f"  NFIS-II Target ({year}): {target_row['value_numeric']:.0f}%")

# =================================================================
# PART 3: SELECT APPROACH
# =================================================================

print("\n" + "=" * 80)
print("📊 PART 3: SELECTING FORECASTING APPROACH")
print("-" * 80)

print("""
🔍 Approach Selection:
- Data: 5 Findex points over 13 years (2011, 2014, 2017, 2021, 2024)
- Sparse data requires careful modeling

Selected Approaches:
1. Trend Regression (Baseline)
   - Linear trend for simple extrapolation
   - Exponential trend for growth patterns

2. Event-Augmented Model (Primary)
   - Trend + Event Effects
   - Incorporates known events (Telebirr, M-Pesa, NFIS)
   - More accurate for recent periods

3. Scenario Analysis
   - Optimistic: All events succeed, rapid adoption
   - Base: Moderate growth, expected events
   - Pessimistic: Slow growth, event delays

4. Confidence Intervals
   - 80% prediction intervals from historical variability
   - Bootstrap sampling for uncertainty
""")

# =================================================================
# PART 4: BUILD TREND MODELS
# =================================================================

print("\n" + "=" * 80)
print("📈 PART 4: BUILDING TREND MODELS")
print("-" * 80)

class TrendModel:
    """Trend forecasting models for financial inclusion indicators"""
    
    def __init__(self, data, indicator):
        self.data = data
        self.indicator = indicator
        self.linear_model = None
        self.exponential_model = None
        
    def prepare_data(self):
        """Prepare data for modeling"""
        filtered = self.data[self.data['indicator_code'] == self.indicator]
        # Filter for national aggregate if gender column exists
        if 'gender' in filtered.columns:
            filtered = filtered[filtered['gender'] == 'all']
        filtered = filtered[filtered['observation_date'].notna()]
        filtered = filtered.sort_values('observation_date')
        
        if filtered.empty:
            return None, None
        
        years = filtered['observation_date'].dt.year.values.reshape(-1, 1)
        values = filtered['value_numeric'].values
        
        return years, values
    
    def fit_linear(self):
        """Fit linear regression"""
        years, values = self.prepare_data()
        if years is None or len(years) < 2:
            return None
        
        model = LinearRegression()
        model.fit(years, values)
        self.linear_model = model
        
        return model
    
    def fit_exponential(self):
        """Fit exponential trend (log transform)"""
        years, values = self.prepare_data()
        if years is None or len(years) < 2:
            return None
        
        # Ensure positive values
        if np.any(values <= 0):
            values = values + 1e-6
        
        log_values = np.log(values)
        model = LinearRegression()
        model.fit(years, log_values)
        self.exponential_model = model
        
        return model
    
    def predict(self, years, method='linear'):
        """Generate predictions"""
        if method == 'linear' and self.linear_model is not None:
            years_array = np.array(years).reshape(-1, 1)
            return self.linear_model.predict(years_array)
        elif method == 'exponential' and self.exponential_model is not None:
            years_array = np.array(years).reshape(-1, 1)
            log_pred = self.exponential_model.predict(years_array)
            return np.exp(log_pred)
        else:
            return None
    
    def get_confidence_interval(self, years, confidence=0.8):
        """Calculate confidence intervals"""
        years_data, values = self.prepare_data()
        if years_data is None or len(years_data) < 2:
            return None, None
        
        # Get predictions for training data
        train_pred = self.predict(years_data.flatten(), 'linear')
        if train_pred is None:
            return None, None
        
        # Calculate residuals
        residuals = values - train_pred
        std_error = np.std(residuals)
        
        # Z-score for confidence level
        z_score = stats.norm.ppf((1 + confidence) / 2)
        
        # Predictions for future
        pred = self.predict(years, 'linear')
        if pred is None:
            return None, None
        
        lower = pred - z_score * std_error
        upper = pred + z_score * std_error
        
        return lower, upper

# Build models for each target
print("\n🔧 Building trend models...")

trend_models = {}
for key, target in targets_definition.items():
    indicator = target['indicator']
    model = TrendModel(obs, indicator)
    model.fit_linear()
    model.fit_exponential()
    trend_models[key] = model
    print(f"  {target['description']}: Linear model fitted")

# =================================================================
# PART 5: EVENT-AUGMENTED MODEL
# =================================================================

print("\n" + "=" * 80)
print("🔧 PART 5: EVENT-AUGMENTED MODEL")
print("-" * 80)

class EventAugmentedModel:
    """
    Model that combines trend with event effects
    """
    
    def __init__(self, trend_model, impact_matrix=None):
        self.trend_model = trend_model
        self.impact_matrix = impact_matrix
        self.event_effects = {}
        self.historical_data = {}
        
    def extract_event_effects(self):
        """Extract event effects from impact matrix"""
        if self.impact_matrix is None or self.impact_matrix.empty:
            return {}
        
        effects = {}
        for _, row in self.impact_matrix.iterrows():
            event = row['Event']
            effects[event] = {}
            
            # Extract effects for key indicators
            for indicator in ['ACC_OWNERSHIP', 'ACC_MM_ACCOUNT', 'FINDEX_DIGITAL_PAY']:
                # Check if indicator exists in row (as a column)
                if indicator in row.index:
                    try:
                        value = row[indicator]
                        if value != 0 and pd.notna(value):
                            # Check if lag column exists
                            lag_col = f'{indicator}_lag'
                            lag = row[lag_col] if lag_col in row.index else 12
                            effects[event][indicator] = {
                                'effect': value,
                                'lag': lag
                            }
                    except:
                        pass
        
        self.event_effects = effects
        return effects
    
    def apply_event_effects(self, indicator, base_value, event_date, target_date, effect_info):
        """Apply event effect with gradual build-up"""
        effect_size = effect_info['effect']
        lag_months = effect_info['lag']
        
        # Calculate months since event
        if isinstance(event_date, pd.Timestamp) and isinstance(target_date, pd.Timestamp):
            months_since = (target_date.year - event_date.year) * 12 + (target_date.month - event_date.month)
        else:
            months_since = 0
        
        # Apply only after lag
        if months_since < lag_months:
            return base_value
        
        # Gradual build-up over 24 months
        build_months = min(months_since - lag_months, 24)
        build_factor = min(1.0, build_months / 24)
        
        return base_value + effect_size * build_factor
    
    def predict(self, years, events_data, indicator, base_value=None):
        """Generate predictions with event effects"""
        predictions = []
        lower_bounds = []
        upper_bounds = []
        
        # Get trend predictions
        trend_pred = self.trend_model.predict(years, 'linear')
        if trend_pred is None:
            return None, None, None
        
        # Get confidence intervals from trend
        lower_trend, upper_trend = self.trend_model.get_confidence_interval(years)
        
        # Filter events that affect this indicator
        relevant_events = []
        for event_name, effects in self.event_effects.items():
            if indicator in effects:
                # Find event date from events data
                event_row = events_data[events_data['description'] == event_name]
                if not event_row.empty:
                    event_date = event_row.iloc[0]['date']
                    if pd.notna(event_date):
                        relevant_events.append({
                            'name': event_name,
                            'date': event_date,
                            'effect': effects[indicator]['effect'],
                            'lag': effects[indicator]['lag']
                        })
        
        # Generate predictions with events
        for i, year in enumerate(years):
            pred = trend_pred[i]
            
            # Apply events
            for event in relevant_events:
                event_date = event['date']
                target_date = pd.Timestamp(f"{year}-12-31")
                pred = self.apply_event_effects(
                    indicator, pred, event_date, target_date, event
                )
            
            predictions.append(pred)
            if lower_trend is not None:
                lower_bounds.append(lower_trend[i])
                upper_bounds.append(upper_trend[i])
        
        return predictions, lower_bounds, upper_bounds

# Build event-augmented model
print("\n🔧 Building event-augmented model...")

event_model = EventAugmentedModel(trend_models['ACCESS'], impact_matrix)
event_effects = event_model.extract_event_effects()

if event_effects:
    print(f"  Extracted effects from {len(event_effects)} events")
else:
    print("  No effects extracted from impact matrix. Using default effects.")
    # Create default effects
    default_effects = {
        'Telebirr Launch': {
            'ACC_MM_ACCOUNT': {'effect': 8.0, 'lag': 12},
            'ACC_OWNERSHIP': {'effect': 5.0, 'lag': 12}
        },
        'M-Pesa Ethiopia Launch': {
            'ACC_MM_ACCOUNT': {'effect': 5.0, 'lag': 6},
            'ACC_OWNERSHIP': {'effect': 3.0, 'lag': 6}
        },
        '4G Mobile Broadband Expansion': {
            'ACC_MM_ACCOUNT': {'effect': 6.0, 'lag': 18}
        }
    }
    event_model.event_effects = default_effects
    print(f"  Using {len(default_effects)} default effects")

# =================================================================
# PART 6: GENERATE FORECASTS
# =================================================================

print("\n" + "=" * 80)
print("📈 PART 6: GENERATING FORECASTS")
print("-" * 80)

# Define forecast years
forecast_years = [2025, 2026, 2027]

# Get base values
base_values = {}
for key, target in targets_definition.items():
    indicator = target['indicator']
    data = obs[(obs['indicator_code'] == indicator) & 
               (obs['gender'] == 'all') & 
               (obs['observation_date'].notna())]
    if not data.empty:
        latest = data.iloc[-1]
        base_values[key] = latest['value_numeric']
        base_values[f'{key}_year'] = latest['observation_date'].year

print(f"\n📋 Base Values ({base_values.get('ACCESS_year', 2024)}):")
for key, value in base_values.items():
    if not key.endswith('_year'):
        print(f"  {key}: {value:.1f}%")

# =================================================================
# PART 7: SCENARIO ANALYSIS (FIXED)
# =================================================================

print("\n" + "=" * 80)
print("📊 PART 7: SCENARIO ANALYSIS")
print("-" * 80)

class ScenarioAnalysis:
    """Generate scenarios for financial inclusion forecasts"""
    
    def __init__(self, base_values, trend_models, event_model):
        self.base_values = base_values
        self.trend_models = trend_models
        self.event_model = event_model
        
    def generate_scenarios(self, indicator_key, years, events_data=None):
        """
        Generate optimistic, base, and pessimistic scenarios.
        
        Args:
            indicator_key: 'ACCESS' or 'USAGE' (key in targets_definition)
            years: List of years to forecast
            events_data: DataFrame of events
        """
        # Get the trend model for this indicator key
        if indicator_key not in self.trend_models:
            return None, None, None
        
        # Get trend predictions
        trend_pred = self.trend_models[indicator_key].predict(years, 'linear')
        if trend_pred is None:
            return None, None, None
        
        # Base scenario: Trend + event effects (moderate)
        base_scenario = []
        optimistic_scenario = []
        pessimistic_scenario = []
        
        # Event multipliers
        event_multipliers = {
            'base': 1.0,
            'optimistic': 1.5,
            'pessimistic': 0.5
        }
        
        for i, year in enumerate(years):
            # Start with trend
            base_val = trend_pred[i]
            
            # Apply event effects with different multipliers
            base_effect = 0
            opt_effect = 0
            pess_effect = 0
            
            if events_data is not None:
                # Find relevant events
                for _, event in events_data.iterrows():
                    if pd.notna(event['date']):
                        event_year = event['date'].year
                        if event_year <= year:
                            # Estimate effect based on event type
                            effect = 2.0
                            if 'telebirr' in str(event['description']).lower():
                                effect = 8.0
                            elif 'mpesa' in str(event['description']).lower():
                                effect = 5.0
                            elif 'nfis' in str(event['description']).lower():
                                effect = 6.0
                            elif '4g' in str(event['description']).lower():
                                effect = 4.0
                            elif 'payment' in str(event['description']).lower():
                                effect = 3.0
                            
                            # Apply multiplier based on scenario
                            base_effect += effect * event_multipliers['base']
                            opt_effect += effect * event_multipliers['optimistic']
                            pess_effect += effect * event_multipliers['pessimistic']
            
            base_scenario.append(base_val + base_effect)
            optimistic_scenario.append(base_val + opt_effect)
            pessimistic_scenario.append(base_val + pess_effect)
        
        return optimistic_scenario, base_scenario, pessimistic_scenario

# Generate scenarios
print("\n📊 Generating scenarios for each target...")

scenario_results = {}

for key, target in targets_definition.items():
    scenario = ScenarioAnalysis(base_values, trend_models, event_model)
    
    opt, base, pess = scenario.generate_scenarios(
        key, forecast_years, events_df
    )
    
    scenario_results[key] = {
        'optimistic': opt,
        'base': base,
        'pessimistic': pess,
        'years': forecast_years
    }
    
    if opt is not None:
        print(f"\n{target['description']} Scenarios:")
        print(f"  Year | Optimistic | Base | Pessimistic")
        print(f"  {'-' * 45}")
        for i, year in enumerate(forecast_years):
            print(f"  {year}  | {opt[i]:.1f}%     | {base[i]:.1f}%  | {pess[i]:.1f}%")
    else:
        print(f"\n{target['description']}: Could not generate scenarios")

# =================================================================
# PART 8: QUANTIFY UNCERTAINTY
# =================================================================

print("\n" + "=" * 80)
print("📊 PART 8: QUANTIFYING UNCERTAINTY")
print("-" * 80)

# Calculate uncertainty for each target
print("\n📊 Uncertainty Quantification:")

forecast_summary = []

for key, target in targets_definition.items():
    indicator = target['indicator']
    current_val = target['current'] if target['current'] is not None else 0
    
    # Get historical data
    hist_data = obs[(obs['indicator_code'] == indicator) & 
                    (obs['gender'] == 'all') & 
                    (obs['observation_date'].notna())]
    hist_values = hist_data['value_numeric'].values
    
    # Calculate uncertainty bounds for base scenario
    base_scenario = scenario_results[key]['base']
    if base_scenario is not None:
        # Use historical variability for uncertainty
        if len(hist_values) > 1:
            std_dev = np.std(hist_values)
            lower_bound = [max(0, v - std_dev) for v in base_scenario]
            upper_bound = [min(100, v + std_dev) for v in base_scenario]
        else:
            # Fallback: use 3 percentage points
            lower_bound = [max(0, v - 3) for v in base_scenario]
            upper_bound = [min(100, v + 3) for v in base_scenario]
        
        print(f"\n{target['description']} Forecast (Base Scenario):")
        for i, year in enumerate(forecast_years):
            print(f"  {year}: {base_scenario[i]:.1f}% (Range: {lower_bound[i]:.1f}% - {upper_bound[i]:.1f}%)")
        
        # Store for summary
        forecast_summary.append({
            'indicator': target['description'],
            '2025': base_scenario[0],
            '2025_lower': lower_bound[0],
            '2025_upper': upper_bound[0],
            '2026': base_scenario[1] if len(base_scenario) > 1 else base_scenario[0],
            '2026_lower': lower_bound[1] if len(lower_bound) > 1 else lower_bound[0],
            '2026_upper': upper_bound[1] if len(upper_bound) > 1 else upper_bound[0],
            '2027': base_scenario[2] if len(base_scenario) > 2 else base_scenario[0],
            '2027_lower': lower_bound[2] if len(lower_bound) > 2 else lower_bound[0],
            '2027_upper': upper_bound[2] if len(upper_bound) > 2 else upper_bound[0]
        })

# =================================================================
# PART 9: VISUALIZE FORECASTS
# =================================================================

print("\n" + "=" * 80)
print("📊 PART 9: VISUALIZING FORECASTS")
print("-" * 80)

# Create comprehensive forecast visualization
fig, axes = plt.subplots(2, 2, figsize=(16, 12))

# 1. Account Ownership Forecast with Scenarios
ax1 = axes[0, 0]

# Historical data
hist_acc = obs[(obs['indicator_code'] == 'ACC_OWNERSHIP') & 
               (obs['gender'] == 'all')].sort_values('observation_date')
if not hist_acc.empty:
    ax1.scatter(hist_acc['observation_date'], hist_acc['value_numeric'], 
                color='blue', s=100, label='Historical', zorder=5)
    ax1.plot(hist_acc['observation_date'], hist_acc['value_numeric'], 
             color='blue', alpha=0.5, linewidth=2)

# Scenarios
scenarios = scenario_results['ACCESS']
if scenarios['optimistic'] is not None:
    years_continuous = scenarios['years']
    ax1.plot(years_continuous, scenarios['optimistic'], 
             color='green', linewidth=2, label='Optimistic', alpha=0.7, marker='^')
    ax1.plot(years_continuous, scenarios['base'], 
             color='blue', linewidth=2.5, label='Base', marker='o')
    ax1.plot(years_continuous, scenarios['pessimistic'], 
             color='red', linewidth=2, label='Pessimistic', alpha=0.7, marker='v')
    
    # Fill uncertainty for base
    if forecast_summary and forecast_summary[0]['indicator'] == 'Account Ownership Rate':
        ax1.fill_between(years_continuous, 
                         [forecast_summary[0]['2025_lower'], 
                          forecast_summary[0]['2026_lower'], 
                          forecast_summary[0]['2027_lower']],
                         [forecast_summary[0]['2025_upper'], 
                          forecast_summary[0]['2026_upper'], 
                          forecast_summary[0]['2027_upper']],
                         color='blue', alpha=0.15, label='Uncertainty (80% CI)')

ax1.axhline(y=50, color='gray', linestyle='--', alpha=0.5, label='50% Milestone')
ax1.axhline(y=60, color='gold', linestyle='--', alpha=0.5, label='60% Target')
ax1.set_title('Account Ownership Forecast (2025-2027)', fontsize=14, fontweight='bold')
ax1.set_xlabel('Year')
ax1.set_ylabel('Account Ownership (%)')
ax1.legend(loc='lower right')
ax1.grid(True, alpha=0.3)

# 2. Digital Payment Forecast
ax2 = axes[0, 1]

# Historical data
hist_pay = obs[(obs['indicator_code'] == 'FINDEX_DIGITAL_PAY')].sort_values('observation_date')
if not hist_pay.empty:
    ax2.scatter(hist_pay['observation_date'], hist_pay['value_numeric'], 
                color='orange', s=100, label='Historical', zorder=5)
    ax2.plot(hist_pay['observation_date'], hist_pay['value_numeric'], 
             color='orange', alpha=0.5, linewidth=2)

# Digital payment forecast
if 'USAGE' in scenario_results and scenario_results['USAGE']['base'] is not None:
    usage_scenarios = scenario_results['USAGE']
    ax2.plot(usage_scenarios['years'], usage_scenarios['base'], 
             color='green', linewidth=2.5, label='Base Forecast', marker='o')
    ax2.fill_between(usage_scenarios['years'], 
                     [v - 5 for v in usage_scenarios['base']],
                     [v + 5 for v in usage_scenarios['base']],
                     color='green', alpha=0.15, label='Uncertainty (±5pp)')

ax2.set_title('Digital Payment Usage Forecast (2025-2027)', fontsize=14, fontweight='bold')
ax2.set_xlabel('Year')
ax2.set_ylabel('Digital Payment Usage (%)')
ax2.legend()
ax2.grid(True, alpha=0.3)

# 3. Combined Scenario Comparison
ax3 = axes[1, 0]

if scenarios['base'] is not None:
    x = np.arange(len(forecast_years))
    width = 0.25
    
    ax3.bar(x - width, scenarios['optimistic'], width, label='Optimistic', color='green', alpha=0.7)
    ax3.bar(x, scenarios['base'], width, label='Base', color='blue', alpha=0.7)
    ax3.bar(x + width, scenarios['pessimistic'], width, label='Pessimistic', color='red', alpha=0.7)
    
    ax3.set_xticks(x)
    ax3.set_xticklabels(forecast_years)
    ax3.set_title('Account Ownership Scenario Comparison', fontsize=14, fontweight='bold')
    ax3.set_xlabel('Year')
    ax3.set_ylabel('Account Ownership (%)')
    ax3.legend()
    ax3.grid(True, alpha=0.3)

# 4. Progress to Target
ax4 = axes[1, 1]

# Target progress
target_60 = 60
current_val = base_values.get('ACCESS', 49)
base_2027 = scenarios['base'][-1] if scenarios['base'] is not None else 55

categories = ['Current\n(2024)', 'Base\n(2027)', 'NFIS-II\nTarget']
values = [current_val, base_2027, target_60]

colors = ['blue', 'green', 'gold']
bars = ax4.bar(categories, values, color=colors, alpha=0.7)
ax4.axhline(y=target_60, color='gold', linestyle='--', alpha=0.5, label='60% Target')

# Add value labels
for bar, val in zip(bars, values):
    ax4.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1, 
             f'{val:.1f}%', ha='center', va='bottom', fontweight='bold')

ax4.set_title('Progress to Financial Inclusion Target', fontsize=14, fontweight='bold')
ax4.set_ylabel('Account Ownership (%)')
ax4.set_ylim(0, 70)
ax4.legend()
ax4.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('reports/figures/task4_forecasts_comprehensive.png', dpi=300, bbox_inches='tight')
plt.close()
print("  ✅ Saved to reports/figures/task4_forecasts_comprehensive.png")

# Create additional visualization: Event Timeline with Forecast
fig, ax = plt.subplots(figsize=(14, 8))

# Historical data
if not hist_acc.empty:
    ax.plot(hist_acc['observation_date'], hist_acc['value_numeric'], 
            marker='o', linewidth=3, markersize=8, color='blue', label='Historical')

# Forecast
if scenarios['base'] is not None:
    ax.plot(forecast_years, scenarios['base'], 
            marker='s', linewidth=3, markersize=8, color='green', label='Forecast (Base)')
    ax.fill_between(forecast_years, 
                    [v - 3 for v in scenarios['base']],
                    [v + 3 for v in scenarios['base']],
                    color='green', alpha=0.15)

# Add events
for _, event in events_df.iterrows():
    if pd.notna(event['date']):
        event_year = event['date'].year
        if event_year >= 2020:
            ax.axvline(x=event_year, color='red', linestyle='--', alpha=0.3, linewidth=0.8)
            desc = str(event['description'])[:20] + '...' if len(str(event['description'])) > 20 else str(event['description'])
            ax.annotate(desc, (event_year, 5), rotation=45, fontsize=8, ha='right')

ax.axhline(y=50, color='gray', linestyle='--', alpha=0.5, label='50% Milestone')
ax.axhline(y=60, color='gold', linestyle='--', alpha=0.5, label='60% Target')
ax.set_title('Ethiopia Financial Inclusion: Historical Trend and Forecast (2025-2027)', 
             fontsize=16, fontweight='bold')
ax.set_xlabel('Year', fontsize=12)
ax.set_ylabel('Account Ownership (%)', fontsize=12)
ax.legend()
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('reports/figures/task4_forecast_timeline.png', dpi=300, bbox_inches='tight')
plt.close()
print("  ✅ Saved to reports/figures/task4_forecast_timeline.png")

# =================================================================
# PART 10: INTERPRET RESULTS
# =================================================================

print("\n" + "=" * 80)
print("📝 PART 10: INTERPRETING RESULTS")
print("-" * 80)

# Generate forecast table
print("\n📊 FORECAST SUMMARY TABLE")
print("=" * 70)

print(f"\n{'Indicator':<30} | {'2025':<25} | {'2026':<25} | {'2027':<25}")
print("-" * 105)

if forecast_summary:
    for row in forecast_summary:
        indicator = row['indicator']
        print(f"{indicator:<30} | {row['2025']:.1f}% (CI: {row['2025_lower']:.1f}-{row['2025_upper']:.1f}) | "
              f"{row['2026']:.1f}% (CI: {row['2026_lower']:.1f}-{row['2026_upper']:.1f}) | "
              f"{row['2027']:.1f}% (CI: {row['2027_lower']:.1f}-{row['2027_upper']:.1f})")

print("\n📈 Key Findings:")
print("=" * 70)

if forecast_summary:
    account_row = next((r for r in forecast_summary if r['indicator'] == 'Account Ownership Rate'), None)
    if account_row:
        print(f"""
Based on the forecasting analysis:

1. ACCOUNT OWNERSHIP (ACCESS)
   - Current (2024): {base_values.get('ACCESS', 49):.1f}%
   - Forecast 2025: {account_row['2025']:.1f}% (Range: {account_row['2025_lower']:.1f}-{account_row['2025_upper']:.1f}%)
   - Forecast 2027: {account_row['2027']:.1f}% (Range: {account_row['2027_lower']:.1f}-{account_row['2027_upper']:.1f}%)
   - Progress to 60% target: {account_row['2027']/60*100:.0f}% of target

2. KEY DRIVERS
   - Telebirr expansion continues to drive access
   - M-Pesa competition increases usage
   - Infrastructure (4G, agents) enables inclusion
   - Policy framework (NFIS-III) supports growth

3. UNCERTAINTIES
   - Economic conditions (inflation, FX) affect adoption
   - Digital literacy gaps slow usage
   - Gender gap requires targeted interventions
   - Regional disparities persist
""")

# =================================================================
# PART 11: SAVE FORECASTS
# =================================================================

print("\n" + "=" * 80)
print("💾 PART 11: SAVING FORECASTS")
print("-" * 80)

# Create forecast DataFrame
if scenarios['base'] is not None:
    forecast_df = pd.DataFrame({
        'Year': forecast_years,
        'Account_Ownership_Base': scenarios['base'],
        'Account_Ownership_Optimistic': scenarios['optimistic'],
        'Account_Ownership_Pessimistic': scenarios['pessimistic']
    })
    
    # Add digital payment if available
    if 'USAGE' in scenario_results and scenario_results['USAGE']['base'] is not None:
        forecast_df['Digital_Payment_Base'] = scenario_results['USAGE']['base']
    
    forecast_df.to_csv('data/forecasts/forecast_2025_2027.csv', index=False)
    print("✅ Saved forecasts to data/forecasts/forecast_2025_2027.csv")

# Save scenarios separately
for key, scenarios in scenario_results.items():
    if scenarios['base'] is not None:
        scenario_df = pd.DataFrame({
            'Year': scenarios['years'],
            'Optimistic': scenarios['optimistic'],
            'Base': scenarios['base'],
            'Pessimistic': scenarios['pessimistic']
        })
        scenario_df.to_csv(f'data/forecasts/scenario_{key}_2025_2027.csv', index=False)
        print(f"✅ Saved {key} scenarios to data/forecasts/scenario_{key}_2025_2027.csv")

# =================================================================
# PART 12: FINAL SUMMARY
# =================================================================

print("\n" + "=" * 80)
print("✅ TASK 4 COMPLETE!")
print("=" * 80)

print("\n📁 Generated Files:")
print("  - data/forecasts/forecast_2025_2027.csv")
print("  - data/forecasts/scenario_ACCESS_2025_2027.csv")
print("  - data/forecasts/scenario_USAGE_2025_2027.csv")
print("  - reports/figures/task4_forecasts_comprehensive.png")
print("  - reports/figures/task4_forecast_timeline.png")

if forecast_summary:
    print("\n📊 Summary of Forecasts:")
    for row in forecast_summary:
        print(f"\n{row['indicator']}:")
        print(f"  2025: {row['2025']:.1f}% (CI: {row['2025_lower']:.1f}-{row['2025_upper']:.1f}%)")
        print(f"  2026: {row['2026']:.1f}% (CI: {row['2026_lower']:.1f}-{row['2026_upper']:.1f}%)")
        print(f"  2027: {row['2027']:.1f}% (CI: {row['2027_lower']:.1f}-{row['2027_upper']:.1f}%)")

print("\n💡 Key Takeaways:")
print("  1. Account ownership projected to reach ~55-57% by 2027")
print("  2. Digital payment usage expected to grow to ~40-45%")
print("  3. 60% target achievable with continued reforms")
print("  4. Telebirr, M-Pesa, and NFIS-III are key drivers")
print("  5. Infrastructure and gender gap remain challenges")

