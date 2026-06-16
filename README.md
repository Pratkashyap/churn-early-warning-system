# Churn Early Warning System — APAC Streaming

> Multi-agent AI platform that detects subscriber churn risk **before** it happens.
> 10 APAC markets. Powered by Claude Sonnet 4.6 & Haiku 4.5.

Instead of discovering churn after cancellation, this system reads behavioural
signals 7–21 days in advance and surfaces specific interventions while there is
still time to act.

---

## The Problem

**Before:** Monthly churn report → post-mortem analysis → too late to intervene  
**After:** Daily risk scan → at-risk segments identified → intervention triggered → retention saved

---

## The 5-Agent Team

| Agent | Model | Role |
|---|---|---|
| **Orchestrator** | Haiku 4.5 (routing) + Sonnet 4.6 (synthesis) | Routes questions A–F, synthesises final structured answer |
| **Data Agent** | Haiku 4.5 | Natural language → DuckDB SQL → clean result sets only |
| **Churn Signal Agent** | Sonnet 4.6 | Interprets behavioural signals, assigns risk tier + churn segment |
| **Intervention Recommender** | Sonnet 4.6 | Retention tactics ranked by expected impact per segment |
| **Quality Critic** | Haiku 4.5 | Scores every output 0–10, rewrites if below threshold |

---

## What It Answers

**Category A — Risk Detection**
- "Which subscribers are at CRITICAL churn risk this week?"
- "What percentage of each APAC market is at high churn risk?"

**Category B — Root Cause**
- "Why are IN subscribers churning faster than AU?"
- "What behavioural signals are driving churn risk this month?"

**Category C — Segmentation**
- "Break down at-risk subscribers by churn segment."
- "How many Content-Disengaged vs. Habitual-Declining subscribers do we have?"

**Category D — Interventions**
- "What should we do about Trial-Expiring subscribers in MY?"
- "Generate an intervention plan for all HIGH risk subscribers."

**Category E — Trends**
- "Is churn risk improving or worsening week over week?"
- "Which APAC market has the fastest-growing churn risk?"

**Category F — Alerts**
- "Flag any market where CRITICAL risk exceeded 8% of active subscribers."

---

## Churn Segment Definitions

| Segment | Signal | Action |
|---|---|---|
| Content-Disengaged | Low genre diversity + declining sessions + high recency | Personalised genre recommendation push |
| Habitual-Declining | Was daily viewer, frequency_ratio < 0.5 | Re-engagement push + habit restoration |
| Trial-Expiring | Trial plan + < 5 sessions, expiry imminent | Urgency push + conversion offer |
| Price-Sensitive | Recent downgrade or payment_failed event | Retention offer or plan save |
| Content-Finished | Completed series, 0 new starts in 7d | "What to watch next" recommendation |

---

## Tech Stack

| Layer | Tool |
|---|---|
| Language | Python 3.12 |
| Database | DuckDB 1.5.0 — 20K subscribers, 120K+ viewing sessions |
| AI Reasoning | Claude Sonnet 4.6 (`claude-sonnet-4-6`) |
| AI Fast/Cheap | Claude Haiku 4.5 (`claude-haiku-4-5-20251001`) |
| Dashboard | Streamlit + Plotly |
| Terminal UI | Rich |

---

## Project Structure

```
churn-early-warning-system/
├── src/
│   ├── orchestrator.py          # Orchestrator — routes + synthesises
│   ├── data_agent.py            # Data Agent — NL → SQL → DuckDB
│   ├── churn_signal_agent.py    # Churn Signal Agent — risk + segment
│   ├── intervention_agent.py    # Intervention Recommender — retention tactics
│   ├── quality_critic.py        # Quality Critic — 0-10 scorer
│   └── main.py                  # Terminal UI entry point (Rich)
├── data/
│   ├── generate_data.py         # Generates apac_churn.db
│   └── check_db.py              # Quick DB row count check
├── logs/
│   └── dashboard_errors.log     # Auto-generated — all dashboard errors logged here
├── dashboard_app.py             # Streamlit dashboard — 4 tabs
├── requirements.txt
├── .env.example
└── README.md
```

---

## How to Run

```bash
# 1. Clone and install
git clone https://github.com/Pratkashyap/churn-early-warning-system
cd churn-early-warning-system
pip install -r requirements.txt

# 2. Add your Anthropic API key
cp .env.example .env
# Edit .env and set ANTHROPIC_API_KEY=sk-ant-...

# 3. Generate the database
python data/generate_data.py

# 4. Launch the Streamlit dashboard  ← open http://localhost:8501
streamlit run dashboard_app.py

# 5. Or use terminal mode
python src/main.py                          # Interactive
python src/main.py --test                   # Run all 5 test cases
python src/main.py --question "..."         # Single question
```

---

## Sample Output

```
Question: "Break down at-risk subscribers by segment and tell me what to do."

SUMMARY:
  3,247 subscribers are at HIGH or CRITICAL churn risk (16.2% of active base).
  The dominant segment is Content-Disengaged (34.6%), driven by frequency collapse.

RISK SNAPSHOT:
  CRITICAL: 1,043 subscribers | HIGH: 2,204 | MEDIUM: 4,100

KEY FINDINGS:
  - Content-Disengaged: 1,124 subscribers — avg 23 days silent, genre diversity = 1
  - Trial-Expiring: 503 subscribers — avg 2 sessions, expiry within 5 days
  - Habitual-Declining: 891 — frequency_ratio = 0.28 (was daily, now weekly)

ACTION REQUIRED:
  1. Content-Disengaged → Personalised genre push notification | Marketing | Today
  2. Trial-Expiring → Urgency push + 15% first-month offer | CRM | Today
  3. Habitual-Declining → Re-engagement sequence | Automated | 24h

Quality score: 8.6/10 | APPROVED
```

---

## Data

Simulated subscriber and viewing data for 10 APAC markets:
`AU · SG · HK · IN · JP · KR · TW · MY · TH · NZ`

20,000 subscribers | ~120,000 viewing sessions | 90-day history window

---

## Part of the APAC Streaming Multi-Agent AI Series

| # | Project | Status |
|---|---|---|
| 1 | Title Performance Analyst | Complete |
| **2** | **Churn Early Warning System** | **This repo** |
| 3 | APAC Subscriber Health Dashboard | Planned |
| 4 | Content ROI Attribution Engine | Planned |
| 6 | Subscriber Lifecycle Journey Analyst | Planned |
