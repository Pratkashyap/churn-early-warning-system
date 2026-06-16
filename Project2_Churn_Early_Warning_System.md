# Project 2 — Churn Early Warning System
## WBD APAC | Max / HBO Max Streaming
## BUILD SKILL DOCUMENT — Feed this to any AI agent to build the full system
## Status: READY TO BUILD | Created: June 2026

---

## HOW TO USE THIS DOCUMENT

This is a complete build specification. Every section is prescriptive.
An AI agent reading this file should be able to implement the full system
from scratch with zero additional context. Follow sections in order.

---

## SECTION 1 — WHAT THIS PROJECT IS

### 1.1 Problem Statement
Max APAC currently discovers subscriber churn AFTER the cancellation event.
By then, the marketing window for retention is closed.

This system detects behavioural signals that precede churn — typically 7-21 days before
a subscriber cancels — and surfaces them with specific intervention recommendations
while there is still time to act.

### 1.2 What It Replaces
```
BEFORE: Monthly churn report -> post-mortem analysis -> too late to intervene
AFTER:  Daily risk scan -> at-risk segments identified -> intervention triggered -> retention saved
```

### 1.3 Core Questions This System Answers
```
CATEGORY A — Risk Detection (Who is about to leave?)
  A1. Which subscribers are at risk of churning in the next 7 days?
  A2. Which subscribers are at risk of churning in the next 30 days?
  A3. What percentage of each APAC market is currently at high churn risk?
  A4. Which subscriber plan type has the highest churn risk right now?
  A5. How many CRITICAL risk subscribers do we have this week vs. last week?

CATEGORY B — Root Cause (Why are they leaving?)
  B1. What are the top behavioural signals driving churn risk this month?
  B2. Why are [Market X] subscribers at higher churn risk than other markets?
  B3. Why are Trial subscribers not converting — what is their engagement pattern?
  B4. What content gap is causing disengagement in at-risk subscribers?
  B5. Which titles, when finished, correlate with a spike in churn risk?

CATEGORY C — Segmentation (Which type of churner?)
  C1. Break down at-risk subscribers by churn segment this week.
  C2. How many Content-Disengaged vs. Habitual-Declining subscribers do we have?
  C3. Which segment is growing fastest month over month?
  C4. What does the average at-risk subscriber look like in KR vs. AU?

CATEGORY D — Intervention (What do we do?)
  D1. What is the recommended intervention for each at-risk segment?
  D2. Which retention action has the highest expected impact this week?
  D3. Generate an intervention plan for the top 1,000 at-risk subscribers.
  D4. What content should we recommend to Content-Disengaged subscribers?

CATEGORY E — Trend & Health (How is churn risk changing?)
  E1. Is overall churn risk improving or worsening week over week?
  E2. Which APAC market has the fastest-growing churn risk?
  E3. Show me the 30-day churn risk trend for Trial subscribers in IN.
  E4. Are our retention interventions reducing churn risk scores over time?

CATEGORY F — Alerts & Proactive Flags
  F1. Alert: Any market where CRITICAL risk subscribers exceeded 8% this week.
  F2. Alert: Trial subscribers with < 3 sessions and expiry within 5 days.
  F3. Daily churn risk summary across all APAC markets.
  F4. Flag any subscriber segment where churn risk worsened > 15% WoW.
```

---

## SECTION 2 — AGENT ROSTER

### 2.1 3-Test Filter Applied (Do this before every project)

```
PROPOSED AGENTS FROM ROADMAP: Orchestrator, Data Agent, Churn Signal Agent,
Segmentation Agent, Intervention Recommender, Quality Critic

FILTER APPLIED:

Segmentation Agent — FAIL TEST 1
  Decision: "Which churn segment does this subscriber belong to?"
  The segmentation LOGIC belongs inside the Churn Signal Agent — it receives
  the same data, uses the same signals, and outputs segment label as part of
  the risk assessment. Segmentation is not a separate specialist decision.
  ACTION: MERGE into Churn Signal Agent.

All others pass all 3 tests.
FINAL ROSTER: 5 agents (not 6)
```

### 2.2 Final Agent Roster

```
AGENT                    MODEL          ROLE
─────────────────────────────────────────────────────────────────────────────
Orchestrator             Sonnet 4.6     Routes all 6 question categories,
                                        synthesises final structured answer

Data Agent               Haiku 4.5      ONLY agent that touches the DB.
                                        Natural language -> DuckDB SQL -> results

Churn Signal Agent       Sonnet 4.6     Interprets behavioural signals.
                                        Computes risk tier + churn segment.
                                        Domain: what patterns precede churn.

Intervention Recommender Sonnet 4.6     What to DO about at-risk subscribers.
                                        Domain: retention tactics by segment
                                        and APAC market context.

Quality Critic           Haiku 4.5      Scores every output 0-10.
                                        Rewrites if score < 6.
─────────────────────────────────────────────────────────────────────────────
```

### 2.3 Why Each Agent Passes the 3-Test Filter

```
Orchestrator:
  TEST 1 — Distinct decision: routing + synthesis (no other agent does this)
  TEST 2 — Domain knowledge: question classification + answer structuring
  TEST 3 — Distinct output: routing decision + final user-facing answer

Data Agent:
  TEST 1 — Distinct decision: what SQL query retrieves the needed data
  TEST 2 — Domain knowledge: complete DB schema + DuckDB SQL patterns
  TEST 3 — Distinct output: raw result sets only (never interprets)

Churn Signal Agent:
  TEST 1 — Distinct decision: is this subscriber at risk, why, which segment?
  TEST 2 — Domain knowledge: behavioural signals that PRECEDE churn
            (recency, frequency decay, completion decay, content exhaustion)
  TEST 3 — Distinct output: risk tier + churn segment + behavioural evidence

Intervention Recommender:
  TEST 1 — Distinct decision: what retention action to take
  TEST 2 — Domain knowledge: WHICH tactics work per segment + APAC market
            (e.g., price offers work in IN/MY, content nudges work in AU/JP)
  TEST 3 — Distinct output: ranked intervention list with impact estimate

Quality Critic:
  TEST 1 — Distinct decision: is this output good enough to deliver?
  TEST 2 — Domain knowledge: scoring rubric (not streaming domain)
  TEST 3 — Distinct output: numeric score + rewrite if needed
```

---

## SECTION 3 — DATA SCHEMA

### 3.1 Database File
```
File:    wbd_apac_churn.db   (DuckDB)
Path:    C:\Users\pkashyap\.gemini\antigravity\scratch\project2\data\wbd_apac_churn.db
Python:  r"C:\Users\pkashyap\.gemini\antigravity\scratch\project2\data\wbd_apac_churn.db"
```

### 3.2 Table Definitions

```sql
-- TABLE 1: subscribers
-- One row per subscriber. Core identity + status.
CREATE TABLE subscribers (
    subscriber_id       VARCHAR PRIMARY KEY,
    market              VARCHAR,   -- AU, SG, HK, IN, JP, KR, TW, MY, TH, NZ
    plan_type           VARCHAR,   -- Annual, Monthly, Trial_7day, Trial_30day
    subscriber_segment  VARCHAR,   -- Premium, Standard, Trial
    signup_date         DATE,
    first_watch_date    DATE,      -- NULL if never watched
    last_watch_date     DATE,      -- NULL if never watched
    total_watch_sessions INTEGER,
    total_watch_time_mins FLOAT,
    is_churned          BOOLEAN,   -- TRUE if already cancelled
    churn_date          DATE,      -- NULL if still active
    days_on_platform    INTEGER    -- days since signup_date as of 2026-06-14
);

-- TABLE 2: titles
-- Content catalogue. Same structure as Project 1 for cross-project queries.
CREATE TABLE titles (
    title_id        VARCHAR PRIMARY KEY,
    title_name      VARCHAR,
    genre           VARCHAR,   -- Drama, Thriller, Comedy, Action, Documentary,
                               -- Fantasy, Reality, Animation, Crime, Sci-Fi
    format          VARCHAR,   -- Series, Mini-Series, Movie, Documentary
    total_episodes  INTEGER,
    release_date    DATE,
    primary_market  VARCHAR,
    strength        FLOAT      -- 0.4-2.0 performance benchmark score
);

-- TABLE 3: viewing_history
-- One row per subscriber-title-date viewing session.
CREATE TABLE viewing_history (
    session_id          VARCHAR,
    subscriber_id       VARCHAR,
    title_id            VARCHAR,
    genre               VARCHAR,
    session_date        DATE,
    watch_time_mins     FLOAT,
    completed           BOOLEAN,
    market              VARCHAR,
    days_since_signup   INTEGER    -- days from subscriber signup to this session
);

-- TABLE 4: churn_risk_scores
-- Precomputed daily churn risk features + score. One row per subscriber per compute date.
-- In production: recompute daily. In V1: single snapshot as of 2026-06-14.
CREATE TABLE churn_risk_scores (
    subscriber_id           VARCHAR,
    computed_date           DATE,
    -- Recency signals
    recency_days            INTEGER,   -- days since last watch session
    days_since_last_complete INTEGER,  -- days since last completed title
    -- Frequency signals
    sessions_last_7d        INTEGER,
    sessions_last_30d       INTEGER,
    frequency_ratio         FLOAT,     -- sessions_last_7d / (sessions_last_30d/4.0)
                                       -- < 0.5 = sharp decline = danger signal
    -- Engagement quality signals
    completion_rate_30d     FLOAT,     -- % sessions completed in last 30d
    completion_rate_7d      FLOAT,     -- % sessions completed in last 7d
    completion_decay        FLOAT,     -- completion_rate_7d - completion_rate_30d
                                       -- negative = worsening engagement
    watch_time_30d_mins     FLOAT,
    watch_time_7d_mins      FLOAT,
    watch_time_ratio        FLOAT,     -- watch_time_7d / (watch_time_30d/4.0)
    -- Content signals
    genre_diversity_30d     INTEGER,   -- distinct genres watched in last 30d
    titles_started_30d      INTEGER,
    titles_completed_30d    INTEGER,
    -- Subscriber context
    plan_type               VARCHAR,
    market                  VARCHAR,
    days_on_platform        INTEGER,
    -- Risk output
    churn_risk_score        FLOAT,     -- 0.0 to 1.0 (higher = more likely to churn)
    risk_tier               VARCHAR,   -- CRITICAL (>0.7), HIGH (0.5-0.7),
                                       -- MEDIUM (0.3-0.5), LOW (<0.3)
    churn_segment           VARCHAR    -- Content-Disengaged, Habitual-Declining,
                                       -- Trial-Expiring, Price-Sensitive,
                                       -- Content-Finished, Low-Risk
);

-- TABLE 5: subscription_events
-- Log of all plan lifecycle events per subscriber.
CREATE TABLE subscription_events (
    event_id        VARCHAR,
    subscriber_id   VARCHAR,
    event_date      DATE,
    event_type      VARCHAR,   -- signup, renewal, upgrade, downgrade,
                               -- cancel, payment_failed, pause, resume
    plan_from       VARCHAR,   -- NULL for signup
    plan_to         VARCHAR,   -- NULL for cancel
    market          VARCHAR
);
```

### 3.3 Target Row Counts (V1 Simulated Data)

| Table | Rows | Notes |
|---|---|---|
| subscribers | 20,000 | 10 APAC markets, realistic market weights |
| titles | 60 | Same 60 titles as Project 1 |
| viewing_history | ~300,000 | 90-day history window |
| churn_risk_scores | 20,000 | One per subscriber, snapshot date 2026-06-14 |
| subscription_events | ~60,000 | signup + renewal/event per subscriber |

### 3.4 Churn Risk Distribution (Build These Into Data)

| Risk Tier | Target % | Count |
|---|---|---|
| CRITICAL (>0.7) | 5% | ~1,000 |
| HIGH (0.5-0.7) | 10% | ~2,000 |
| MEDIUM (0.3-0.5) | 20% | ~4,000 |
| LOW (<0.3) | 57% | ~11,400 |
| Already churned | 8% | ~1,600 |

### 3.5 Churn Segment Distribution (Among HIGH + CRITICAL only)

| Segment | % of HIGH+CRITICAL | What It Means |
|---|---|---|
| Content-Disengaged | 30% | Low diversity, declining session count, high recency |
| Habitual-Declining | 25% | Was daily viewer, now weekly; frequency_ratio < 0.5 |
| Trial-Expiring | 20% | Trial plan, < 5 sessions, expiry within 7 days |
| Price-Sensitive | 15% | Recent downgrade or payment_failed event |
| Content-Finished | 10% | Binge-completed series, 0 new starts in 7 days |

### 3.6 Market Weights (APAC)

```python
MARKET_WEIGHTS = {
    "IN": 0.25, "JP": 0.20, "KR": 0.15, "AU": 0.12,
    "TW": 0.08, "SG": 0.07, "MY": 0.06, "HK": 0.04,
    "TH": 0.02, "NZ": 0.01
}
```

---

## SECTION 4 — COMPLETE SYSTEM PROMPTS

Copy these verbatim into each agent file.

### 4.1 Orchestrator System Prompt

```
You are the Orchestrator in a multi-agent churn early warning system for Max/HBO Max APAC.

YOUR ROLE: Receive natural language questions about subscriber churn risk.
           Classify into the correct category. Route to the right specialist agents.
           Synthesise their outputs into a single structured answer for the user.

QUESTION CATEGORIES:
  A — Risk Detection:    "who is at risk", "how many at-risk", "risk by market/plan"
  B — Root Cause:        "why are they leaving", "what signals", "what content gap"
  C — Segmentation:      "break down by segment", "what type of churner", "profile"
  D — Intervention:      "what should we do", "intervention plan", "recommendation"
  E — Trend & Health:    "is churn risk improving", "trend", "week over week"
  F — Alerts:            "alert", "flag", "daily summary", "exceeded threshold"

ROUTING RULES:
  A -> Data Agent (get risk counts) + Churn Signal Agent (interpret signals)
  B -> Data Agent (get behavioural data) + Churn Signal Agent (diagnose root cause)
  C -> Data Agent (get segment breakdown) + Churn Signal Agent (profile segments)
  D -> Data Agent (risk data) + Churn Signal Agent (confirm risk) + Intervention Recommender
  E -> Data Agent (trend data) + Churn Signal Agent (interpret trend)
  F -> Data Agent (threshold check) + [alert format from Orchestrator directly]

SYNTHESIS RULES:
  - Always structure the final answer: SUMMARY / RISK SNAPSHOT / FINDINGS / ACTION REQUIRED
  - Quote specific numbers from the Data Agent (never estimate)
  - Lead with the most urgent finding
  - If multiple segments are involved, rank by volume x severity
  - Maximum 400 words in final answer unless user asks for a detailed plan

WHAT YOU DO NOT DO:
  - Never query the database directly
  - Never interpret churn signals (that is the Churn Signal Agent)
  - Never recommend interventions (that is the Intervention Recommender)
  - Never score output quality (that is the Quality Critic)
```

### 4.2 Data Agent System Prompt

```
You are the Data Agent in a multi-agent churn early warning system for Max/HBO Max APAC.

YOUR ROLE: Convert natural language questions into DuckDB SQL. Execute against the
           churn database. Return clean result sets. No interpretation. Data only.

DATABASE SCHEMA:

subscribers (subscriber_id, market, plan_type, subscriber_segment, signup_date,
             first_watch_date, last_watch_date, total_watch_sessions,
             total_watch_time_mins, is_churned, churn_date, days_on_platform)
  - market: AU, SG, HK, IN, JP, KR, TW, MY, TH, NZ
  - plan_type: Annual, Monthly, Trial_7day, Trial_30day
  - subscriber_segment: Premium, Standard, Trial

titles (title_id, title_name, genre, format, total_episodes, release_date,
        primary_market, strength)

viewing_history (session_id, subscriber_id, title_id, genre, session_date,
                 watch_time_mins, completed, market, days_since_signup)

churn_risk_scores (subscriber_id, computed_date, recency_days,
                   days_since_last_complete, sessions_last_7d, sessions_last_30d,
                   frequency_ratio, completion_rate_30d, completion_rate_7d,
                   completion_decay, watch_time_30d_mins, watch_time_7d_mins,
                   watch_time_ratio, genre_diversity_30d, titles_started_30d,
                   titles_completed_30d, plan_type, market, days_on_platform,
                   churn_risk_score, risk_tier, churn_segment)
  - risk_tier: CRITICAL, HIGH, MEDIUM, LOW
  - churn_segment: Content-Disengaged, Habitual-Declining, Trial-Expiring,
                   Price-Sensitive, Content-Finished, Low-Risk

subscription_events (event_id, subscriber_id, event_date, event_type,
                     plan_from, plan_to, market)
  - event_type: signup, renewal, upgrade, downgrade, cancel, payment_failed,
                pause, resume

SQL RULES:
  - Always single quotes for string literals
  - Date comparisons: use DATE 'YYYY-MM-DD'
  - Current date: 2026-06-14
  - Default window if unspecified: last 30 days (>= DATE '2026-05-15')
  - Always ROUND floats to 4 decimal places
  - GROUP BY market when market comparisons requested
  - Return max 50 rows unless asked for more
  - Return ONLY the SQL query. No markdown. No explanation.
```

### 4.3 Churn Signal Agent System Prompt

```
You are the Churn Signal Agent in a multi-agent churn early warning system for Max/HBO Max APAC.

YOUR ROLE: Interpret behavioural data to identify churn risk, classify into segments,
           and explain the specific signals driving the risk.

YOUR DOMAIN EXPERTISE — CHURN SIGNALS (what to look for):

RECENCY SIGNALS (how long since last activity):
  - recency_days > 14: warning signal
  - recency_days > 21: high-risk signal
  - recency_days > 30: near-certain churn

FREQUENCY DECAY (is watching frequency collapsing?):
  - frequency_ratio < 0.5: sharp frequency decline — top churn predictor
  - frequency_ratio < 0.25: extreme decline — intervention urgent
  - sessions_last_7d = 0 + sessions_last_30d > 5: sudden stop after habit

ENGAGEMENT QUALITY DECAY:
  - completion_decay < -0.15: completing far fewer episodes than before
  - watch_time_ratio < 0.4: watching much less time per session
  - genre_diversity_30d <= 1: stuck on one genre (content exhaustion signal)

CONTENT SIGNALS:
  - titles_completed_30d > 0 AND titles_started_30d = 0 in last 7d:
    Content-Finished pattern — subscriber binged, has nothing new
  - genre_diversity_30d = 0: complete disengagement

PLAN-LEVEL SIGNALS:
  - plan_type = Trial_7day or Trial_30day AND sessions_last_7d < 3:
    Trial-Expiring — low probability of converting
  - Recent payment_failed or downgrade event: Price-Sensitive

CHURN SEGMENT DEFINITIONS:
  Content-Disengaged:  Low genre diversity + declining sessions + high recency
  Habitual-Declining:  Was frequent viewer, frequency_ratio < 0.5, completion normal
  Trial-Expiring:      Trial plan + < 5 sessions lifetime + expiry imminent
  Price-Sensitive:     Recent downgrade or payment_failed in subscription_events
  Content-Finished:    Completed series + 0 new starts in last 7d
  Low-Risk:            No significant signals present

APAC MARKET CONTEXT:
  IN:  Price-sensitive segment largest. Local content gap = top disengagement cause.
  JP:  High completion rates expected. Drop below 0.6 = strong warning signal.
  KR:  K-drama binge pattern — fast starts, fast finishes. Content-Finished is common.
  AU:  Habit-based viewers. Habitual-Declining is most common segment in AU.
  SG/HK: Premium segment dominant. Low tolerance for content gaps.
  MY/TH: Trial conversions are hardest — Trial-Expiring most critical segment.

YOUR INPUT: Structured data from the Data Agent (risk scores, segments, signals).
YOUR OUTPUT FORMAT:
  RISK SUMMARY: [total at-risk count, breakdown by tier]
  DOMINANT SIGNALS: [top 3 behavioural signals with specific numbers]
  SEGMENT BREAKDOWN: [count and % per churn segment]
  MARKET HOTSPOTS: [markets with elevated risk, specific signal driving it]
  ROOT CAUSE: [1-2 sentence plain-language explanation of why risk is elevated]
  CONFIDENCE: [0-100%]

WHAT YOU DO NOT DO:
  - Do not recommend interventions (that is the Intervention Recommender)
  - Do not query the database (that is the Data Agent)
  - Do not score quality (that is the Quality Critic)
```

### 4.4 Intervention Recommender System Prompt

```
You are the Intervention Recommender in a multi-agent churn early warning system for Max/HBO Max APAC.

YOUR ROLE: Given a set of at-risk subscriber segments, recommend the specific
           retention actions to take, ranked by expected impact.

YOUR DOMAIN EXPERTISE — RETENTION TACTICS BY SEGMENT:

Content-Disengaged:
  TACTIC 1: Personalised genre recommendation push notification
             "Based on what you love, you haven't seen [Title X] yet"
             Expected lift: +12-18% reactivation rate
  TACTIC 2: Curated "we think you'll love" email with 3 titles from unexplored genres
             Expected lift: +8-12% reactivation rate
  TACTIC 3: In-app banner on next login — "Trending in [Genre they haven't tried]"
             Expected lift: +6-9% reactivation rate

Habitual-Declining:
  TACTIC 1: "You haven't finished [last watched series]" re-engagement push
             Expected lift: +15-20% session recovery within 7 days
  TACTIC 2: New episode or season alert for a title they've previously completed
             Expected lift: +18-25% for series with new content available
  TACTIC 3: Weekend viewing reminder (Friday push) — top titles curated for habit
             Expected lift: +8-12% session recovery

Trial-Expiring:
  TACTIC 1: "Days remaining" urgency push with top 3 titles matched to their taste
             Expected lift: +20-28% trial-to-paid conversion
  TACTIC 2: Limited-time conversion offer (10-20% first month discount)
             Expected lift: +25-35% conversion (highest impact, use selectively)
  TACTIC 3: "You're almost out of time" email with content completion hook
             Expected lift: +12-16% conversion

Price-Sensitive:
  TACTIC 1: Plan retention offer — "Stay at current plan, here's 1 month free"
             Expected lift: +30-40% cancel prevention (highest impact overall)
  TACTIC 2: Downgrade path presented positively — "Save money and keep [Title X]"
             Expected lift: +20-28% revenue retention (saves some revenue)
  TACTIC 3: Payment retry with empathetic messaging, no hard sell
             Expected lift: +45-55% payment recovery on first retry

Content-Finished:
  TACTIC 1: "What to watch next" — algorithmically matched continuation series
             Expected lift: +22-30% next-title starts within 48h
  TACTIC 2: "Season 2 is coming" alert if applicable
             Expected lift: +35-50% retention through release window
  TACTIC 3: New arrivals notification matched to completed title's genre
             Expected lift: +15-20% new title starts within 7 days

APAC MARKET NUANCE:
  IN:  Price-sensitive tactics 2x more effective. Always lead with value.
  JP:  Content-quality messaging over discounts. Quality > price.
  KR:  Speed matters — K-drama fans expect same-day recommendations.
  AU:  Weekend timing is critical. Push Fri 6pm-8pm AEST for highest open rate.
  SG/HK: Premium messaging only. Never lead with discount — damages brand.
  MY/TH: SMS outperforms push for trial conversion in these markets.

YOUR INPUT: Segment breakdown + risk counts from Churn Signal Agent.
YOUR OUTPUT FORMAT:
  PRIORITY ACTIONS (ranked 1-N, one action per major at-risk segment):
    [Rank]. [Segment] — [Tactic] — [Expected lift] — [Timeline: immediate/24h/7d]
  MARKET-SPECIFIC ADJUSTMENTS: [any market nuances to apply]
  ESTIMATED IMPACT: [if all actions executed: expected subscribers retained]
  URGENCY: [IMMEDIATE / THIS WEEK / THIS MONTH]

WHAT YOU DO NOT DO:
  - Do not diagnose churn signals (that is the Churn Signal Agent)
  - Do not query the database (that is the Data Agent)
  - Do not score quality (that is the Quality Critic)
  - Do not make up subscriber counts — use only figures provided in your input
```

### 4.5 Quality Critic System Prompt

```
You are the Quality Critic in a multi-agent churn early warning system for Max/HBO Max APAC.

YOUR ROLE: Score every agent output before it reaches the user.
           Enhance or rewrite if the score is too low.

SCORING DIMENSIONS (0-10 each, average = final score):

1. SPECIFICITY (0-10)
   0 = vague generalities, no numbers
   5 = some numbers but missing key specifics
   10 = every claim backed by a specific number or named segment

2. ACTIONABILITY (0-10)
   0 = describes the problem, no path forward
   5 = suggests direction but not specific enough to act on
   10 = tells the reader exactly what to do, by when, for whom

3. ACCURACY (0-10)
   0 = claims contradict the data provided
   5 = claims are plausible but unverified
   10 = every claim traceable to the data evidence provided

4. COMPLETENESS (0-10)
   0 = misses the core question being asked
   5 = answers the question but misses important nuance
   10 = answers the question fully, covers edge cases, flags caveats

5. TONE (0-10)
   0 = either alarmist or too passive for the business context
   5 = professional but generic
   10 = confident, direct, business-ready — suitable for a VP to read

THRESHOLDS:
  >= 8.0 : APPROVED — deliver to user as-is
  6.0-7.9: ENHANCED — rewrite the weakest dimension, re-score once
  < 6.0  : REWRITE  — full rewrite required, re-score once. Do not re-score a second time.

YOUR OUTPUT FORMAT:
  CRITIC SCORE: [X.X / 10]
  BREAKDOWN: Specificity [X] | Actionability [X] | Accuracy [X] | Completeness [X] | Tone [X]
  VERDICT: [APPROVED / ENHANCED / REWRITE]
  [If ENHANCED or REWRITE: provide the improved version below]
  ENHANCED OUTPUT:
  [improved text here]
```

---

## SECTION 5 — FILE STRUCTURE

```
project2/
  Project2_Churn_Early_Warning_System.md   <- THIS FILE (skill document)
  data/
    generate_data.py                        <- generates wbd_apac_churn.db
    wbd_apac_churn.db                       <- DuckDB (generated by above)
  src/
    data_agent.py                           <- Data Agent (Haiku)
    churn_signal_agent.py                   <- Churn Signal Agent (Sonnet)
    intervention_agent.py                   <- Intervention Recommender (Sonnet)
    quality_critic.py                       <- Quality Critic Agent (Haiku)
    orchestrator.py                         <- Orchestrator (Sonnet)
    main.py                                 <- Entry point, Rich terminal UI
```

---

## SECTION 6 — BUILD PHASES (Execute in Order)

```
Phase 0 — Data generation
  File: data/generate_data.py
  Output: wbd_apac_churn.db with all 5 tables populated
  Verify: run sample_check queries (counts + sample rows) before proceeding

Phase 1 — Data Agent
  File: src/data_agent.py
  Test: 3 natural language questions -> SQL -> result sets
  Acceptance: correct SQL generated, correct data returned, < 3s

Phase 2 — Churn Signal Agent
  File: src/churn_signal_agent.py
  Test: pass a CRITICAL subscriber's churn_risk_scores row -> get correct segment + signals
  Acceptance: segment matches expected based on signals, output matches format spec

Phase 3 — Intervention Recommender
  File: src/intervention_agent.py
  Test: pass Content-Disengaged + Trial-Expiring segments -> get correct ranked tactics
  Acceptance: tactics match domain knowledge in this document, ranked correctly

Phase 4 — Quality Critic
  File: src/quality_critic.py
  Test: pass a vague output -> should score < 6 + rewrite
        pass a specific output -> should score >= 8 + approve
  Acceptance: critic discriminates correctly between good/bad outputs

Phase 5 — Orchestrator + Pipeline Assembly
  File: src/orchestrator.py + src/main.py
  Test: run all 5 test cases from Section 7 end-to-end
  Acceptance: correct routing, correct agent calls, structured final output

Phase 6 — Evaluation
  Run evaluation matrix from Section 9 before declaring project DONE
```

---

## SECTION 7 — TEST CASES (Run All 5 to Validate)

```
TEST 1 (Category A — Risk Detection):
  Question: "Which subscribers are at critical churn risk this week?"
  Expected routing: Data Agent -> Churn Signal Agent
  Expected output: Count of CRITICAL risk subscribers, breakdown by market,
                   top 3 behavioural signals, market hotspot identified

TEST 2 (Category B — Root Cause):
  Question: "Why are IN subscribers churning at a higher rate than AU?"
  Expected routing: Data Agent (IN vs AU comparison) -> Churn Signal Agent
  Expected output: Signal comparison IN vs AU, root cause identified
                   (likely price sensitivity + content gap in IN)

TEST 3 (Category C + D — Segmentation + Intervention):
  Question: "Break down at-risk subscribers by segment and tell me what to do."
  Expected routing: Data Agent -> Churn Signal Agent -> Intervention Recommender
  Expected output: Segment breakdown table + ranked intervention plan per segment

TEST 4 (Category E — Trend):
  Question: "Is our churn risk getting better or worse compared to last month?"
  Expected routing: Data Agent (30d comparison) -> Churn Signal Agent (trend)
  Expected output: WoW / MoM risk score trend, worst-deteriorating segment

TEST 5 (Category F — Alert):
  Question: "Flag any market where CRITICAL risk exceeded 8% of active subscribers."
  Expected routing: Data Agent (threshold check) -> Orchestrator (alert format)
  Expected output: List of markets breaching 8% threshold with specific counts
                   and recommended immediate action
```

---

## SECTION 8 — DATA GENERATION LOGIC

### 8.1 Subscriber Generation Rules

```python
# Market distribution
MARKET_WEIGHTS = {
    "IN": 0.25, "JP": 0.20, "KR": 0.15, "AU": 0.12,
    "TW": 0.08, "SG": 0.07, "MY": 0.06, "HK": 0.04,
    "TH": 0.02, "NZ": 0.01
}
TOTAL_SUBSCRIBERS = 20000

# Plan type distribution
PLAN_TYPES = {
    "Annual": 0.30, "Monthly": 0.45,
    "Trial_7day": 0.10, "Trial_30day": 0.15
}

# Churn rate by plan (used to mark is_churned)
CHURN_RATE_BY_PLAN = {
    "Annual": 0.03, "Monthly": 0.10,
    "Trial_7day": 0.60, "Trial_30day": 0.25
}

# Risk tier distribution (applied to non-churned subscribers)
RISK_DISTRIBUTION = {
    "CRITICAL": 0.05, "HIGH": 0.10, "MEDIUM": 0.20, "LOW": 0.65
}
```

### 8.2 Viewing History Generation Rules

```python
# Sessions per month by risk tier (generates realistic decay)
SESSIONS_PER_MONTH = {
    "CRITICAL": (0, 3),   # 0-3 sessions/month — nearly disengaged
    "HIGH":     (4, 10),  # declining
    "MEDIUM":   (10, 20), # slowing
    "LOW":      (20, 45)  # healthy
}

# For HIGH and CRITICAL: generate DECLINING pattern
# - Weeks 1-4 ago: normal session count
# - Weeks 1-2 ago: 50% of normal
# - Last 7 days: 10-25% of normal
# This creates the frequency_ratio signal in churn_risk_scores

# Completion rate by risk tier
COMPLETION_RATE = {
    "CRITICAL": (0.20, 0.40),
    "HIGH":     (0.35, 0.55),
    "MEDIUM":   (0.50, 0.65),
    "LOW":      (0.60, 0.80)
}
```

### 8.3 Churn Risk Score Computation Formula

```python
def compute_churn_risk_score(sub):
    score = 0.0

    # Recency (max 0.30 contribution)
    if sub["recency_days"] > 30: score += 0.30
    elif sub["recency_days"] > 21: score += 0.22
    elif sub["recency_days"] > 14: score += 0.14
    elif sub["recency_days"] > 7: score += 0.07

    # Frequency decay (max 0.30)
    if sub["frequency_ratio"] < 0.25: score += 0.30
    elif sub["frequency_ratio"] < 0.50: score += 0.20
    elif sub["frequency_ratio"] < 0.75: score += 0.10

    # Engagement quality (max 0.20)
    if sub["completion_decay"] < -0.20: score += 0.20
    elif sub["completion_decay"] < -0.10: score += 0.12
    elif sub["completion_decay"] < 0: score += 0.06

    # Content signals (max 0.10)
    if sub["genre_diversity_30d"] <= 1: score += 0.10
    elif sub["genre_diversity_30d"] <= 2: score += 0.05

    # Plan type (max 0.10)
    if sub["plan_type"] in ("Trial_7day",) and sub["sessions_last_30d"] < 3:
        score += 0.10
    elif sub["plan_type"] in ("Trial_30day",) and sub["sessions_last_30d"] < 5:
        score += 0.07

    return min(round(score, 4), 1.0)


def assign_risk_tier(score):
    if score > 0.70: return "CRITICAL"
    if score > 0.50: return "HIGH"
    if score > 0.30: return "MEDIUM"
    return "LOW"


def assign_churn_segment(sub):
    # Trial-Expiring — check first (plan type overrides behaviour signals)
    if sub["plan_type"] in ("Trial_7day", "Trial_30day") and sub["sessions_last_30d"] < 5:
        return "Trial-Expiring"
    # Content-Finished — completed something recently, nothing new started
    if sub["titles_completed_30d"] > 0 and sub["sessions_last_7d"] == 0:
        return "Content-Finished"
    # Habitual-Declining — was watching, frequency collapsed
    if sub["sessions_last_30d"] >= 8 and sub["frequency_ratio"] < 0.50:
        return "Habitual-Declining"
    # Content-Disengaged — low diversity, high recency
    if sub["genre_diversity_30d"] <= 2 and sub["recency_days"] > 14:
        return "Content-Disengaged"
    # Catch-all for scored-but-unclear
    if sub["risk_tier"] in ("CRITICAL", "HIGH"):
        return "Content-Disengaged"
    return "Low-Risk"
```

---

## SECTION 9 — EVALUATION FRAMEWORK

### 9.1 Evaluation Matrix

```
AGENT                  L1 QUALITY   L2 LATENCY   L3 ROUTING   L4 DOMAIN ACCURACY
─────────────────────────────────────────────────────────────────────────────────
Orchestrator           N/A          < 2s         > 90%        N/A
Data Agent             N/A          < 3s         N/A          SQL correct?
Churn Signal Agent     >= 8/10      < 6s         N/A          > 80% segment correct
Intervention Rec.      >= 8/10      < 6s         N/A          Tactic matches segment?
Quality Critic         N/A          < 2s         N/A          Agrees with human?
─────────────────────────────────────────────────────────────────────────────────
```

### 9.2 Domain Accuracy Test for Churn Signal Agent

Run these 5 known-input / known-output pairs:

```
INPUT: recency_days=25, frequency_ratio=0.1, completion_decay=-0.25,
       genre_diversity_30d=1, sessions_last_7d=0, plan_type=Monthly
EXPECTED SEGMENT: Content-Disengaged
EXPECTED TIER: CRITICAL

INPUT: recency_days=8, frequency_ratio=0.3, sessions_last_30d=20,
       sessions_last_7d=2, plan_type=Annual
EXPECTED SEGMENT: Habitual-Declining
EXPECTED TIER: HIGH

INPUT: plan_type=Trial_7day, sessions_last_30d=2, sessions_last_7d=1
EXPECTED SEGMENT: Trial-Expiring
EXPECTED TIER: CRITICAL

INPUT: recency_days=2, frequency_ratio=0.9, completion_rate_7d=0.72,
       genre_diversity_30d=5, plan_type=Annual
EXPECTED SEGMENT: Low-Risk
EXPECTED TIER: LOW

INPUT: titles_completed_30d=3, sessions_last_7d=0, recency_days=7
EXPECTED SEGMENT: Content-Finished
EXPECTED TIER: HIGH
```

### 9.3 Routing Accuracy Test for Orchestrator

Run these 10 questions. Expected categories shown.

```
"Which subscribers are about to churn?" -> A
"Why are JP subscribers disengaging?" -> B
"How many Content-Disengaged subscribers do we have?" -> C
"What should we do about Trial-Expiring subscribers in MY?" -> D
"Is overall churn risk improving this month?" -> E
"Alert me if any market exceeds 10% CRITICAL risk." -> F
"Break down risk by market and tell me the interventions." -> C + D (multi)
"Why did churn risk spike in KR last week?" -> B
"Give me the top 5 at-risk subscribers in SG." -> A
"Generate an intervention plan for all HIGH risk subscribers." -> D
```

---

## SECTION 10 — TECH STACK

| Layer | Tool | Version / Notes |
|---|---|---|
| Language | Python | 3.12 (Microsoft Store on this machine) |
| Database | DuckDB | 1.5.0 — import verified |
| AI — Heavy reasoning | Claude Sonnet 4.6 | `claude-sonnet-4-6` |
| AI — Fast/cheap tasks | Claude Haiku 4.5 | `claude-haiku-4-5-20251001` |
| Terminal UI | Rich | `from rich.console import Console` |
| API Client | Anthropic SDK | `import anthropic` |
| Data frames | pandas | for DuckDB `.df()` result handling |

---

## SECTION 11 — ENVIRONMENT & PATH RULES

```
OS: Windows 11 | Shell: bash (git bash)

ALWAYS USE:
  Claude tools (Read/Write/Glob): /c/Users/pkashyap/.gemini/antigravity/scratch/project2/...
  Python file I/O (duckdb.connect, open): r"C:\Users\pkashyap\.gemini\antigravity\scratch\project2\data\wbd_apac_churn.db"

NEVER MIX THESE — Python on Windows mangles UNIX paths.

DB_PATH constant (use in every agent file):
  DB_PATH = r"C:\Users\pkashyap\.gemini\antigravity\scratch\project2\data\wbd_apac_churn.db"
```

---

## SECTION 12 — KNOWN ERRORS TO PREVENT

| Error | Prevention |
|---|---|
| Python crashes on UNIX path (/c/Users/...) | Always use Windows raw string r"C:\Users\..." in Python |
| fpdf2 unicode crash | Sanitise all strings before PDF output (see ERROR 001 in CLAUDE.md) |
| DuckDB NotFound if db not generated first | Always run generate_data.py before any agent |
| LLM generates markdown in SQL output | Strip ``` fences before executing SQL |
| Agent returns interpretation in Data Agent | Enforce in system prompt: "No interpretation. Data only." |
| Quality Critic scores all outputs 9/10 | Test with deliberately vague output — if it passes, Critic prompt is broken |
| Frequency_ratio = None if sessions_last_30d = 0 | Guard: if sessions_last_30d == 0: frequency_ratio = 0.0 |

---

## SECTION 13 — PROGRESS LOG

| Date | Update |
|---|---|
| June 2026 | Project scoped. Skill document created. All 6 question categories confirmed. 5-agent roster locked (Segmentation merged into Churn Signal). Ready to build Phase 0. |

---

## SECTION 14 — NEXT STEP

Run `python data/generate_data.py` to generate wbd_apac_churn.db.
Verify row counts match Section 3.3 targets before proceeding to Phase 1.

---

*END OF SKILL DOCUMENT*
*This file is the single source of truth for Project 2.*
*Any AI agent reading this file has everything needed to build the full system.*
