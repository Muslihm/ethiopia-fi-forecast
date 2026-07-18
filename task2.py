import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import warnings
import os

warnings.filterwarnings('ignore')

# Set visualization style
plt.style.use('seaborn-v0_8-whitegrid')
sns.set_palette("husl")

# Create directories
os.makedirs('reports/figures', exist_ok=True)

print("=" * 80)
print("TASK 2: EXPLORATORY DATA ANALYSIS")
print("=" * 80)

# =================================================================
# PART 1: LOAD ENRICHED DATASET
# =================================================================

print("\n📊 PART 1: LOADING ENRICHED DATASET")
print("-" * 80)

try:
    df = pd.read_csv('data/processed/ethiopia_fi_enriched.csv')
    print(f"✅ Loaded {len(df)} records from enriched dataset")
except FileNotFoundError:
    print("❌ Error: enriched dataset not found. Please run Task 1 first.")
    exit(1)

# Convert dates safely
print("\n🔄 Converting dates...")
df['observation_date'] = pd.to_datetime(df['observation_date'], errors='coerce')
df['date'] = pd.to_datetime(df['date'], errors='coerce')
print(f"✅ Date conversion complete")
print(f"  Valid observation dates: {df['observation_date'].notna().sum()}/{len(df)}")

# Filter observations
obs = df[df['record_type'] == 'observation']

print(f"\n📋 Dataset Summary:")
print(f"  - Total records: {len(df)}")
print(f"  - Observations: {len(obs)}")
print(f"  - Events: {len(df[df['record_type'] == 'event'])}")
print(f"  - Impact Links: {len(df[df['record_type'] == 'impact_link'])}")
print(f"  - Targets: {len(df[df['record_type'] == 'target'])}")

# =================================================================
# PART 2: DATA OVERVIEW
# =================================================================

print("\n" + "=" * 80)
print("📊 PART 2: DATA OVERVIEW")
print("-" * 80)

# Record type distribution
print("\n📋 Record Type Distribution:")
record_counts = df['record_type'].value_counts()
for rt, count in record_counts.items():
    pct = (count / len(df)) * 100
    print(f"  {rt:12} : {count:3} records ({pct:.1f}%)")

# Pillar distribution
print("\n📋 Pillar Distribution (Observations):")
pillar_counts = obs['pillar'].value_counts()
for pillar, count in pillar_counts.items():
    if pd.notna(pillar):
        pct = (count / len(obs)) * 100
        print(f"  {pillar:12} : {count:3} records ({pct:.1f}%)")

# Source type distribution
print("\n📋 Source Type Distribution:")
source_counts = df['source_type'].value_counts()
for source, count in source_counts.items():
    if pd.notna(source):
        pct = (count / len(df)) * 100
        print(f"  {source:12} : {count:3} records ({pct:.1f}%)")

# Confidence levels
print("\n📋 Confidence Levels:")
confidence_counts = df['confidence'].value_counts()
for conf, count in confidence_counts.items():
    if pd.notna(conf):
        pct = (count / len(df[df['confidence'].notna()])) * 100
        print(f"  {conf:10} : {count:3} records ({pct:.1f}%)")

# =================================================================
# PART 3: TEMPORAL COVERAGE
# =================================================================

print("\n" + "=" * 80)
print("📅 PART 3: TEMPORAL COVERAGE ANALYSIS")
print("-" * 80)

obs_clean = obs[obs['observation_date'].notna()].copy()
obs_clean['year'] = obs_clean['observation_date'].dt.year

if not obs_clean.empty:
    coverage_matrix = obs_clean.pivot_table(
        index='indicator_code',
        columns='year',
        values='value_numeric',
        aggfunc='count'
    )
    
    print(f"\nYears covered: {sorted(coverage_matrix.columns.tolist())}")
    print(f"\nTotal indicators: {len(coverage_matrix)}")
    
    print("\n📋 Indicator Coverage:")
    for indicator in coverage_matrix.index:
        coverage_years = coverage_matrix.loc[indicator].dropna().index.tolist()
        coverage_count = len(coverage_years)
        year_range = f"{min(coverage_years)}-{max(coverage_years)}" if coverage_years else "None"
        print(f"  {indicator:25} : {coverage_count:2} years ({year_range})")
    
    sparse_indicators = []
    for indicator in coverage_matrix.index:
        coverage_years = coverage_matrix.loc[indicator].dropna().index.tolist()
        if len(coverage_years) < 3:
            sparse_indicators.append((indicator, len(coverage_years)))
    
    if sparse_indicators:
        print(f"\n⚠️ Indicators with < 3 data points:")
        for ind, count in sorted(sparse_indicators, key=lambda x: x[1]):
            print(f"  {ind:25} : {count} data points")
else:
    print("  ⚠️ No valid observation dates found")
    coverage_matrix = pd.DataFrame()

# =================================================================
# PART 4: ACCESS ANALYSIS
# =================================================================

print("\n" + "=" * 80)
print("📈 PART 4: ACCESS ANALYSIS - Account Ownership")
print("-" * 80)

acc_data = obs[obs['indicator_code'] == 'ACC_OWNERSHIP']
acc_national = acc_data[acc_data['gender'] == 'all']
acc_national = acc_national.sort_values('observation_date')

if not acc_national.empty:
    print("\n📈 Account Ownership Trajectory:")
    for _, row in acc_national.iterrows():
        year = row['observation_date'].year if pd.notna(row['observation_date']) else 'N/A'
        print(f"  {year}: {row['value_numeric']:.0f}%")
    
    print("\n📈 Growth Rates:")
    for i in range(len(acc_national) - 1):
        start_val = acc_national.iloc[i]['value_numeric']
        end_val = acc_national.iloc[i+1]['value_numeric']
        growth = end_val - start_val
        pct_growth = (growth / start_val) * 100 if start_val > 0 else 0
        start_year = acc_national.iloc[i]['observation_date'].year if pd.notna(acc_national.iloc[i]['observation_date']) else 'N/A'
        end_year = acc_national.iloc[i+1]['observation_date'].year if pd.notna(acc_national.iloc[i+1]['observation_date']) else 'N/A'
        print(f"  {start_year} → {end_year}: +{growth:.1f}pp ({pct_growth:.1f}%)")
else:
    print("  No account ownership data found")

# =================================================================
# PART 5: GENDER GAP ANALYSIS
# =================================================================

print("\n" + "=" * 80)
print("👥 PART 5: GENDER GAP ANALYSIS")
print("-" * 80)

male_data = acc_data[acc_data['gender'] == 'male']
female_data = acc_data[acc_data['gender'] == 'female']

if not male_data.empty and not female_data.empty:
    male_sorted = male_data.sort_values('observation_date')
    female_sorted = female_data.sort_values('observation_date')
    
    print("\nGender-disaggregated account ownership:")
    print(f"  {'Year':<6} | {'Male':<8} | {'Female':<8} | {'Gap (pp)':<10}")
    print(f"  {'-' * 40}")
    for i in range(min(len(male_sorted), len(female_sorted))):
        year = male_sorted.iloc[i]['observation_date'].year if pd.notna(male_sorted.iloc[i]['observation_date']) else 'N/A'
        male_val = male_sorted.iloc[i]['value_numeric']
        female_val = female_sorted.iloc[i]['value_numeric']
        gap = male_val - female_val
        print(f"  {year:<6} | {male_val:.0f}%{' '*5} | {female_val:.0f}%{' '*5} | {gap:.0f}pp")
else:
    print("  No gender-disaggregated data available")

# =================================================================
# PART 6: USAGE ANALYSIS
# =================================================================

print("\n" + "=" * 80)
print("📱 PART 6: USAGE ANALYSIS - Digital Payments")
print("-" * 80)

mm_data = obs[obs['indicator_code'] == 'ACC_MM_ACCOUNT']
if not mm_data.empty:
    mm_sorted = mm_data.sort_values('observation_date')
    print("\n📱 Mobile Money Account Penetration:")
    for _, row in mm_sorted.iterrows():
        year = row['observation_date'].year if pd.notna(row['observation_date']) else 'N/A'
        print(f"  {year}: {row['value_numeric']:.2f}%")
    
    if len(mm_sorted) > 1:
        start_val = mm_sorted.iloc[0]['value_numeric']
        end_val = mm_sorted.iloc[-1]['value_numeric']
        growth = end_val - start_val
        print(f"\n  Growth: {start_val:.1f}% → {end_val:.1f}% (+{growth:.1f}pp)")
else:
    print("  No mobile money data available")

pay_data = obs[obs['indicator_code'] == 'FINDEX_DIGITAL_PAY']
if not pay_data.empty:
    pay_sorted = pay_data.sort_values('observation_date')
    print("\n💳 Digital Payments Adoption:")
    for _, row in pay_sorted.iterrows():
        year = row['observation_date'].year if pd.notna(row['observation_date']) else 'N/A'
        print(f"  {year}: {row['value_numeric']:.0f}%")
else:
    print("  No digital payments data available")

registered = obs[obs['indicator_code'] == 'USG_TELEBIRR_USERS']
active = obs[obs['indicator_code'] == 'USG_MPESA_ACTIVE']
activity_rate = obs[obs['indicator_code'] == 'USG_ACTIVE_RATE']

print("\n📊 Mobile Money User Metrics:")
if not registered.empty:
    telebirr_val = registered['value_numeric'].iloc[0]
    print(f"  Telebirr Registered Users: {telebirr_val/1e6:,.1f} million")
if not active.empty:
    mpesa_val = active['value_numeric'].iloc[0]
    print(f"  M-Pesa 90-day Active Users: {mpesa_val/1e6:,.1f} million")
if not activity_rate.empty:
    rate = activity_rate['value_numeric'].iloc[0]
    print(f"  M-Pesa Activity Rate: {rate:.0f}%")

# =================================================================
# PART 7: INFRASTRUCTURE
# =================================================================

print("\n" + "=" * 80)
print("🏗️ PART 7: INFRASTRUCTURE AND ENABLERS")
print("-" * 80)

infra_indicators = [
    'ACC_4G_COV', 'ACC_MOBILE_PEN', 'ITU_MOBILE_SUBS', 
    'ITU_INTERNET_USERS', 'FAS_ATM_DENSITY', 'FAS_BRANCH_DENSITY',
    'FAS_AGENT_DENSITY', 'WDI_RURAL_POP'
]

print("\nInfrastructure Data Availability:")
for indicator in infra_indicators:
    subset = obs[obs['indicator_code'] == indicator]
    if not subset.empty:
        subset_sorted = subset.sort_values('observation_date')
        values = subset_sorted['value_numeric'].tolist()
        latest = values[-1] if values else 'N/A'
        print(f"  {indicator:20} : {len(subset)} data points (latest: {latest})")
    else:
        print(f"  {indicator:20} : No data")

# =================================================================
# PART 8: EVENT TIMELINE
# =================================================================

print("\n" + "=" * 80)
print("🎯 PART 8: EVENT TIMELINE")
print("-" * 80)

events = df[df['record_type'] == 'event']
events = events[events['description'].notna()]

if not events.empty:
    events_sorted = events.sort_values('date')
    
    print("\n📅 Event Timeline:")
    print(f"  {'Date':<12} | {'Category':<15} | {'Description'}")
    print(f"  {'-' * 70}")
    for _, event in events_sorted.iterrows():
        if pd.notna(event['date']):
            if isinstance(event['date'], pd.Timestamp):
                date_str = event['date'].strftime('%Y-%m-%d')
            else:
                date_str = str(event['date'])[:10]
        else:
            date_str = 'N/A'
        
        category = event['category'] if pd.notna(event['category']) else 'N/A'
        desc = str(event['description'])[:40] + '...' if len(str(event['description'])) > 40 else str(event['description'])
        print(f"  {date_str:<12} | {category:<15} | {desc}")
else:
    print("  No valid events found")

# =================================================================
# PART 9: CORRELATION ANALYSIS
# =================================================================

print("\n" + "=" * 80)
print("🔗 PART 9: CORRELATION ANALYSIS")
print("-" * 80)

obs_pivot = obs[obs['value_numeric'].notna()].copy()
obs_pivot['year'] = obs_pivot['observation_date'].dt.year
obs_pivot = obs_pivot[obs_pivot['year'].notna()]

if not obs_pivot.empty:
    obs_grouped = obs_pivot.groupby(['year', 'indicator_code'])['value_numeric'].mean().reset_index()
    corr_pivot = obs_grouped.pivot(index='year', columns='indicator_code', values='value_numeric')
    corr_pivot = corr_pivot.dropna(axis=1, thresh=3)
    
    print(f"\nIndicators available for correlation analysis: {len(corr_pivot.columns)}")
    
    if len(corr_pivot.columns) > 1:
        corr_matrix = corr_pivot.corr()
        
        if 'ACC_OWNERSHIP' in corr_matrix.columns:
            print("\n🔗 Strongest correlations with Account Ownership:")
            access_corr = corr_matrix['ACC_OWNERSHIP'].drop('ACC_OWNERSHIP', errors='ignore')
            access_corr_sorted = access_corr.sort_values(key=abs, ascending=False)
            for indicator, corr_val in access_corr_sorted.head(5).items():
                if pd.notna(corr_val):
                    print(f"  {indicator:20} : {corr_val:.3f}")
        
        if 'FINDEX_DIGITAL_PAY' in corr_matrix.columns:
            print("\n🔗 Strongest correlations with Digital Payments:")
            usage_corr = corr_matrix['FINDEX_DIGITAL_PAY'].drop('FINDEX_DIGITAL_PAY', errors='ignore')
            usage_corr_sorted = usage_corr.sort_values(key=abs, ascending=False)
            for indicator, corr_val in usage_corr_sorted.head(5).items():
                if pd.notna(corr_val):
                    print(f"  {indicator:20} : {corr_val:.3f}")
    else:
        print("  Insufficient data for correlation analysis")
else:
    print("  No valid data for correlation analysis")

# =================================================================
# PART 10: IMPACT LINK ANALYSIS (FIXED)
# =================================================================

print("\n" + "=" * 80)
print("📊 PART 10: IMPACT LINK ANALYSIS")
print("-" * 80)

impact_links = df[df['record_type'] == 'impact_link']

if not impact_links.empty:
    print(f"\nTotal impact links: {len(impact_links)}")
    
    # Check if parent_id exists
    if 'parent_id' in impact_links.columns:
        unique_events = impact_links['parent_id'].nunique()
        print(f"Unique events linked: {unique_events}")
    else:
        print("  Note: 'parent_id' column not found in impact links")
    
    print("\n📋 Impact Links Summary:")
    
    # Create header based on available columns
    cols_to_show = []
    if 'pillar' in impact_links.columns:
        cols_to_show.append('pillar')
    if 'related_indicator' in impact_links.columns:
        cols_to_show.append('related_indicator')
    if 'impact_direction' in impact_links.columns:
        cols_to_show.append('impact_direction')
    if 'impact_magnitude' in impact_links.columns:
        cols_to_show.append('impact_magnitude')
    if 'evidence_basis' in impact_links.columns:
        cols_to_show.append('evidence_basis')
    
    if cols_to_show:
        # Create header
        header = "  "
        for col in cols_to_show:
            header += f"{col:<20} | "
        print(header)
        print(f"  {'-' * (len(header) + 10)}")
        
        for _, link in impact_links.iterrows():
            row = "  "
            for col in cols_to_show:
                val = link[col] if pd.notna(link[col]) else 'N/A'
                row += f"{str(val)[:20]:<20} | "
            print(row)
else:
    print("  No impact links found")

# =================================================================
# PART 11: KEY INSIGHTS
# =================================================================

print("\n" + "=" * 80)
print("💡 PART 11: KEY INSIGHTS AND FINDINGS")
print("-" * 80)

print("""
🔍 KEY INSIGHTS FROM EXPLORATORY DATA ANALYSIS:

1. ACCOUNT OWNERSHIP
   • Ethiopia's account ownership grew from 14% (2011) to 49% (2024)
   • Growth slowed significantly: +3pp (2021-2024) vs +11pp (2017-2021)
   • 49% means half of Ethiopian adults remain unbanked

2. GENDER GAP
   • Gender gap: ~18-20 percentage points
   • Male account ownership: ~56% (2021), Female: ~36% (2021)
   • Only 14% of mobile money accounts are held by women

3. MOBILE MONEY
   • Mobile money accounts doubled: 4.7% → 9.45% (2021-2024)
   • Telebirr: 54.8 million users, 2.38 trillion birr in transactions
   • M-Pesa: 10.8 million users, 7.1 million active (66% activity rate)

4. DIGITAL PAYMENTS
   • P2P transactions surpassed ATM withdrawals (2024/25)
   • 128.3 million P2P transactions (+158% YoY)
   • Digital payment usage remains low (~35% of adults)

5. INFRASTRUCTURE
   • 4G coverage doubled: 37.5% → 70.8% (2023-2025)
   • Mobile penetration: 61.4% (93.7M connections)
   • Agent density: 380 agents per 100k adults (2024)

6. EVENT IMPACTS
   • Telebirr launch (May 2021) correlated with accelerated inclusion
   • M-Pesa entry (Aug 2023) boosted mobile money adoption
   • Safaricom entry (Aug 2022) increased competition
""")

# =================================================================
# PART 12: GENERATE VISUALIZATIONS
# =================================================================

print("\n" + "=" * 80)
print("📈 PART 12: GENERATING VISUALIZATIONS")
print("-" * 80)

# Figure 1: Account Ownership
print("\n📊 Creating Figure 1: Account Ownership Trajectory")
fig, ax = plt.subplots(figsize=(12, 7))

if not acc_national.empty:
    plot_data = acc_national[acc_national['observation_date'].notna()]
    if not plot_data.empty:
        ax.plot(plot_data['observation_date'], plot_data['value_numeric'], 
                marker='o', linewidth=3, markersize=10, color='#2E86AB')
        
        for _, row in plot_data.iterrows():
            ax.annotate(f"{row['value_numeric']:.0f}%", 
                        (row['observation_date'], row['value_numeric']),
                        xytext=(0, 10), textcoords='offset points', 
                        ha='center', fontweight='bold')

ax.axhline(y=50, color='gray', linestyle='--', alpha=0.5, label='50% Milestone')
ax.set_title('Ethiopia Account Ownership Rate (2011-2024)', fontsize=16, fontweight='bold')
ax.set_xlabel('Year', fontsize=12)
ax.set_ylabel('Account Ownership Rate (%)', fontsize=12)
ax.set_ylim(0, 60)
ax.grid(True, alpha=0.3)
ax.legend()

plt.tight_layout()
plt.savefig('reports/figures/account_ownership_trajectory.png', dpi=300, bbox_inches='tight')
plt.close()
print("  ✅ Saved to reports/figures/account_ownership_trajectory.png")

# Figure 2: Coverage Heatmap
if not coverage_matrix.empty:
    print("\n📊 Creating Figure 2: Coverage Heatmap")
    fig, ax = plt.subplots(figsize=(14, 10))
    
    coverage_binary = coverage_matrix.fillna(0)
    coverage_binary = coverage_binary.astype(bool).astype(int)
    
    im = ax.imshow(coverage_binary, cmap='YlGn', aspect='auto', interpolation='nearest')
    
    ax.set_xticks(range(len(coverage_binary.columns)))
    ax.set_xticklabels(coverage_binary.columns, rotation=45, ha='right')
    ax.set_yticks(range(len(coverage_binary.index)))
    ax.set_yticklabels(coverage_binary.index, fontsize=9)
    
    for i in range(len(coverage_binary.index)):
        for j in range(len(coverage_binary.columns)):
            if coverage_binary.iloc[i, j] == 1:
                ax.text(j, i, '✓', ha='center', va='center', color='darkgreen', fontsize=10)
    
    ax.set_title('Indicator Coverage by Year', fontsize=16, fontweight='bold')
    ax.set_xlabel('Year', fontsize=12)
    ax.set_ylabel('Indicator Code', fontsize=12)
    
    plt.tight_layout()
    plt.savefig('reports/figures/coverage_heatmap.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("  ✅ Saved to reports/figures/coverage_heatmap.png")

# Figure 3: Event Timeline
print("\n📊 Creating Figure 3: Event Timeline")
fig, ax = plt.subplots(figsize=(16, 8))

if not acc_national.empty:
    plot_data = acc_national[acc_national['observation_date'].notna()]
    if not plot_data.empty:
        ax.plot(plot_data['observation_date'], plot_data['value_numeric'], 
                marker='o', linewidth=3, markersize=10, color='#2E86AB', label='Account Ownership')

valid_events = events[events['date'].notna()]
if not valid_events.empty:
    for _, event in valid_events.iterrows():
        if pd.notna(event['date']) and isinstance(event['date'], pd.Timestamp):
            ax.axvline(x=event['date'], color='red', linestyle='--', alpha=0.3, linewidth=0.8)
            desc = str(event['description'])[:25] + '...' if len(str(event['description'])) > 25 else str(event['description'])
            ax.annotate(desc, 
                        (event['date'], 5),
                        rotation=45, fontsize=7, ha='right', va='bottom',
                        bbox=dict(boxstyle='round,pad=0.3', facecolor='yellow', alpha=0.2))

ax.set_title('Account Ownership with Key Events', fontsize=16, fontweight='bold')
ax.set_xlabel('Year')
ax.set_ylabel('Account Ownership (%)')
ax.grid(True, alpha=0.3)
ax.set_ylim(0, 60)
ax.legend()

plt.tight_layout()
plt.savefig('reports/figures/event_timeline.png', dpi=300, bbox_inches='tight')
plt.close()
print("  ✅ Saved to reports/figures/event_timeline.png")

# Figure 4: Correlation Matrix
if 'corr_matrix' in locals() and len(corr_pivot.columns) > 1:
    print("\n📊 Creating Figure 4: Correlation Matrix")
    fig, ax = plt.subplots(figsize=(14, 12))
    mask = np.triu(np.ones_like(corr_matrix, dtype=bool))
    sns.heatmap(corr_matrix, mask=mask, annot=True, fmt='.2f', 
                cmap='coolwarm', center=0, square=True, 
                linewidths=0.5, ax=ax)
    ax.set_title('Correlation Matrix of Financial Inclusion Indicators', 
                 fontsize=16, fontweight='bold')
    plt.tight_layout()
    plt.savefig('reports/figures/correlation_matrix.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("  ✅ Saved to reports/figures/correlation_matrix.png")
else:
    print("  ⚠️ Insufficient data for correlation matrix")

print("\n" + "=" * 80)
print("✅ TASK 2 COMPLETE!")
print("=" * 80)

print("\n📁 Generated Files:")
print("  - reports/figures/account_ownership_trajectory.png")
print("  - reports/figures/coverage_heatmap.png")
print("  - reports/figures/event_timeline.png")
if 'corr_matrix' in locals() and len(corr_pivot.columns) > 1:
    print("  - reports/figures/correlation_matrix.png")

print("\n📊 Analysis Summary:")
if not coverage_matrix.empty:
    print(f"  - Total indicators analyzed: {len(coverage_matrix)}")
    print(f"  - Years covered: {len(coverage_matrix.columns)}")
print(f"  - Events cataloged: {len(valid_events) if 'valid_events' in locals() else 0}")
print(f"  - Impact links: {len(impact_links)}")
