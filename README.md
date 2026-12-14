# VibeCheck AI
### AI-Enabled Production Disruption Early Warning System
> "Check the factory vibes before things go wrong."

---

## Problem Statement
Manufacturing companies suffer costly unplanned downtime due to machine failures,
material shortages, quality issues and workforce gaps. Early detection of these
disruptions can save millions in lost production.

## Proposed Solution
VibeCheck AI is an intelligent monitoring dashboard that:
- Continuously analyses machine sensor data, inventory, quality and workforce metrics
- Uses Isolation Forest anomaly detection to flag unusual operating conditions
- Calculates a composite risk score (0-100) for every machine reading
- Generates explainable alerts with specific preventive actions
- Provides a live Scenario Simulator for interactive demonstrations

## Technology Stack
| Layer | Technology |
|-------|-----------|
| Language | Python 3.10+ |
| Dashboard | Streamlit |
| Data Processing | Pandas, NumPy |
| Machine Learning | Scikit-learn (IsolationForest) |
| Visualisation | Plotly |
| IDE | VS Code + Amazon Q Developer |

## Project Architecture
```
VibeCheck_AI/
├── app.py                  # Streamlit dashboard (Member 3)
├── risk_engine.py          # Anomaly detection + risk scoring (Member 1)
├── recommendations.py      # Explainable alerts + actions (Member 4)
├── manufacturing_data.csv  # Synthetic dataset (Member 2)
├── generate_data.py        # Dataset generation script (Member 2)
├── requirements.txt        # Python dependencies
└── README.md               # This file
```

## AI Methodology
1. **Data Preparation** – 120 synthetic records with 14 features covering machine
   sensors, inventory, quality, workforce and production metrics.
2. **Anomaly Detection** – IsolationForest (contamination=0.20) identifies
   statistically unusual readings across 8 sensor features.
3. **Risk Scoring** – A weighted rule-based model converts each parameter into a
   0-100 contribution score. Weights reflect operational impact.
4. **Classification** – Composite score maps to LOW (<35), MEDIUM (35-65), HIGH (>65).
5. **Explainability** – Each alert includes the specific parameter value, threshold
   breached, business impact and recommended action.

**Limitations:** This prototype uses simulated data. IsolationForest detects
statistical outliers — it does not guarantee failure prediction. No real factory
data or claimed deployment accuracy is used.

## Dataset Description
- 120 records, fixed random seed (42) for reproducibility
- 5 machines: M-101 to M-105
- ~20% anomalies injected across 6 disruption types:
  overheating, vibration, material shortage, quality defects,
  worker shortage, demand surge
- All values are simulated for demonstration purposes

## Installation
```bash
# 1. Clone or download the project folder
# 2. Install dependencies
py -m pip install -r requirements.txt

# 3. Generate the dataset (already included, run only if CSV is missing)
py generate_data.py
```

## How to Run
```bash
py -m streamlit run app.py
```
Then open http://localhost:8501 in your browser.

## Dashboard Sections
| Section | Description |
|---------|-------------|
| Executive Overview | KPI cards, risk distribution, factory health snapshot |
| Machine Health | Temperature, vibration, risk scores per machine |
| Inventory Monitoring | Stock levels, shortage alerts |
| Quality Monitoring | Defect rate trends, quality alerts |
| Workforce Monitoring | Available vs required workers |
| Production Analytics | Target vs actual, efficiency, demand changes |
| AI Early Warning Centre | All active alerts with explanations and actions |
| Scenario Simulator | Live risk scoring with adjustable parameters |

## Future Enhancements
- Connect to real SCADA / IoT sensor streams
- Add LSTM time-series forecasting for predictive maintenance
- Integrate ERP systems for live inventory data
- Add email/SMS alert notifications
- Deploy on AWS (EC2 + S3 + CloudWatch)
- Add user authentication and role-based access

---
*Built for TCS AI Hackathon 2024 | Team VibeCheck AI*
