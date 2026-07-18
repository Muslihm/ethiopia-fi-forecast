import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Load the main dataset
df = pd.read_csv('data/raw/ethiopia_fi_unified_data.csv')
reference_codes = pd.read_csv('data/raw/reference_codes.csv')

print("Dataset Overview:")
print(f"Total records: {len(df)}")
print(f"Columns: {df.columns.tolist()}")
print("\nFirst 5 rows:")
print(df.head())
print("\nData types:")
print(df.dtypes)
print("\nMissing values:")
print(df.isnull().sum())

# Explore record types
print("Record Type Distribution:")
print(df['record_type'].value_counts())
print("\n")

# Explore pillars
print("Pillar Distribution:")
print(df['pillar'].value_counts())
print("\n")

# Explore sources
print("Source Type Distribution:")
print(df['source_type'].value_counts())
print("\n")

# Explore time range
df['observation_date'] = pd.to_datetime(df['observation_date'])
print(f"Date range: {df['observation_date'].min()} to {df['observation_date'].max()}")
print(f"Years covered: {df['observation_date'].dt.year.unique().tolist()}")

# Examine observations in detail
observations = df[df['record_type'] == 'observation']
print("Observations by indicator:")
print(observations['indicator_code'].value_counts())
print("\n")

# Show indicator coverage
for indicator in observations['indicator_code'].unique():
    subset = observations[observations['indicator_code'] == indicator]
    print(f"{indicator}: {len(subset)} data points")
    print(f"  Range: {subset['observation_date'].min()} to {subset['observation_date'].max()}")
    print(f"  Values: {subset['value_numeric'].tolist()}")
    print()

# Explore events
events = df[df['record_type'] == 'event']
print("Events by category:")
print(events['category'].value_counts())
print("\n")

print("All events:")
for _, row in events.iterrows():
    print(f"- {row['date']}: {row['description']} (Category: {row['category']})")

# Explore impact links
impact_links = df[df['record_type'] == 'impact_link']
print("Impact Links:")
for _, row in impact_links.iterrows():
    print(f"Event ID {row['parent_id']} -> {row['related_indicator']}")
    print(f"  Direction: {row['impact_direction']}, Magnitude: {row['impact_magnitude']}, Lag: {row['lag_months']} months")
    print(f"  Evidence: {row['evidence_basis']}")
    print()

# Explore targets
targets = df[df['record_type'] == 'target']
print("Targets:")
for _, row in targets.iterrows():
    print(f"- {row['description']}")
    print(f"  Pillar: {row['pillar']}, Indicator: {row['indicator_code']}")
    print(f"  Target: {row['target_value']} by {row['target_date']}")
    print()

# Visualization: Financial inclusion trends
plt.figure(figsize=(12, 6))

# Account ownership trend
account_data = observations[observations['indicator_code'] == 'FINDEX_ACCOUNT']
plt.plot(account_data['observation_date'], account_data['value_numeric'], 
         marker='o', label='Account Ownership', linewidth=2)

# Digital payment trend
payment_data = observations[observations['indicator_code'] == 'FINDEX_DIGITAL_PAY']
plt.plot(payment_data['observation_date'], payment_data['value_numeric'], 
         marker='s', label='Digital Payments', linewidth=2)

# Mobile money trend
mobile_data = observations[observations['indicator_code'] == 'MOBILE_MONEY_ACCOUNT']
plt.plot(mobile_data['observation_date'], mobile_data['value_numeric'], 
         marker='^', label='Mobile Money', linewidth=2)

plt.xlabel('Year')
plt.ylabel('Percentage (%)')
plt.title('Ethiopia Financial Inclusion Trends')
plt.legend()
plt.grid(True, alpha=0.3)
plt.ylim(0, 100)
plt.tight_layout()
plt.savefig('reports/figures/inclusion_trends.png', dpi=300, bbox_inches='tight')
plt.show()

