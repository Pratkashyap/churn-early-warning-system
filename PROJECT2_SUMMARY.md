# Project 2 — Churn Early Warning System
## End-to-End Summary

**Domain:** APAC Streaming — subscriber retention  
**Built:** June 2026  
**Status:** Complete — all 5 agents built, DB generated, dashboard live

---

## 1. The Problem This Solves

Streaming platforms discover churn after the cancellation event. By then the retention window is closed.

This system reads behavioural signals **7–21 days before** a subscriber cancels and surfaces them with specific, ranked interventions while there is still time to act.

| Before | After |
|---|---|
| Monthly churn report | Daily risk scan |
| Post-mortem analysis | At-risk segments flagged in real time |
| Intervention too late | Action triggered while subscriber is still active |

---

## 2. Architecture — 5-Agent Supervisor Pattern

```
User question
      │
      ▼
 Orchestrator (Haiku — routing, Sonnet — synthesis)
      │
      ├──▶ Data Agent (Haiku) ──▶ DuckDB apac_churn.db
      │         │
      │         └──▶ Churn Signal Agent (Sonnet) ──▶ risk tier + segment + root cause
      │                   │
      │                   └──▶ Intervention Recommender (Sonnet) [Cat D only]
      │
      └──▶ Quality Critic (Haiku) ──▶ score 0-10 + rewrite if needed
                │
                ▼
           Final answer to user
```

### Why supervisor over swarm or chain

- Orchestrator is the single point of truth for routing — debugging is trivial
- Each agent has one decision type; failure is isolated to that agent
- Quality Critic acts as a final gate — no sub-threshold output reaches the user

---

## 3. Agent Specifications

### 3.1 Orchestrator
| | |
|---|---|
| **Model** | Haiku 4.5 for routing (classification only, max_tokens=256) + Sonnet 4.6 for synthesis (max_tokens=800) |
| **Decision** | Which category is this question? Which agents are needed? Synthesise into structured answer. |
| **Input** | Raw user question |
| **Output** | CATEGORY (A–F) + DATA_QUERY + routing flags → final SUMMARY / RISK SNAPSHOT / KEY FINDINGS / ACTION REQUIRED |
| **Token optimisation** | Routing uses Haiku (trivial classification task). Synthesis uses Sonnet (requires multi-agent output integration). |

### 3.2 Data Agent
| | |
|---|---|
| **Model** | Haiku 4.5 (max_tokens=1024) |
| **Decision** | What SQL retrieves the needed subscriber risk data? |
| **Input** | Natural language question + full schema context |
| **Output** | Raw DuckDB result set (rows + columns). Never interprets. |
| **Self-healing** | One automatic SQL retry on execution error, with error fed back to model. |

### 3.3 Churn Signal Agent
| | |
|---|---|
| **Model** | Sonnet 4.6 (max_tokens=1024) |
| **Decision** | Is this subscriber at risk? What signals? Which churn segment? Root cause? |
| **Domain expertise** | Recency thresholds, frequency decay formula, completion decay, genre diversity, trial conversion patterns, APAC market context |
| **Output** | RISK SUMMARY + DOMINANT SIGNALS + SEGMENT BREAKDOWN + MARKET HOTSPOTS + ROOT CAUSE + CONFIDENCE |

### 3.4 Intervention Recommender
| | |
|---|---|
| **Model** | Sonnet 4.6 (max_tokens=1024) |
| **Decision** | What retention action should be taken, in what order, with what expected impact? |
| **Domain expertise** | 5 segment × 3 tactic matrix. APAC market nuances (IN = price, JP = quality, SG/HK = never discount). Impact estimates per tactic. |
| **Output** | PRIORITY ACTIONS (ranked) + MARKET ADJUSTMENTS + ESTIMATED IMPACT + URGENCY |
| **Trigger** | Only runs for Category D questions or when orchestrator sets NEEDS_INTERVENTION=YES |

### 3.5 Quality Critic
| | |
|---|---|
| **Model** | Haiku 4.5 (max_tokens=2048) |
| **Decision** | Is this output ready for a VP to read? |
| **Scoring** | Specificity + Actionability + Accuracy + Completeness + Tone (0–10 each, average) |
| **Thresholds** | ≥8.0 = APPROVED · 6–7.9 = ENHANCED (rewrite weakest dimension) · <6.0 = REWRITE (full rewrite) |
| **Cap** | Maximum one rewrite cycle. If still <6 after rewrite, delivers with caveat. |

---

## 4. Token Optimisation Strategy

| Task | Model | Max tokens | Reasoning |
|---|---|---|---|
| Question routing (A–F classification) | Haiku | 256 | Simple structured output: 3 lines |
| SQL generation | Haiku | 1024 | Template-following, not reasoning |
| Quality scoring | Haiku | 2048 | Mechanical rubric application |
| Churn signal analysis | Sonnet | 1024 | Pattern recognition in behavioural data |
| Intervention recommendations | Sonnet | 1024 | Domain-specific ranked decision |
| Final synthesis | Sonnet | 800 | Multi-source integration with structure |

**Savings vs. original design:** Routing moved from Sonnet (512) to Haiku (256) = ~90% cost reduction for that step. Signal and intervention agents reduced from max_tokens=2048 to 1024 = 50% fewer output tokens on those calls.

---

## 5. Data Schema

**Database:** `apac_churn.db` (DuckDB 1.5.0)  
**Location:** `project2/data/apac_churn.db`

| Table | Rows | Description |
|---|---|---|
| `subscribers` | 20,000 | Core subscriber identity, plan, status, churn flag |
| `titles` | 60 | Content library with genre, format, market strength |
| `viewing_history` | ~120,000 | Individual viewing sessions with completion and watch time |
| `churn_risk_scores` | 20,000 | Pre-computed risk signals: one row per subscriber |
| `subscription_events` | ~60,000 | Plan changes, payments, cancellations |

### Key fields in `churn_risk_scores`

| Field | What it means | Danger threshold |
|---|---|---|
| `churn_risk_score` | 0–1 composite score | >0.7 = CRITICAL |
| `risk_tier` | CRITICAL / HIGH / MEDIUM / LOW | |
| `churn_segment` | Which type of churner | |
| `recency_days` | Days since last watch session | >21 = high risk |
| `frequency_ratio` | sessions_last_7d / (sessions_last_30d / 4) | <0.5 = danger |
| `completion_decay` | completion_rate_7d - completion_rate_30d | <-0.15 = worsening |
| `genre_diversity_30d` | Distinct genres watched in 30 days | ≤1 = content exhaustion |

### Churn Segments

| Segment | Primary signal | Top intervention |
|---|---|---|
| Content-Disengaged | Low genre diversity + high recency | Personalised genre push |
| Habitual-Declining | frequency_ratio < 0.5 on a previously habitual viewer | Re-engagement push |
| Trial-Expiring | Trial plan + < 5 sessions + expiry imminent | Urgency + conversion offer |
| Price-Sensitive | Recent downgrade or payment_failed | Retention offer / plan save |
| Content-Finished | Series completed + 0 new starts in 7d | "What to watch next" |
| Low-Risk | No significant signals | Monitor only |

---

## 6. Question Categories

| Cat | Type | Example | Agents invoked |
|---|---|---|---|
| A | Risk Detection | "Who is at CRITICAL risk this week?" | Data + Signal |
| B | Root Cause | "Why are IN subscribers churning faster?" | Data + Signal |
| C | Segmentation | "Break down at-risk by churn segment" | Data + Signal |
| D | Intervention | "What should we do about Trial-Expiring?" | Data + Signal + Intervention |
| E | Trend | "Is churn risk improving WoW?" | Data + Signal |
| F | Alert | "Flag markets over 8% CRITICAL" | Data + Orchestrator formats directly |

---

## 7. Dashboard

**File:** `dashboard_app.py`  
**Launch:** `streamlit run dashboard_app.py`  
**URL:** [http://localhost:8501](http://localhost:8501)

### 4 Tabs

| Tab | Content |
|---|---|
| **Agent Chat** | Type any question → live pipeline display → structured answer with quality score |
| **Churn Risk Dashboard** | 6 KPI cards + market bar chart + risk tier donut + plan risk chart + top CRITICAL subscriber table |
| **Subscriber Segments** | Horizontal segment bar + signal summary table + Market × Segment heatmap |
| **Data Explorer** | Free-form SQL on live DB + 6 example queries + schema reference + CSV download |

### Error Logging

All dashboard errors are logged to `logs/dashboard_errors.log` with:
- Timestamp
- Error context (which query or agent call failed)
- Full exception message and stack trace

The sidebar shows the last 6 log entries so failures are visible without opening the file.

---

## 8. File Structure

```
project2/
├── dashboard_app.py              ← Streamlit dashboard (4 tabs + error logging)
├── src/
│   ├── orchestrator.py           ← Routing (Haiku) + synthesis (Sonnet)
│   ├── data_agent.py             ← NL → SQL → DuckDB (Haiku)
│   ├── churn_signal_agent.py     ← Risk tier + churn segment (Sonnet)
│   ├── intervention_agent.py     ← Retention tactics (Sonnet)
│   ├── quality_critic.py         ← 0-10 scorer + rewriter (Haiku)
│   └── main.py                   ← Rich terminal UI (interactive + test mode)
├── data/
│   ├── generate_data.py          ← Generates apac_churn.db
│   ├── check_db.py               ← Quick row count verification
│   └── apac_churn.db             ← DuckDB (gitignored — run generate first)
├── logs/
│   └── dashboard_errors.log      ← Auto-generated on first error
├── requirements.txt
├── .env.example
├── .gitignore
└── PROJECT2_SUMMARY.md           ← This file
```

---

## 9. How to Run

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set API key
cp .env.example .env
# Add: ANTHROPIC_API_KEY=sk-ant-...

# 3. Generate the database (one-time)
python data/generate_data.py

# 4. Verify DB
python data/check_db.py

# 5. Launch dashboard → http://localhost:8501
streamlit run dashboard_app.py

# 6. Or use the terminal
python src/main.py               # interactive
python src/main.py --test        # run 5 official test cases
python src/main.py --question "Which subscribers are at CRITICAL churn risk?"
```

---

## 10. Performance Targets (4-Level Evaluation Framework)

| Level | What it measures | Target |
|---|---|---|
| L1 — Output Quality | Quality Critic score | ≥8.0 average |
| L2 — Technical | Per-agent latency | Haiku <2s · Sonnet <6s · Total <15s |
| L3 — Routing | % of questions correctly classified A–F | >90% |
| L4 — Domain | Churn predictions validated at 30-day follow-up | Precision >0.65, Recall >0.60 |

### Weekly review checklist
- [ ] Any agent avg Critic score <7.5? → fix its system prompt
- [ ] Routing errors in log? → fix Orchestrator classification prompt
- [ ] Any latency trending up? → check for token count creep in prompt
- [ ] Domain accuracy follow-up due? → pull 30-day cohort and check outcomes

---

## 11. Known Issues & Fixes

| Issue | Root cause | Fix applied |
|---|---|---|
| Dashboard fails silently | No error visibility | `_log_error()` on every `qry()` + agent call; sidebar log viewer |
| DB locked on startup | generate_data.py still running | Wait for PID to close (or kill process); WAL auto-merges on next clean connect |
| Pylance import warning on `orchestrator` | Static analyser can't see `sys.path.insert` | Runtime-only; not a real error. Ignore in IDE. |
| Unused imports in main.py | `time` and `quality_critic` were imported but not used | Removed |
| Unused `json` import in churn_signal_agent.py | Leftover from earlier version | Removed |

---

## 12. What Was Learned Building This

| Insight | Applies to |
|---|---|
| Segmentation Agent is always a false positive in the 3-test filter — segmentation is output of the signal agent, not a separate decision | Every future project |
| `sys.path.insert()` for local module resolution in Streamlit is fine at runtime; Pylance will always flag it | Dashboard projects |
| DuckDB WAL file persists until writer closes connection — other readers get lock error | Any DuckDB multi-process setup |
| Routing step (classify A–F) is a perfect Haiku task — structured, short, rule-based | Every orchestrator pattern |
| max_tokens=2048 on specialist agents is wasteful — 1024 is sufficient for structured output formats | Signal + intervention agents |
| Quality Critic should always be Haiku — scoring is mechanical, not deep reasoning | Every project |
