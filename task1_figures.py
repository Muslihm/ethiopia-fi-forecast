import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
from datetime import datetime

# Set style
plt.style.use('seaborn-v0_8-whitegrid')
sns.set_palette("husl")

# Create figures directory if it doesn't exist
os.makedirs('reports/figures', exist_ok=True)

print("=" * 80)
print("GENERATING TASK 1 FIGURES")
print("=" * 80)

# Load enriched dataset
df = pd.read_csv('data/processed/ethiopia_fi_enriched.csv')
df['observation_date'] = pd.to_datetime(df['observation_date'], format='mixed')
# Filter observations
obs = df[df['record_type'] == 'observation']

print(f"\n📊 Loaded {len(obs)} observations for visualization")

# ============================================================
# FIGURE 1: Account Ownership Trajectory
# ============================================================
print("\n📈 Creating Figure 1: Account Ownership Trajectory")

fig, ax = plt.subplots(figsize=(12, 7))

# Account ownership data
acc_data = obs[(obs['indicator_code'] == 'ACC_OWNERSHIP') & (obs['gender'] == 'all')]
acc_data = acc_data.sort_values('observation_date')

if not acc_data.empty:
    ax.plot(acc_data['observation_date'], acc_data['value_numeric'], 
            marker='o', linewidth=3, markersize=10, color='#2E86AB')
    
    # Add data labels
    for _, row in acc_data.iterrows():
        ax.annotate(f"{row['value_numeric']:.0f}%", 
                    (row['observation_date'], row['value_numeric']),
                    xytext=(0, 10), textcoords='offset points', 
                    ha='center', fontweight='bold')
    
    # Add growth rate annotations
    for i in range(len(acc_data) - 1):
        start_val = acc_data.iloc[i]['value_numeric']
        end_val = acc_data.iloc[i+1]['value_numeric']
        growth = end_val - start_val
        mid_date = acc_data.iloc[i]['observation_date'] + (acc_data.iloc[i+1]['observation_date'] - acc_data.iloc[i]['observation_date']) / 2
        
        growth_text = f"+{growth:.0f}pp" if growth > 0 else f"{growth:.0f}pp"
        color = 'green' if growth > 0 else 'red'
        
        ax.annotate(growth_text,
                    (mid_date, (start_val + end_val) / 2),
                    ha='center', va='center', fontsize=10, fontweight='bold',
                    color='white',
                    bbox=dict(boxstyle='round,pad=0.3', facecolor=color, alpha=0.7))

# Add horizontal line at 50%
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

# ============================================================
# FIGURE 2: Gender Gap
# ============================================================
print("\n📈 Creating Figure 2: Gender Gap")

fig, ax = plt.subplots(figsize=(12, 7))

# Gender data
male_data = obs[(obs['indicator_code'] == 'ACC_OWNERSHIP') & (obs['gender'] == 'male')]
female_data = obs[(obs['indicator_code'] == 'ACC_OWNERSHIP') & (obs['gender'] == 'female')]

if not male_data.empty and not female_data.empty:
    male_sorted = male_data.sort_values('observation_date')
    female_sorted = female_data.sort_values('observation_date')
    
    ax.plot(male_sorted['observation_date'], male_sorted['value_numeric'], 
            marker='s', linewidth=2.5, markersize=8, label='Male', color='#1f77b4')
    ax.plot(female_sorted['observation_date'], female_sorted['value_numeric'], 
            marker='^', linewidth=2.5, markersize=8, label='Female', color='#ff7f0e')
    
    # Fill between
    ax.fill_between(male_sorted['observation_date'], 
                    male_sorted['value_numeric'], 
                    female_sorted['value_numeric'],
                    alpha=0.2, color='gray', label='Gender Gap')
    
    # Add labels
    for _, row in male_sorted.iterrows():
        ax.annotate(f"{row['value_numeric']:.0f}%", 
                    (row['observation_date'], row['value_numeric']),
                    xytext=(0, 10), textcoords='offset points', 
                    ha='center', fontweight='bold')
    
    for _, row in female_sorted.iterrows():
        ax.annotate(f"{row['value_numeric']:.0f}%", 
                    (row['observation_date'], row['value_numeric']),
                    xytext=(0, -15), textcoords='offset points', 
                    ha='center', fontweight='bold')
    
    ax.set_title('Account Ownership by Gender (2021-2024)', fontsize=14, fontweight='bold')
    ax.set_xlabel('Year', fontsize=12)
    ax.set_ylabel('Account Ownership Rate (%)', fontsize=12)
    ax.legend()
    ax.grid(True, alpha=0.3)
    ax.set_ylim(0, 65)

plt.tight_layout()
plt.savefig('reports/figures/gender_gap.png', dpi=300, bbox_inches='tight')
plt.close()
print("  ✅ Saved to reports/figures/gender_gap.png")

# ============================================================
# FIGURE 3: Mobile Money and Digital Payments
# ============================================================
print("\n📈 Creating Figure 3: Mobile Money and Digital Payments")

fig, ax = plt.subplots(figsize=(12, 7))

# Mobile money data
mm_data = obs[obs['indicator_code'] == 'ACC_MM_ACCOUNT']
if not mm_data.empty:
    mm_sorted = mm_data.sort_values('observation_date')
    ax.plot(mm_sorted['observation_date'], mm_sorted['value_numeric'], 
            marker='o', linewidth=2.5, markersize=8, label='Mobile Money Accounts', color='#FF6B35')
    
    for _, row in mm_sorted.iterrows():
        ax.annotate(f"{row['value_numeric']:.1f}%", 
                    (row['observation_date'], row['value_numeric']),
                    xytext=(0, 10), textcoords='offset points', 
                    ha='center', fontweight='bold')

# Digital payments data
pay_data = obs[obs['indicator_code'] == 'FINDEX_DIGITAL_PAY']
if not pay_data.empty:
    pay_sorted = pay_data.sort_values('observation_date')
    ax.plot(pay_sorted['observation_date'], pay_sorted['value_numeric'], 
            marker='s', linewidth=2.5, markersize=8, label='Digital Payments', color='#4CAF50')
    
    for _, row in pay_sorted.iterrows():
        ax.annotate(f"{row['value_numeric']:.0f}%", 
                    (row['observation_date'], row['value_numeric']),
                    xytext=(0, 10), textcoords='offset points', 
                    ha='center', fontweight='bold')

# Add P2P crossover annotation from the data
p2p_data = obs[obs['indicator_code'] == 'USG_P2P_COUNT']
if not p2p_data.empty:
    crossover_year = p2p_data['observation_date'].max().year
    ax.annotate(f'P2P > ATM\n{crossover_year}', 
                (p2p_data['observation_date'].max(), 0),
                xytext=(5, 5), textcoords='offset points',
                fontsize=12, fontweight='bold',
                bbox=dict(boxstyle='round', facecolor='yellow', alpha=0.3))

ax.set_title('Mobile Money and Digital Payment Adoption', fontsize=16, fontweight='bold')
ax.set_xlabel('Year', fontsize=12)
ax.set_ylabel('Percentage (%)', fontsize=12)
ax.legend()
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('reports/figures/digital_payments_adoption.png', dpi=300, bbox_inches='tight')
plt.close()
print("  ✅ Saved to reports/figures/digital_payments_adoption.png")

# ============================================================
# FIGURE 4: Infrastructure Trends
# ============================================================
print("\n📈 Creating Figure 4: Infrastructure Trends")

fig, axes = plt.subplots(2, 2, figsize=(15, 12))

# 4G Coverage
ax1 = axes[0, 0]
cov_data = obs[obs['indicator_code'] == 'ACC_4G_COV']
if not cov_data.empty:
    cov_sorted = cov_data.sort_values('observation_date')
    ax1.plot(cov_sorted['observation_date'], cov_sorted['value_numeric'], 
             marker='o', linewidth=2.5, markersize=8, color='#2E86AB')
    ax1.set_title('4G Population Coverage', fontsize=12, fontweight='bold')
    ax1.set_xlabel('Year')
    ax1.set_ylabel('Coverage (%)')
    ax1.grid(True, alpha=0.3)

# Mobile Penetration
ax2 = axes[0, 1]
mobile_data = obs[obs['indicator_code'] == 'ACC_MOBILE_PEN']
if not mobile_data.empty:
    mobile_sorted = mobile_data.sort_values('observation_date')
    ax2.plot(mobile_sorted['observation_date'], mobile_sorted['value_numeric'], 
             marker='s', linewidth=2.5, markersize=8, color='#FF6B35')
    ax2.set_title('Mobile Subscription Penetration', fontsize=12, fontweight='bold')
    ax2.set_xlabel('Year')
    ax2.set_ylabel('Penetration (%)')
    ax2.grid(True, alpha=0.3)

# ATM and Branch Density
ax3 = axes[1, 0]
atm_data = obs[obs['indicator_code'] == 'FAS_ATM_DENSITY']
branch_data = obs[obs['indicator_code'] == 'FAS_BRANCH_DENSITY']
if not atm_data.empty:
    atm_sorted = atm_data.sort_values('observation_date')
    ax3.plot(atm_sorted['observation_date'], atm_sorted['value_numeric'], 
             marker='^', linewidth=2.5, label='ATM Density', color='#4CAF50')
if not branch_data.empty:
    branch_sorted = branch_data.sort_values('observation_date')
    ax3.plot(branch_sorted['observation_date'], branch_sorted['value_numeric'], 
             marker='v', linewidth=2.5, label='Branch Density', color='#FF6B35')
ax3.set_title('ATM and Branch Density (per 100k adults)', fontsize=12, fontweight='bold')
ax3.set_xlabel('Year')
ax3.set_ylabel('Density')
ax3.legend()
ax3.grid(True, alpha=0.3)

# Agent Density
ax4 = axes[1, 1]
agent_data = obs[obs['indicator_code'] == 'FAS_AGENT_DENSITY']
if not agent_data.empty:
    agent_sorted = agent_data.sort_values('observation_date')
    ax4.plot(agent_sorted['observation_date'], agent_sorted['value_numeric'], 
             marker='D', linewidth=2.5, markersize=8, color='#9B59B6')
    ax4.set_title('Mobile Money Agent Density (per 100k adults)', fontsize=12, fontweight='bold')
    ax4.set_xlabel('Year')
    ax4.set_ylabel('Agents per 100k adults')
    ax4.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('reports/figures/infrastructure_trends.png', dpi=300, bbox_inches='tight')
plt.close()
print("  ✅ Saved to reports/figures/infrastructure_trends.png")

# ============================================================
# ============================================================
# FIGURE 5: Event Timeline
# ============================================================
print("\n📈 Creating Figure 5: Event Timeline")

fig, ax = plt.subplots(figsize=(16, 8))

# Account ownership data
acc_data = obs[(obs['indicator_code'] == 'ACC_OWNERSHIP') & (obs['gender'] == 'all')]
if not acc_data.empty:
    acc_sorted = acc_data.sort_values('observation_date')
    ax.plot(acc_sorted['observation_date'], acc_sorted['value_numeric'], 
            marker='o', linewidth=3, markersize=10, color='#2E86AB', label='Account Ownership')

# Get events and filter out invalid dates
events = df[df['record_type'] == 'event'].copy()
# Convert dates and drop invalid ones
events['date'] = pd.to_datetime(events['date'], format='mixed', errors='coerce')
events_sorted = events.dropna(subset=['date']).sort_values('date')

# Add event markers only for valid events
if not events_sorted.empty:
    for idx, event in events_sorted.iterrows():
        event_date = event['date']
        # Add vertical line
        ax.axvline(x=event_date, color='red', linestyle='--', alpha=0.3, linewidth=0.8)
        # Add event label at bottom
        y_pos = 5  # Fixed position at bottom
        label = event['description'][:25] + '...' if len(str(event['description'])) > 25 else str(event['description'])
        ax.annotate(label, 
                    (event_date, y_pos),
                    rotation=45, fontsize=7, ha='right', va='bottom',
                    bbox=dict(boxstyle='round,pad=0.3', facecolor='yellow', alpha=0.2))
    
    print(f"  📝 Plotted {len(events_sorted)} events")
else:
    print("  ⚠️ No valid events found to plot")

ax.set_title('Account Ownership with Key Events', fontsize=16, fontweight='bold')
ax.set_xlabel('Year')
ax.set_ylabel('Account Ownership (%)')
ax.grid(True, alpha=0.3)
ax.set_ylim(0, 65)
ax.legend()

plt.tight_layout()
plt.savefig('reports/figures/event_timeline.png', dpi=300, bbox_inches='tight')
plt.close()
print("  ✅ Saved to reports/figures/event_timeline.png")

# ============================================================
# FIGURE 6: Coverage Heatmap
# ============================================================
print("\n📈 Creating Figure 6: Coverage Heatmap")

# Create coverage matrix
obs_clean = obs[obs['observation_date'].notna()].copy()
obs_clean['year'] = obs_clean['observation_date'].dt.year

# Pivot for coverage
coverage_matrix = obs_clean.pivot_table(
    index='indicator_code',
    columns='year',
    values='value_numeric',
    aggfunc='count'
)

# Create binary coverage matrix
coverage_binary = coverage_matrix.fillna(0)
coverage_binary = coverage_binary.astype(bool).astype(int)

fig, ax = plt.subplots(figsize=(14, 10))

# Plot heatmap
im = ax.imshow(coverage_binary, cmap='YlGn', aspect='auto', interpolation='nearest')

# Set axis labels
ax.set_xticks(range(len(coverage_binary.columns)))
ax.set_xticklabels(coverage_binary.columns, rotation=45, ha='right')
ax.set_yticks(range(len(coverage_binary.index)))
ax.set_yticklabels(coverage_binary.index, fontsize=9)

# Add value labels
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

print("\n" + "=" * 80)
print("✅ ALL FIGURES GENERATED SUCCESSFULLY!")
print("=" * 80)

print("\n📁 Figures created:")
import os
figures_dir = 'reports/figures'
if os.path.exists(figures_dir):
    for file in sorted(os.listdir(figures_dir)):
        if file.endswith('.png'):
            size = os.path.getsize(os.path.join(figures_dir, file)) / 1024
            print(f"  - {file} ({size:.1f} KB)")