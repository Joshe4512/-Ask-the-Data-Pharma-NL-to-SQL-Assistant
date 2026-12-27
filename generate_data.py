import os
import random
import duckdb
import numpy as np
import pandas as pd
from faker import Faker

# Setup
fake = Faker()
Faker.seed(42)
np.random.seed(42)
random.seed(42)

DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)
DB_PATH = os.path.join(DATA_DIR, "pharma_analytics.duckdb")

# ---------------------------------------------------------
# 1. Territories Table
# ---------------------------------------------------------
territories_data = [
    {"territory_id": "T01", "region_name": "Southeast", "states_covered": "NC, SC, GA, FL", "regional_director": "Elena Vance"},
    {"territory_id": "T02", "region_name": "Northeast", "states_covered": "MA, NY, PA, NJ", "regional_director": "Marcus Sterling"},
    {"territory_id": "T03", "region_name": "Midwest", "states_covered": "IL, OH, MI, MN", "regional_director": "Sarah Jenkins"},
    {"territory_id": "T04", "region_name": "Southwest", "states_covered": "TX, AZ, CO, NM", "regional_director": "David Chen"},
    {"territory_id": "T05", "region_name": "West Coast", "states_covered": "CA, WA, OR, NV", "regional_director": "Priya Patel"},
]
territories = pd.DataFrame(territories_data)

# ---------------------------------------------------------
# 2. Products Table (Chiesi-aligned: Respiratory & Rare Disease)
# ---------------------------------------------------------
products_data = [
    {"product_id": "P101", "brand_name": "AeroClear", "therapeutic_area": "Respiratory", "indication": "COPD / Severe Asthma", "avg_unit_price_usd": 385.00},
    {"product_id": "P102", "brand_name": "PulmoEase", "therapeutic_area": "Respiratory", "indication": "Chronic Asthma", "avg_unit_price_usd": 290.00},
    {"product_id": "P103", "brand_name": "BreatheSure Neo", "therapeutic_area": "Respiratory / Neonatology", "indication": "Neonatal Respiratory Distress", "avg_unit_price_usd": 1150.00},
    {"product_id": "P104", "brand_name": "CystaShield", "therapeutic_area": "Rare Disease", "indication": "Cystic Fibrosis", "avg_unit_price_usd": 4200.00},
    {"product_id": "P105", "brand_name": "FabryGuard", "therapeutic_area": "Rare Disease", "indication": "Fabry Disease", "avg_unit_price_usd": 6500.00},
]
products = pd.DataFrame(products_data)

# ---------------------------------------------------------
# 3. HCOs Table (Healthcare Organizations: Hospitals & Clinics)
# ---------------------------------------------------------
state_to_territory = {
    "NC": "T01", "SC": "T01", "GA": "T01", "FL": "T01",
    "MA": "T02", "NY": "T02", "PA": "T02", "NJ": "T02",
    "IL": "T03", "OH": "T03", "MI": "T03", "MN": "T03",
    "TX": "T04", "AZ": "T04", "CO": "T04", "NM": "T04",
    "CA": "T05", "WA": "T05", "OR": "T05", "NV": "T05",
}
states = list(state_to_territory.keys())
hco_types = ["Academic Medical Center", "Specialty Clinic", "Regional Hospital", "Outpatient Pulmonology Center"]

hcos_rows = []
for i in range(1, 51):
    state = random.choice(states)
    hcos_rows.append({
        "hco_id": f"HCO{i:03d}",
        "hco_name": f"{fake.city()} {random.choice(['Health System', 'Medical Center', 'Respiratory Clinic', 'Specialty Care'])}",
        "hco_type": random.choice(hco_types),
        "state": state,
        "territory_id": state_to_territory[state],
        "is_key_account": random.choices([True, False], weights=[0.3, 0.7])[0],
    })
hcos = pd.DataFrame(hcos_rows)

# ---------------------------------------------------------
# 4. HCPs Table (Healthcare Professionals: Doctors)
# ---------------------------------------------------------
specialties = ["Pulmonology", "Allergy & Immunology", "Neonatology", "Rare Disease Specialist", "Internal Medicine"]
hcps_rows = []
for i in range(1, 201):
    assigned_hco = hcos.sample(1).iloc[0]
    hcps_rows.append({
        "hcp_id": f"HCP{i:04d}",
        "hcp_name": f"Dr. {fake.first_name()} {fake.last_name()}",
        "specialty": random.choices(specialties, weights=[0.35, 0.25, 0.15, 0.10, 0.15])[0],
        "hco_id": assigned_hco["hco_id"],
        "territory_id": assigned_hco["territory_id"],
        "engagement_tier": random.choices(["Tier 1 - High", "Tier 2 - Medium", "Tier 3 - Low"], weights=[0.2, 0.5, 0.3])[0],
    })
hcps = pd.DataFrame(hcps_rows)

# ---------------------------------------------------------
# 5. Prescriptions Table (10,000 rows covering 2025–2026)
# ---------------------------------------------------------
num_rx = 10000
date_range = pd.date_range(start="2025-01-01", end="2026-12-20", freq="D")

rx_dates = np.random.choice(date_range, size=num_rx)
rx_hcps = hcps.sample(n=num_rx, replace=True).reset_index(drop=True)
rx_products = products.sample(n=num_rx, replace=True, weights=[0.35, 0.30, 0.15, 0.12, 0.08]).reset_index(drop=True)
rx_units = np.random.poisson(lam=3, size=num_rx) + 1  # at least 1 unit per Rx

prescriptions = pd.DataFrame({
    "rx_id": [f"RX{i:06d}" for i in range(1, num_rx + 1)],
    "rx_date": pd.to_datetime(rx_dates).strftime("%Y-%m-%d"),
    "hcp_id": rx_hcps["hcp_id"],
    "hco_id": rx_hcps["hco_id"],
    "territory_id": rx_hcps["territory_id"],
    "product_id": rx_products["product_id"],
    "units_prescribed": rx_units,
    "gross_revenue_usd": np.round(rx_units * rx_products["avg_unit_price_usd"] * np.random.uniform(0.92, 1.0, size=num_rx), 2),
    "channel": np.random.choice(["Retail Pharmacy", "Specialty Pharmacy", "Hospital Inpatient"], size=num_rx, p=[0.45, 0.40, 0.15]),
})

# ---------------------------------------------------------
# Save CSVs and Load into DuckDB
# ---------------------------------------------------------
tables = {
    "territories": territories,
    "products": products,
    "hcos": hcos,
    "hcps": hcps,
    "prescriptions": prescriptions,
}

for name, df in tables.items():
    csv_path = os.path.join(DATA_DIR, f"{name}.csv")
    df.to_csv(csv_path, index=False)

con = duckdb.connect(DB_PATH)
for name, df in tables.items():
    con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM df")

# Quick sanity check
print(f"Database created at: {DB_PATH}")
for name in tables:
    count = con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
    print(f"  - {name}: {count:,} rows")

con.close()