"""
recommendations.py  –  VibeCheck AI
Member 4 responsibility: explainable risk alerts and preventive actions.

Domain: Cement manufacturing plant.

Each alert contains:
  - risk_category, risk_score, machine_id, equipment_name, timestamp
  - reason        (cement-specific explanation with actual sensor values)
  - action        (cement-specific preventive steps)
  - priority      (IMMEDIATE / URGENT / MONITOR — always aligned with risk_category)
  - alert_factors (only the factors relevant to THIS alert type)

Alert factor scope (per alert type):
  Machine alerts   → Shell Temperature, Bearing Temperature, Vibration,
                     Motor Current, Downtime
  Inventory alerts → Limestone Stock, Gypsum Stock, Fuel Stock
  Quality alerts   → Blaine Fineness, Compressive Strength, Defect Rate
  Workforce alerts → Worker Shortage, workers_available, workers_required
  Production alerts→ Demand Surge, Production Efficiency, clinker/cement output

Priority is always derived from the composite risk_category:
  HIGH   → IMMEDIATE
  MEDIUM → URGENT
  LOW    → MONITOR

Deduplication: generate_all_alerts keeps only the worst-case reading
per (machine_id, alert_id) pair — one alert per machine per issue type.

IMPORTANT: All readings and thresholds are SYNTHETIC / SIMULATED demo data.
           Illustrative only — not certified operational limits.
"""

from __future__ import annotations
import pandas as pd
from risk_engine import calculate_risk_score, THRESHOLDS

PRIORITY_MAP = {"HIGH": "IMMEDIATE", "MEDIUM": "URGENT", "LOW": "MONITOR"}


# ── helper: format a factor dict into a readable string ─────────────────────
def _fmt_factors(factor_dict: dict) -> list[tuple]:
    """Return sorted (name, score) list for display, highest first."""
    return sorted(factor_dict.items(), key=lambda x: x[1], reverse=True)


# ── cement-specific rule definitions ────────────────────────────────────────
# Each rule declares which factor_group key from calculate_risk_score
# it should display — so the alert card shows only relevant factors.

RULES = [
    # ── Machine: shell / process temperature ─────────────────────────────────
    {
        "id":    "HIGH_SHELL_TEMP",
        "area":  "Machine Health",
        "factor_group": "machine_factors",
        "check": lambda r: r["temperature"] >= THRESHOLDS["temperature"]["warn"],
        "reason": lambda r: (
            f"Shell/process temperature is {r['temperature']}°C "
            f"(illustrative warning threshold: {THRESHOLDS['temperature']['warn']}°C, "
            f"critical: {THRESHOLDS['temperature']['high']}°C — synthetic demo values). "
            "Excessive kiln or mill shell temperature risks refractory damage, "
            "brick spalling and unplanned kiln shutdown."
        ),
        "action": (
            "Reduce kiln feed rate and coal firing rate by 10–15%. "
            "Inspect refractory lining for hot spots using infrared scanner. "
            "Check kiln shell cooling fans and ensure adequate airflow. "
            "If temperature exceeds critical threshold, initiate controlled shutdown."
        ),
    },
    # ── Machine: bearing temperature ─────────────────────────────────────────
    {
        "id":    "HIGH_BEARING_TEMP",
        "area":  "Machine Health",
        "factor_group": "machine_factors",
        "check": lambda r: r["bearing_temperature"] >= THRESHOLDS["bearing_temperature"]["warn"],
        "reason": lambda r: (
            f"Main bearing temperature is {r['bearing_temperature']}°C "
            f"(illustrative warning threshold: {THRESHOLDS['bearing_temperature']['warn']}°C — "
            f"synthetic demo value). "
            "Overheated bearings indicate lubrication failure, contamination or "
            "excessive load, and can lead to catastrophic bearing seizure."
        ),
        "action": (
            "Check lubrication oil level, viscosity and contamination immediately. "
            "Inspect oil circulation pump and cooling water supply to bearing housing. "
            "Reduce equipment load by 15%. Schedule bearing inspection within 4 hours. "
            "Prepare replacement bearing assembly as precaution."
        ),
    },
    # ── Machine: vibration ───────────────────────────────────────────────────
    {
        "id":    "HIGH_VIBRATION",
        "area":  "Machine Health",
        "factor_group": "machine_factors",
        "check": lambda r: r["vibration"] >= THRESHOLDS["vibration"]["warn"],
        "reason": lambda r: (
            f"Vibration level is {r['vibration']} mm/s "
            f"(illustrative warning threshold: {THRESHOLDS['vibration']['warn']} mm/s — "
            f"synthetic demo value). "
            "Abnormal vibration in cement equipment typically indicates bearing wear, "
            "mill liner imbalance, loose foundation bolts or gear coupling wear."
        ),
        "action": (
            "Perform vibration spectrum analysis to identify frequency signature. "
            "Inspect mill liners, grinding media charge and tyre/roller wear. "
            "Check foundation anchor bolts and gear coupling alignment. "
            "Reduce mill speed by 10% until root cause is confirmed."
        ),
    },
    # ── Machine: motor current overload ──────────────────────────────────────
    {
        "id":    "HIGH_MOTOR_CURRENT",
        "area":  "Machine Health",
        "factor_group": "machine_factors",
        "check": lambda r: r["motor_current"] >= THRESHOLDS["motor_current"]["warn"],
        "reason": lambda r: (
            f"Motor current draw is {r['motor_current']} A "
            f"(illustrative warning threshold: {THRESHOLDS['motor_current']['warn']} A — "
            f"synthetic demo value). "
            "High motor current in a cement mill or kiln drive indicates overloading "
            "from excess feed, worn grinding media, or mechanical resistance in the drive train."
        ),
        "action": (
            "Reduce mill feed rate by 10–20% to relieve motor load. "
            "Check grinding media charge level and top up if below optimum. "
            "Inspect girth gear, pinion and main reducer for abnormal wear or misalignment. "
            "Verify motor cooling system is functioning correctly."
        ),
    },
    # ── Machine: excessive downtime ──────────────────────────────────────────
    {
        "id":    "HIGH_DOWNTIME",
        "area":  "Machine Health",
        "factor_group": "machine_factors",
        "check": lambda r: r["downtime_hours"] >= THRESHOLDS["downtime_hours"]["warn"],
        "reason": lambda r: (
            f"Equipment downtime is {r['downtime_hours']} hours this shift "
            f"(illustrative warning threshold: {THRESHOLDS['downtime_hours']['warn']} hours — "
            f"synthetic demo value). "
            "Excessive downtime reduces Overall Equipment Effectiveness (OEE) and "
            "directly impacts clinker and cement output targets."
        ),
        "action": (
            "Conduct root-cause analysis of downtime events. "
            "Review maintenance logs for recurring failure patterns. "
            "Ensure critical spare parts (mill liners, kiln tyres, seals) are stocked. "
            "Implement a predictive maintenance schedule based on operating hours."
        ),
    },
    # ── Inventory: limestone ─────────────────────────────────────────────────
    {
        "id":    "LOW_LIMESTONE",
        "area":  "Inventory",
        "factor_group": "inventory_factors",
        "check": lambda r: r["limestone_stock"] <= THRESHOLDS["limestone_stock"]["warn"],
        "reason": lambda r: (
            f"Limestone stock is {r['limestone_stock']} tonnes "
            f"(illustrative minimum safe level: {THRESHOLDS['limestone_stock']['warn']} t — "
            f"synthetic demo value). "
            "Limestone is the primary raw material for clinker production. "
            "Depletion will halt the raw mill and kiln feed within hours."
        ),
        "action": (
            "Raise an emergency limestone procurement order immediately. "
            "Contact quarry operations to expedite crushing and transport. "
            "Prioritise remaining stock for the kiln feed to maintain clinker production. "
            "Review raw mix proportioning to extend stock if alternative materials are available."
        ),
    },
    # ── Inventory: gypsum ────────────────────────────────────────────────────
    {
        "id":    "LOW_GYPSUM",
        "area":  "Inventory",
        "factor_group": "inventory_factors",
        "check": lambda r: r["gypsum_stock"] <= THRESHOLDS["gypsum_stock"]["warn"],
        "reason": lambda r: (
            f"Gypsum stock is {r['gypsum_stock']} tonnes "
            f"(illustrative minimum safe level: {THRESHOLDS['gypsum_stock']['warn']} t — "
            f"synthetic demo value). "
            "Gypsum controls cement setting time. Insufficient gypsum will cause "
            "flash setting in the cement mill and produce non-compliant cement."
        ),
        "action": (
            "Place urgent gypsum purchase order with approved suppliers. "
            "Temporarily reduce cement mill throughput to extend gypsum stock. "
            "Check if synthetic gypsum (FGD) from power plant is available as substitute. "
            "Notify quality control team to increase setting-time testing frequency."
        ),
    },
    # ── Inventory: fuel (coal/petcoke) ───────────────────────────────────────
    {
        "id":    "LOW_FUEL",
        "area":  "Inventory",
        "factor_group": "inventory_factors",
        "check": lambda r: r["fuel_stock"] <= THRESHOLDS["fuel_stock"]["warn"],
        "reason": lambda r: (
            f"Fuel stock (coal/petcoke) is {r['fuel_stock']} tonnes "
            f"(illustrative minimum safe level: {THRESHOLDS['fuel_stock']['warn']} t — "
            f"synthetic demo value). "
            "Fuel is critical for kiln firing. Low fuel stock risks kiln temperature "
            "drop, incomplete clinkerisation and kiln shutdown."
        ),
        "action": (
            "Contact fuel supplier for emergency delivery. "
            "Reduce kiln throughput to conserve fuel until resupply arrives. "
            "Check coal mill output rate and adjust grinding to maximise fuel preparation. "
            "Review alternative fuel (AFR) availability to supplement primary fuel."
        ),
    },
    # ── Quality: cement fineness (Blaine) ────────────────────────────────────
    {
        "id":    "LOW_BLAINE",
        "area":  "Quality",
        "factor_group": "quality_factors",
        "check": lambda r: r["blaine_fineness"] <= THRESHOLDS["blaine_fineness"]["warn"],
        "reason": lambda r: (
            f"Blaine fineness is {r['blaine_fineness']} cm\u00b2/g "
            f"(illustrative minimum: {THRESHOLDS['blaine_fineness']['warn']} cm\u00b2/g — "
            f"synthetic demo value). "
            "Low Blaine fineness means cement is under-ground. Coarse cement has "
            "reduced reactivity, lower early strength and may fail IS/EN standard tests."
        ),
        "action": (
            "Reduce cement mill feed rate to increase grinding time and fineness. "
            "Check grinding media charge — top up with fresh balls if worn. "
            "Inspect mill liners for excessive wear reducing grinding efficiency. "
            "Increase separator speed to reject coarser particles back to the mill."
        ),
    },
    # ── Quality: compressive strength index ──────────────────────────────────
    {
        "id":    "LOW_STRENGTH",
        "area":  "Quality",
        "factor_group": "quality_factors",
        "check": lambda r: r["compressive_strength_index"] <= THRESHOLDS["compressive_strength_index"]["warn"],
        "reason": lambda r: (
            f"28-day compressive strength index is {r['compressive_strength_index']} MPa "
            f"(illustrative minimum: {THRESHOLDS['compressive_strength_index']['warn']} MPa — "
            f"synthetic demo value). "
            "Low compressive strength indicates under-burnt clinker, incorrect raw mix "
            "proportioning or inadequate grinding, risking product non-compliance."
        ),
        "action": (
            "Review kiln burning zone temperature and residence time. "
            "Check raw mix LSF, SM and AM ratios against target. "
            "Increase kiln feed rate or coal firing to improve clinker quality. "
            "Place affected cement batch on hold pending re-testing before dispatch."
        ),
    },
    # ── Quality: off-spec / defect rate ──────────────────────────────────────
    {
        "id":    "HIGH_DEFECT",
        "area":  "Quality",
        "factor_group": "quality_factors",
        "check": lambda r: r["defect_rate"] >= THRESHOLDS["defect_rate"]["warn"],
        "reason": lambda r: (
            f"Off-spec / defect rate is {r['defect_rate']}% "
            f"(illustrative acceptable limit: {THRESHOLDS['defect_rate']['warn']}% — "
            f"synthetic demo value). "
            "Elevated off-spec production increases rework costs, risks customer "
            "complaints and may trigger regulatory non-compliance."
        ),
        "action": (
            "Halt dispatch of affected batches pending quality re-testing. "
            "Inspect raw material quality — check limestone CaCO3 content and moisture. "
            "Recalibrate weigh feeders and raw mix proportioning system. "
            "Review kiln and mill operating parameters against quality control targets."
        ),
    },
    # ── Workforce: operator shortage ─────────────────────────────────────────
    {
        "id":    "WORKER_SHORTAGE",
        "area":  "Workforce",
        "factor_group": "workforce_factors",
        "check": lambda r: (r["workers_required"] - r["workers_available"]) >= THRESHOLDS["worker_shortage"]["warn"],
        "reason": lambda r: (
            f"Only {r['workers_available']} operators available against "
            f"{r['workers_required']} required "
            f"(shortage: {r['workers_required'] - r['workers_available']} — "
            f"illustrative staffing level, synthetic demo value). "
            "Understaffing in a cement plant increases operator fatigue, raises the "
            "risk of process upsets and reduces response speed to equipment alarms."
        ),
        "action": (
            "Reallocate operators from lower-priority sections (packing, dispatch). "
            "Authorise overtime for kiln and mill control room operators. "
            "Contact the shift supervisor to arrange emergency cover. "
            "Defer non-critical maintenance tasks until full staffing is restored."
        ),
    },
    # ── Production: demand surge ──────────────────────────────────────────────
    {
        "id":    "HIGH_DEMAND",
        "area":  "Production / Demand",
        "factor_group": "production_factors",
        "check": lambda r: r["demand_change_pct"] >= THRESHOLDS["demand_change_pct"]["warn"],
        "reason": lambda r: (
            f"Cement demand has increased by {r['demand_change_pct']}% "
            f"(illustrative surge threshold: {THRESHOLDS['demand_change_pct']['warn']}% — "
            f"synthetic demo value). "
            "Current kiln and mill capacity cannot absorb this demand increase "
            "without risking equipment overload or inventory depletion."
        ),
        "action": (
            "Review kiln and cement mill production schedule for additional shifts. "
            "Assess clinker silo inventory — consider purchasing clinker externally. "
            "Evaluate subcontracting grinding to a nearby blending station. "
            "Communicate revised delivery timelines to sales and logistics teams."
        ),
    },
    # ── Production: low efficiency ────────────────────────────────────────────
    {
        "id":    "LOW_EFFICIENCY",
        "area":  "Production",
        "factor_group": "production_factors",
        "check": lambda r: (
            r.get("production_efficiency",
                  r["actual_production"] / r["production_target"] * 100)
            < THRESHOLDS["production_eff"]["warn"]
        ),
        "reason": lambda r: (
            f"Production efficiency is "
            f"{round(r.get('production_efficiency', r['actual_production'] / r['production_target'] * 100), 1)}% "
            f"against a target of {THRESHOLDS['production_eff']['warn']}% "
            f"(illustrative target — synthetic demo value). "
            "Clinker or cement output is below shift target, indicating process "
            "bottlenecks, equipment issues or raw material constraints."
        ),
        "action": (
            "Identify the bottleneck: kiln feed, coal mill, cement mill or packing. "
            "Check kiln feed rate, burning zone temperature and cooler efficiency. "
            "Review cement mill specific power consumption and separator efficiency. "
            "Ensure raw material feeders are calibrated and running at target rates."
        ),
    },
]


def _get_alert_factors(rule: dict, risk_result: dict, row: pd.Series) -> list[tuple]:
    """
    Return only the factors relevant to this specific alert type.
    Falls back to top_factors if the group key is missing.
    """
    group_key = rule.get("factor_group")
    if group_key and group_key in risk_result:
        domain_scores = risk_result[group_key]
        # For workforce, also include raw counts for clarity
        if group_key == "workforce_factors":
            wa = row.get("workers_available", "?")
            wr = row.get("workers_required", "?")
            shortage = wr - wa if isinstance(wa, (int, float)) and isinstance(wr, (int, float)) else "?"
            domain_scores = {
                f"Workers Available ({wa}/{wr} required)": domain_scores.get("Worker Shortage", 0),
                f"Shortage ({shortage} operators)":        domain_scores.get("Worker Shortage", 0),
            }
        return _fmt_factors(domain_scores)
    return risk_result.get("top_factors", [])


def generate_alerts(row: pd.Series, machine_id: str = "Unknown",
                    equipment_name: str = "") -> list[dict]:
    """
    Evaluate all rules against one data row.
    Each alert shows only the factors relevant to its own domain.
    Priority is always consistent with risk_category.
    """
    risk_result  = calculate_risk_score(row)
    category     = risk_result["risk_category"]
    priority     = PRIORITY_MAP[category]
    eq_label     = equipment_name or machine_id
    alerts       = []

    for rule in RULES:
        try:
            if rule["check"](row):
                alert_factors = _get_alert_factors(rule, risk_result, row)
                alerts.append({
                    "alert_id":       rule["id"],
                    "machine_id":     machine_id,
                    "equipment_name": eq_label,
                    "timestamp":      row.get("timestamp", ""),
                    "area":           rule["area"],
                    "risk_score":     risk_result["risk_score"],
                    "risk_category":  category,
                    "reason":         rule["reason"](row),
                    "action":         rule["action"],
                    "priority":       priority,
                    "alert_factors":  alert_factors,   # domain-scoped factors
                    "top_factors":    risk_result["top_factors"],  # overall top 3
                })
        except Exception:
            continue

    order = {"IMMEDIATE": 0, "URGENT": 1, "MONITOR": 2}
    alerts.sort(key=lambda a: (order.get(a["priority"], 3), -a["risk_score"]))
    return alerts


def generate_all_alerts(df: pd.DataFrame) -> list[dict]:
    """
    Run generate_alerts for every row, then deduplicate so each
    (machine_id, alert_id) pair keeps only the single highest-risk reading.

    Why alert count can exceed record count:
      One record can trigger multiple independent rules simultaneously
      (e.g. high bearing temperature AND high vibration = two separate alerts,
      each with its own cement-specific action). After deduplication, each
      machine shows at most one alert per issue type.
    """
    all_alerts: list[dict] = []
    for _, row in df.iterrows():
        mid  = row.get("machine_id", "Unknown")
        ename = row.get("equipment_name", mid)
        all_alerts.extend(generate_alerts(row, machine_id=mid, equipment_name=ename))

    seen: dict[tuple, dict] = {}
    for alert in all_alerts:
        key = (alert["machine_id"], alert["alert_id"])
        if key not in seen or alert["risk_score"] > seen[key]["risk_score"]:
            seen[key] = alert

    deduped = list(seen.values())
    order = {"IMMEDIATE": 0, "URGENT": 1, "MONITOR": 2}
    deduped.sort(key=lambda a: (order.get(a["priority"], 3), -a["risk_score"]))
    return deduped


def alerts_to_dataframe(alerts: list[dict]) -> pd.DataFrame:
    if not alerts:
        return pd.DataFrame(columns=["machine_id", "equipment_name", "area",
                                     "risk_score", "risk_category", "priority",
                                     "reason", "action", "alert_factors"])
    return pd.DataFrame(alerts)


# ── quick self-test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    from risk_engine import load_data, analyse_dataframe
    df = load_data()
    df = analyse_dataframe(df)
    alerts = generate_all_alerts(df)
    adf = alerts_to_dataframe(alerts)
    print(f"Dataset records  : {len(df)}")
    print(f"Unique alerts    : {len(alerts)} (deduplicated per equipment+issue)")
    print(f"Priority counts  : {adf['priority'].value_counts().to_dict()}")
    print(f"Category counts  : {adf['risk_category'].value_counts().to_dict()}")
    mismatch = adf[adf["priority"] != adf["risk_category"].map(PRIORITY_MAP)]
    print(f"Priority mismatches: {len(mismatch)} (should be 0)")
    print()
    for a in alerts[:4]:
        print(f"[{a['priority']}] {a['equipment_name']} ({a['machine_id']}) | {a['area']} | Score: {a['risk_score']}")
        print(f"  Why           : {a['reason'][:120]}...")
        print(f"  Action        : {a['action'][:100]}...")
        print(f"  Alert factors : {[(f, round(s,1)) for f,s in a['alert_factors']]}")
        print()
