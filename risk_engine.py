"""
risk_engine.py  –  VibeCheck AI
Member 1 responsibility: anomaly detection, risk scoring, prediction logic.

Domain: Cement manufacturing plant.

Approach:
  - IsolationForest detects statistical outliers across sensor features.
  - A weighted rule-based model converts each parameter into a 0-100 score.
  - Risk is classified LOW (<30) / MEDIUM (30-60) / HIGH (>60).
  - A critical-factor boost ensures any single extreme reading reaches HIGH.

IMPORTANT: All thresholds and readings are SYNTHETIC / SIMULATED demo data.
           They are illustrative only and do not represent certified
           operational limits for any real cement plant.
           IsolationForest flags statistical outliers — NOT guaranteed failures.
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import MinMaxScaler
import os

# ── Cement-specific thresholds (illustrative synthetic values) ───────────────
THRESHOLDS = {
    # Machine health
    "temperature":           {"warn": 250,  "high": 320},   # °C  shell/process temp
    "bearing_temperature":   {"warn": 80,   "high": 95},    # °C  main bearing
    "vibration":             {"warn": 4.5,  "high": 7.0},   # mm/s
    "motor_current":         {"warn": 160,  "high": 190},   # Amperes (overload)
    "downtime_hours":        {"warn": 3.0,  "high": 6.0},   # hours/shift

    # Inventory (tonnes) — lower = worse, so warn > high
    "limestone_stock":       {"warn": 200,  "high": 80},
    "gypsum_stock":          {"warn": 40,   "high": 15},
    "fuel_stock":            {"warn": 60,   "high": 25},

    # Quality — lower Blaine/strength = worse
    "blaine_fineness":       {"warn": 3000, "high": 2800},  # cm²/g  lower = worse
    "compressive_strength_index": {"warn": 35, "high": 30}, # MPa    lower = worse
    "defect_rate":           {"warn": 8.0,  "high": 15.0},  # %      higher = worse

    # Workforce
    "worker_shortage":       {"warn": 3,    "high": 7},

    # Production / demand
    "demand_change_pct":     {"warn": 25,   "high": 45},
    "production_eff":        {"warn": 85,   "high": 75},    # %  lower = worse
}

FEATURES = [
    "temperature", "bearing_temperature", "vibration", "motor_current",
    "operating_hours", "downtime_hours",
    "limestone_stock", "gypsum_stock", "fuel_stock",
    "blaine_fineness", "compressive_strength_index", "defect_rate",
    "workers_available", "demand_change_pct",
]


def load_data(path: str = None) -> pd.DataFrame:
    if path is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "manufacturing_data.csv")
    df = pd.read_csv(path, parse_dates=["timestamp"])
    df["worker_shortage"] = df["workers_required"] - df["workers_available"]
    df["production_efficiency"] = (
        df["actual_production"] / df["production_target"] * 100
    ).round(2)
    return df


def run_isolation_forest(df: pd.DataFrame) -> pd.DataFrame:
    """
    Trains IsolationForest on sensor features.
    contamination=0.20 matches the ~20% anomaly injection rate.
    Adds 'anomaly_flag' (1=anomaly) and 'anomaly_score' columns.
    """
    X = df[FEATURES].fillna(df[FEATURES].median())
    scaler = MinMaxScaler()
    X_scaled = scaler.fit_transform(X)
    model = IsolationForest(n_estimators=100, contamination=0.20, random_state=42)
    preds = model.fit_predict(X_scaled)
    df = df.copy()
    df["anomaly_flag"]  = (preds == -1).astype(int)
    df["anomaly_score"] = -model.score_samples(X_scaled)
    return df


def _score_param(value, warn, high, invert=False):
    """
    Map one parameter value to a 0-100 risk contribution score.
    invert=True  means lower value = higher risk (inventory, quality indices).
    """
    if invert:
        if value <= high: return 100
        if value <= warn: return 70
        return max(0, 100 - (value - high) / max(warn - high, 1) * 30)
    else:
        if value >= high: return 100
        if value >= warn: return 70
        return max(0, (value / warn) * 50)


def calculate_risk_score(row: pd.Series) -> dict:
    """
    Compute a composite risk score (0-100) for one data row.
    Returns: risk_score, risk_category, factor_scores, top_factors,
             machine_factors, inventory_factors, quality_factors,
             workforce_factors, production_factors.
    Each domain-specific factor group is used by recommendations.py
    to show only relevant contributing factors per alert type.
    """
    t = THRESHOLDS
    s = {}  # all factor scores

    # Machine health
    s["Shell Temperature"]    = _score_param(row["temperature"],
                                             t["temperature"]["warn"],
                                             t["temperature"]["high"])
    s["Bearing Temperature"]  = _score_param(row["bearing_temperature"],
                                             t["bearing_temperature"]["warn"],
                                             t["bearing_temperature"]["high"])
    s["Vibration"]            = _score_param(row["vibration"],
                                             t["vibration"]["warn"],
                                             t["vibration"]["high"])
    s["Motor Current"]        = _score_param(row["motor_current"],
                                             t["motor_current"]["warn"],
                                             t["motor_current"]["high"])
    s["Downtime"]             = _score_param(row["downtime_hours"],
                                             t["downtime_hours"]["warn"],
                                             t["downtime_hours"]["high"])

    # Inventory
    s["Limestone Stock"]      = _score_param(row["limestone_stock"],
                                             t["limestone_stock"]["warn"],
                                             t["limestone_stock"]["high"],
                                             invert=True)
    s["Gypsum Stock"]         = _score_param(row["gypsum_stock"],
                                             t["gypsum_stock"]["warn"],
                                             t["gypsum_stock"]["high"],
                                             invert=True)
    s["Fuel Stock"]           = _score_param(row["fuel_stock"],
                                             t["fuel_stock"]["warn"],
                                             t["fuel_stock"]["high"],
                                             invert=True)

    # Quality
    s["Blaine Fineness"]      = _score_param(row["blaine_fineness"],
                                             t["blaine_fineness"]["warn"],
                                             t["blaine_fineness"]["high"],
                                             invert=True)
    s["Compressive Strength"] = _score_param(row["compressive_strength_index"],
                                             t["compressive_strength_index"]["warn"],
                                             t["compressive_strength_index"]["high"],
                                             invert=True)
    s["Defect Rate"]          = _score_param(row["defect_rate"],
                                             t["defect_rate"]["warn"],
                                             t["defect_rate"]["high"])

    # Workforce
    shortage = row.get("worker_shortage",
                       row["workers_required"] - row["workers_available"])
    s["Worker Shortage"]      = _score_param(shortage,
                                             t["worker_shortage"]["warn"],
                                             t["worker_shortage"]["high"])

    # Production / demand
    s["Demand Surge"]         = _score_param(row["demand_change_pct"],
                                             t["demand_change_pct"]["warn"],
                                             t["demand_change_pct"]["high"])
    eff = row.get("production_efficiency",
                  row["actual_production"] / row["production_target"] * 100)
    s["Production Efficiency"] = _score_param(eff,
                                              t["production_eff"]["warn"],
                                              t["production_eff"]["high"],
                                              invert=True)

    # ── weighted composite ───────────────────────────────────────────────────
    weights = {
        "Shell Temperature":    0.15,
        "Bearing Temperature":  0.12,
        "Vibration":            0.12,
        "Motor Current":        0.06,
        "Downtime":             0.05,
        "Limestone Stock":      0.10,
        "Gypsum Stock":         0.06,
        "Fuel Stock":           0.06,
        "Blaine Fineness":      0.07,
        "Compressive Strength": 0.07,
        "Defect Rate":          0.05,
        "Worker Shortage":      0.05,
        "Demand Surge":         0.02,
        "Production Efficiency":0.02,
    }
    composite = sum(s[k] * weights[k] for k in weights)

    # Boost: any single critical primary factor guarantees HIGH
    primary = ["Shell Temperature", "Bearing Temperature", "Vibration",
               "Motor Current", "Limestone Stock", "Gypsum Stock",
               "Fuel Stock", "Blaine Fineness", "Compressive Strength", "Defect Rate"]
    if any(s[k] >= 100 for k in primary):
        composite = max(composite, 65.0)

    composite = round(min(100, composite), 1)

    if composite >= 60:
        category = "HIGH"
    elif composite >= 30:
        category = "MEDIUM"
    else:
        category = "LOW"

    top_factors = sorted(s.items(), key=lambda x: x[1], reverse=True)[:3]

    # ── domain-specific factor groups for targeted alert explainability ───────
    machine_factors    = {k: s[k] for k in ["Shell Temperature", "Bearing Temperature",
                                              "Vibration", "Motor Current", "Downtime"]}
    inventory_factors  = {k: s[k] for k in ["Limestone Stock", "Gypsum Stock", "Fuel Stock"]}
    quality_factors    = {k: s[k] for k in ["Blaine Fineness", "Compressive Strength", "Defect Rate"]}
    workforce_factors  = {k: s[k] for k in ["Worker Shortage"]}
    production_factors = {k: s[k] for k in ["Demand Surge", "Production Efficiency"]}

    return {
        "risk_score":          composite,
        "risk_category":       category,
        "factor_scores":       s,
        "top_factors":         top_factors,
        "machine_factors":     machine_factors,
        "inventory_factors":   inventory_factors,
        "quality_factors":     quality_factors,
        "workforce_factors":   workforce_factors,
        "production_factors":  production_factors,
    }


def analyse_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Run full analysis pipeline. Returns enriched dataframe."""
    df = run_isolation_forest(df)
    results = df.apply(calculate_risk_score, axis=1)
    df["risk_score"]    = results.apply(lambda x: x["risk_score"])
    df["risk_category"] = results.apply(lambda x: x["risk_category"])
    df["top_factors"]   = results.apply(lambda x: str(x["top_factors"]))
    return df


def get_factory_summary(df: pd.DataFrame) -> dict:
    """Aggregate KPIs for the Executive Overview panel."""
    return {
        "total_machines":    df["machine_id"].nunique(),
        "total_records":     len(df),
        "high_risk_count":   int((df["risk_category"] == "HIGH").sum()),
        "medium_risk_count": int((df["risk_category"] == "MEDIUM").sum()),
        "low_risk_count":    int((df["risk_category"] == "LOW").sum()),
        "avg_risk_score":    round(df["risk_score"].mean(), 1),
        "avg_efficiency":    round(df["production_efficiency"].mean(), 1),
        "anomaly_count":     int(df["anomaly_flag"].sum()),
        "avg_defect_rate":   round(df["defect_rate"].mean(), 2),
        "avg_temperature":   round(df["temperature"].mean(), 1),
    }


def score_single(temperature, bearing_temperature, vibration, motor_current,
                 limestone_stock, gypsum_stock, fuel_stock,
                 blaine_fineness, compressive_strength_index, defect_rate,
                 workers_available, demand_change_pct,
                 workers_required=25, production_target=500,
                 actual_production=480, downtime_hours=1.0,
                 operating_hours=1000) -> dict:
    """
    Score a single set of values — used by the Scenario Simulator.
    Returns the same dict as calculate_risk_score.
    """
    row = pd.Series({
        "temperature":                temperature,
        "bearing_temperature":        bearing_temperature,
        "vibration":                  vibration,
        "motor_current":              motor_current,
        "limestone_stock":            limestone_stock,
        "gypsum_stock":               gypsum_stock,
        "fuel_stock":                 fuel_stock,
        "blaine_fineness":            blaine_fineness,
        "compressive_strength_index": compressive_strength_index,
        "defect_rate":                defect_rate,
        "workers_available":          workers_available,
        "workers_required":           workers_required,
        "demand_change_pct":          demand_change_pct,
        "production_target":          production_target,
        "actual_production":          actual_production,
        "downtime_hours":             downtime_hours,
        "operating_hours":            operating_hours,
        "worker_shortage":            workers_required - workers_available,
        "production_efficiency":      actual_production / production_target * 100,
    })
    return calculate_risk_score(row)


# ── quick self-test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    df = load_data()
    df = analyse_dataframe(df)
    summary = get_factory_summary(df)
    print("=== VibeCheck AI – Cement Risk Engine Self-Test ===")
    for k, v in summary.items():
        print(f"  {k}: {v}")
    print("\nSample HIGH risk rows:")
    high = df[df["risk_category"] == "HIGH"][
        ["machine_id", "equipment_name", "temperature", "vibration", "risk_score"]
    ].head(5)
    print(high.to_string(index=False))
