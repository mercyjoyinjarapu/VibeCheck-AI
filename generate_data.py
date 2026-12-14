"""
generate_data.py  –  VibeCheck AI
Generates manufacturing_data.csv with cement-plant-specific equipment,
sensors and quality indicators.

NOTE: All values are SYNTHETIC / SIMULATED demo data only.
      Thresholds and readings are illustrative and do not represent
      any real cement plant or certified operational limits.

Usage: py generate_data.py
"""
import pandas as pd
import numpy as np
import os

np.random.seed(42)
n = 120

# ── Cement plant equipment: name + unique ID ─────────────────────────────────
# Each entry: (equipment_name, equipment_id)
EQUIPMENT = [
    ("Rotary Kiln",          "EQ-101"),
    ("Cement Ball Mill",     "EQ-102"),
    ("Raw Mill",             "EQ-103"),
    ("Coal Mill",            "EQ-104"),
    ("Clinker Cooler",       "EQ-105"),
]

records = []

for i in range(n):
    eq_name, eq_id = EQUIPMENT[i % len(EQUIPMENT)]
    ts = str(pd.Timestamp("2024-01-01") + pd.Timedelta(hours=i * 2))

    # ── normal operating ranges (illustrative synthetic values) ──────────────
    temp          = round(float(np.random.normal(180, 20)), 2)   # °C  kiln/mill shell
    bearing_temp  = round(float(np.random.normal(65, 8)), 2)     # °C  main bearing
    vibration     = round(float(np.random.normal(2.5, 0.6)), 3)  # mm/s
    motor_current = round(float(np.random.normal(120, 15)), 2)   # Amperes
    op_h          = round(float(np.random.uniform(100, 4000)), 1)
    down          = round(float(np.random.uniform(0, 5)), 2)

    # inventory (tonnes)
    limestone_stock = round(float(np.random.uniform(500, 3000)), 1)
    gypsum_stock    = round(float(np.random.uniform(50, 400)), 1)
    fuel_stock      = round(float(np.random.uniform(80, 600)), 1)

    # quality indicators
    blaine_fineness = round(float(np.random.normal(3400, 150)), 1)  # cm²/g
    comp_strength   = round(float(np.random.normal(42, 3)), 2)      # MPa (28-day index)
    defect_rate     = round(float(np.random.uniform(1, 5)), 2)      # % off-spec

    # workforce
    wa = int(np.random.randint(18, 30))
    wr = 25

    # production (tonnes/shift)
    dc       = round(float(np.random.uniform(-10, 15)), 2)
    pt       = 500   # clinker target tonnes/shift
    pa       = int(pt * np.random.uniform(0.85, 1.05))
    cement_out = int(pa * np.random.uniform(1.4, 1.6))  # cement > clinker

    fail = 0

    # ── inject anomalies ~20% of records ─────────────────────────────────────
    if i % 5 == 0:
        a = np.random.choice(["temp", "bearing", "vib", "current",
                               "limestone", "gypsum", "fuel",
                               "quality", "worker", "demand"])
        if a == "temp":
            temp = round(float(np.random.uniform(280, 380)), 2); fail = 1
        elif a == "bearing":
            bearing_temp = round(float(np.random.uniform(95, 130)), 2); fail = 1
        elif a == "vib":
            vibration = round(float(np.random.uniform(6, 10)), 3); fail = 1
        elif a == "current":
            motor_current = round(float(np.random.uniform(180, 240)), 2); fail = 1
        elif a == "limestone":
            limestone_stock = round(float(np.random.uniform(30, 120)), 1); fail = 1
        elif a == "gypsum":
            gypsum_stock = round(float(np.random.uniform(5, 25)), 1); fail = 1
        elif a == "fuel":
            fuel_stock = round(float(np.random.uniform(8, 35)), 1); fail = 1
        elif a == "quality":
            blaine_fineness = round(float(np.random.uniform(2600, 2900)), 1)
            comp_strength   = round(float(np.random.uniform(28, 33)), 2)
            defect_rate     = round(float(np.random.uniform(12, 25)), 2)
            fail = 1
        elif a == "worker":
            wa = int(np.random.randint(5, 12)); fail = 1
        elif a == "demand":
            dc = round(float(np.random.uniform(40, 80)), 2)
            pa = int(pt * np.random.uniform(0.5, 0.7))
            cement_out = int(pa * np.random.uniform(1.4, 1.6))
            fail = 1

    records.append([
        ts, eq_id, eq_name,
        temp, bearing_temp, vibration, motor_current,
        op_h, down,
        limestone_stock, gypsum_stock, fuel_stock,
        blaine_fineness, comp_strength, defect_rate,
        wa, wr,
        dc, pt, pa, cement_out,
        fail,
    ])

cols = [
    "timestamp", "machine_id", "equipment_name",
    "temperature", "bearing_temperature", "vibration", "motor_current",
    "operating_hours", "downtime_hours",
    "limestone_stock", "gypsum_stock", "fuel_stock",
    "blaine_fineness", "compressive_strength_index", "defect_rate",
    "workers_available", "workers_required",
    "demand_change_pct", "production_target", "actual_production", "cement_output",
    "failure_flag",
]

df = pd.DataFrame(records, columns=cols)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "manufacturing_data.csv")
df.to_csv(out, index=False)
print(f"Saved {len(df)} rows to {out}")
print(f"Anomalies injected : {df['failure_flag'].sum()}")
print(f"Equipment          : {df[['machine_id','equipment_name']].drop_duplicates().to_string(index=False)}")
print(f"Columns            : {list(df.columns)}")
