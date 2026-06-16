<p align="center">
  <img src="assets/banner.svg" alt="Churn Early Warning System" width="100%"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.12"/>
  <img src="https://img.shields.io/badge/Claude-Sonnet_4.6_+_Haiku_4.5-D97706?style=flat-square" alt="Claude"/>
  <img src="https://img.shields.io/badge/DuckDB-1.5.0-FFF000?style=flat-square&logo=duckdb&logoColor=black" alt="DuckDB"/>
  <img src="https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?style=flat-square&logo=streamlit&logoColor=white" alt="Streamlit"/>
  <img src="https://img.shields.io/badge/Agents-5-003087?style=flat-square" alt="5 Agents"/>
  <img src="https://img.shields.io/badge/Markets-10_APAC-16A34A?style=flat-square" alt="10 APAC Markets"/>
  <img src="https://img.shields.io/badge/License-MIT-94A3B8?style=flat-square" alt="MIT"/>
</p>

<br/>

<p align="center">
  <b>Multi-agent AI system that detects subscriber churn risk 7–21 days before cancellation.</b><br/>
  Natural language questions → 5-agent pipeline → structured risk alerts + intervention playbook.
</p>

---

## The Problem

Streaming platforms typically discover churn **after** the cancellation event. Post-mortem analysis is too late — the retention window is already closed.

```
BEFORE   Monthly churn report → post-mortem → too late to intervene
AFTER    Daily risk scan → at-risk segments → intervention triggered → subscriber retained
```

This system reads behavioural signals that precede cancellation and surfaces them with specific, ranked interventions while there is still time to act.

---

## How It Works

Ask a question in plain English. Five specialised agents work in sequence to deliver a structured, evidence-backed answer.

```
You: "Which subscribers are at critical churn risk this week?"
              │
              ▼
    ┌─────────────────────┐
    │     Orchestrator    │  Classifies question → routes to correct agents
    └────────┬────────────┘
             │
    ┌────────▼────────────┐
    │     Data Agent      │  Natural language → DuckDB SQL → result set
    └────────┬────────────┘  (Haiku 4.5 — fast + cheap)
             │
    ┌────────▼────────────┐
    │  Churn Signal Agent │  Interprets signals → risk tier → churn segment
    └────────┬────────────┘  (Sonnet 4.6 — deep behavioural reasoning)
             │
    ┌────────▼────────────┐
    │ Intervention Agent  │  Retention tactics ranked by expected impact
    └────────┬────────────┘  (Sonnet 4.6 — APAC market strategy)
             │
    ┌────────▼────────────┐
    │   Quality Critic    │  Scores output 0-10 · rewrites if below threshold
    └────────┬────────────┘  (Haiku 4.5 — mechanical rubric)
             │
             ▼
    Structured answer with risk snapshot, root cause, and intervention plan
```

---

## The 5-Agent Team

| Agent | Model | Role | Output |
|---|---|---|---|
| **Orchestrator** | Haiku (routing) + Sonnet (synthesis) | Classifies question A–F, routes agents, synthesises final answer | SUMMARY / RISK SNAPSHOT / ACTION REQUIRED |
| **Data Agent** | Haiku 4.5 | NL → DuckDB SQL → clean result set. Never interprets. | Raw rows + columns |
| **Churn Signal Agent** | Sonnet 4.6 | Interprets behavioural signals. Assigns risk tier + churn segment. Root cause. | Risk analysis + segment breakdown |
| **Intervention Recommender** | Sonnet 4.6 | Retention tactics per segment + APAC market context. Ranked by expected impact. | Priority action list |
| **Quality Critic** | Haiku 4.5 | Scores every output 0–10 across 5 dimensions. Rewrites if score < 6. | Score + verdict + improved text |

---

## What It Answers

<table>
<tr>
<td width="50%">

**Category A — Risk Detection**
- Which subscribers are at CRITICAL churn risk this week?
- What % of each APAC market is at high risk?
- Which plan type has the worst churn outlook?

**Category B — Root Cause**
- Why are IN subscribers churning faster than AU?
- What behavioural signals drive churn risk this month?
- Why are Trial subscribers not converting in MY?

**Category C — Segmentation**
- Break down at-risk subscribers by churn segment.
- How many Content-Disengaged vs. Habitual-Declining?
- What does the average at-risk subscriber look like in KR?

</td>
<td width="50%">

**Category D — Interventions**
- What should we do about Trial-Expiring subscribers in MY?
- Generate an intervention plan for all HIGH risk subscribers.
- What is the highest-ROI retention action this week?

**Category E — Trends**
- Is churn risk improving or worsening week over week?
- Which APAC market has the fastest-growing churn risk?

**Category F — Alerts**
- Flag any market where CRITICAL risk exceeded 8%.
- Alert: Trial subscribers with < 3 sessions expiring this week.
- Daily churn risk summary across all APAC markets.

</td>
</tr>
</table>

---

## Churn Segments

The Churn Signal Agent classifies every at-risk subscriber into one of five actionable segments.

| Segment | Key Signal | Top Intervention | Expected Lift |
|---|---|---|---|
| **Content-Disengaged** | Low genre diversity + declining sessions + high recency | Personalised genre recommendation push | +12–18% reactivation |
| **Habitual-Declining** | Was daily viewer, `frequency_ratio` < 0.5 | Re-engagement push + habit restoration | +15–20% session recovery |
| **Trial-Expiring** | Trial plan + < 5 sessions, expiry imminent | Urgency push + conversion offer | +20–28% trial-to-paid |
| **Price-Sensitive** | Recent downgrade or `payment_failed` event | Retention offer / plan save | +30–40% cancel prevention |
| **Content-Finished** | Completed series + 0 new starts in 7d | "What to watch next" recommendation | +22–30% next-title start |

---

## Key Churn Signals

```
frequency_ratio   = sessions_last_7d / (sessions_last_30d / 4)
                    < 0.5  → sharp frequency decline (top predictor)
                    < 0.25 → extreme decline, intervention urgent

recency_days      > 14  → warning signal
                  > 21  → high-risk
                  > 30  → near-certain churn

completion_decay  = completion_rate_7d - completion_rate_30d
                    < -0.15 → subscriber completing far fewer episodes

churn_risk_score  → 0–1 composite
                    > 0.7 = CRITICAL  (act today)
                    0.5–0.7 = HIGH    (act this week)
                    0.3–0.5 = MEDIUM  (monitor)
                    < 0.3  = LOW      (stable)
```

---

## Sample Output

```
Q: "Break down at-risk subscribers by segment and tell me what to do."

SUMMARY:
  3,247 subscribers are at HIGH or CRITICAL churn risk (16.2% of active base).
  Dominant segment: Content-Disengaged (34.6%), driven by frequency collapse.

RISK SNAPSHOT:
  CRITICAL: 1,043 subscribers
  HIGH:     2,204 subscribers
  MEDIUM:   4,100 (for context)

KEY FINDINGS:
  · Content-Disengaged: 1,124 subs — avg 23 days silent, genre diversity = 1
  · Trial-Expiring:       503 subs — avg 2 sessions, expiry within 5 days
  · Habitual-Declining:   891 subs — frequency_ratio = 0.28 (was daily, now weekly)

ACTION REQUIRED:
  1. Content-Disengaged → Personalised genre push notification | Marketing | Today
  2. Trial-Expiring     → Urgency push + 15% first-month offer | CRM | Today
  3. Habitual-Declining → Re-engagement sequence               | Automated | 24h

─────────────────────────────────────────────────
Quality score: 8.6/10 | APPROVED
```

---

## Token Optimisation

Each step uses the right model for the job — no Sonnet tokens wasted on simple tasks.

| Step | Model | Max Tokens | Why |
|---|---|---|---|
| Question routing (A–F) | **Haiku 4.5** | 256 | Structured classification — 3 output lines |
| SQL generation | **Haiku 4.5** | 1024 | Template-following, not reasoning |
| Quality scoring | **Haiku 4.5** | 2048 | Mechanical rubric application |
| Churn signal analysis | **Sonnet 4.6** | 1024 | Deep behavioural pattern reasoning |
| Intervention recommendations | **Sonnet 4.6** | 1024 | APAC market strategy + ranking |
| Final synthesis | **Sonnet 4.6** | 800 | Multi-agent output integration |

---

## Dashboard

Four-tab Streamlit dashboard at **`http://localhost:8501`**

| Tab | What you see |
|---|---|
| **Agent Chat** | Type any question · live pipeline display · answer with quality score |
| **Churn Risk Dashboard** | KPI cards · market risk bar chart · risk tier donut · top CRITICAL subscriber table |
| **Subscriber Segments** | Segment breakdown chart · key signal table · Market × Segment heatmap |
| **Data Explorer** | Free-form SQL on live DB · 6 example queries · schema reference · CSV export |

> **Error logging:** Every query failure and agent error is written to `logs/dashboard_errors.log` with full traceback. The sidebar shows the last 6 entries live.

---

## Setup

```bash
# 1. Clone
git clone https://github.com/Pratkashyap/churn-early-warning-system
cd churn-early-warning-system

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set your Anthropic API key
cp .env.example .env
# Open .env and set: ANTHROPIC_API_KEY=sk-ant-...

# 4. Generate the database (one-time, ~2 min)
python data/generate_data.py

# 5. Verify the database
python data/check_db.py

# 6. Launch the dashboard
streamlit run dashboard_app.py
# → http://localhost:8501

# 7. Or use terminal mode
python src/main.py                           # interactive
python src/main.py --test                    # run 5 official test cases
python src/main.py --question "..."          # single question
```

---

## Project Structure

```
churn-early-warning-system/
├── assets/
│   └── banner.svg                  ← README banner
├── src/
│   ├── orchestrator.py             ← Routing (Haiku) + synthesis (Sonnet)
│   ├── data_agent.py               ← NL → SQL → DuckDB (Haiku)
│   ├── churn_signal_agent.py       ← Risk tier + churn segment (Sonnet)
│   ├── intervention_agent.py       ← Retention tactics (Sonnet)
│   ├── quality_critic.py           ← 0–10 scorer + rewriter (Haiku)
│   └── main.py                     ← Terminal UI (Rich)
├── data/
│   ├── generate_data.py            ← Generates apac_churn.db
│   └── check_db.py                 ← Row count verification
├── logs/
│   └── dashboard_errors.log        ← Auto-generated on first error
├── dashboard_app.py                ← Streamlit dashboard — 4 tabs
├── requirements.txt
├── .env.example
├── PROJECT2_SUMMARY.md             ← End-to-end project documentation
└── README.md
```

---

## Data

**Database:** `apac_churn.db` (DuckDB 1.5.0) — generated by `data/generate_data.py`

| Table | Rows | Description |
|---|---|---|
| `subscribers` | 20,000 | Core identity, plan, status, churn flag |
| `churn_risk_scores` | 20,000 | Pre-computed risk signals per subscriber |
| `viewing_history` | ~120,000 | Viewing sessions with completion + watch time |
| `subscription_events` | ~60,000 | Plan changes, payments, cancellations |
| `titles` | 60 | Content library with genre + market strength |

**Markets:** `AU · SG · HK · IN · JP · KR · TW · MY · TH · NZ`

---

## Part of the APAC Streaming Multi-Agent AI Series

| # | Project | Status |
|---|---|---|
| 1 | [Title Performance Analyst](https://github.com/Pratkashyap/Title-Performance-AI-Team) | Complete |
| **2** | **Churn Early Warning System** | **This repo** |
| 3 | APAC Subscriber Health Dashboard | Planned |
| 4 | Content ROI Attribution Engine | Planned |
| 6 | Subscriber Lifecycle Journey Analyst | Planned |

---

<p align="center">
  <sub>Built with Claude Sonnet 4.6 + Haiku 4.5 · Python 3.12 · DuckDB · Streamlit</sub>
</p>
