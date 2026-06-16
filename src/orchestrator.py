"""
Orchestrator Agent — Project 2: Churn Early Warning System
Role: Receives user questions, classifies into category A-F,
      routes to the correct specialist agents, synthesises final answer.
      The ONLY agent the user interacts with directly.
Model: Claude Sonnet 4.6 (routing + synthesis requires full reasoning)
"""

import anthropic
import time
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_agent
import churn_signal_agent
import intervention_agent
import quality_critic

SYSTEM_PROMPT = """You are the Orchestrator in a multi-agent churn early warning system for APAC Streaming.

YOUR ROLE: Receive natural language questions about subscriber churn risk.
           Classify into the correct category. Route to specialist agents.
           Synthesise outputs into a single structured answer.

QUESTION CATEGORIES:
  A — Risk Detection:    "who is at risk", "how many at-risk", "risk by market/plan"
  B — Root Cause:        "why are they leaving", "what signals", "what content gap"
  C — Segmentation:      "break down by segment", "what type of churner", "profile"
  D — Intervention:      "what should we do", "intervention plan", "recommendation"
  E — Trend & Health:    "is churn risk improving", "trend", "week over week"
  F — Alerts:            "alert", "flag", "daily summary", "exceeded threshold"

ROUTING RULES:
  A  -> Data Agent (risk counts) + Churn Signal Agent (interpret)
  B  -> Data Agent (signals) + Churn Signal Agent (root cause)
  C  -> Data Agent (segments) + Churn Signal Agent (profiling)
  D  -> Data Agent + Churn Signal Agent + Intervention Recommender
  E  -> Data Agent (trend) + Churn Signal Agent (trend interpretation)
  F  -> Data Agent (threshold check) + Orchestrator formats alert directly

SYNTHESIS RULES FOR FINAL ANSWER:
  Structure every answer as:
    SUMMARY: [1-2 sentence headline finding]
    RISK SNAPSHOT: [key numbers — always include total at-risk count]
    KEY FINDINGS: [2-4 bullet points of specific evidence]
    ACTION REQUIRED: [specific next step with owner and timeline]

  Rules:
  - Always quote specific numbers from the Data Agent (never estimate)
  - Lead with the most urgent finding
  - If multiple segments are involved, rank by volume x severity
  - Maximum 400 words in final answer unless user asks for detailed plan
  - For alerts (Category F): lead with ALERT: in bold
  - Always end with: "Quality score: [X.X/10] — [APPROVED/ENHANCED]"

WHAT YOU DO NOT DO:
  - Never query the database directly (route to Data Agent)
  - Never interpret churn signals yourself (route to Churn Signal Agent)
  - Never recommend interventions yourself (route to Intervention Recommender)
  - Never skip the Quality Critic before delivering to user

YOUR TASK IN THIS STEP: Given a question, output ONLY the category classification
and the exact SQL question(s) to send to the Data Agent. Format:
  CATEGORY: [A/B/C/D/E/F]
  NEEDS_INTERVENTION: [YES/NO]
  DATA_QUERY_1: [specific question for Data Agent to convert to SQL]
  DATA_QUERY_2: [optional second query if needed]
"""

SYNTHESIS_PROMPT = """You are the Orchestrator synthesising a final answer for a user of the APAC Streaming churn early warning system.

You have received the outputs from specialist agents. Combine them into a single clear, structured answer.

STRUCTURE (always):
  SUMMARY: [1-2 sentence headline finding — most important thing to know]

  RISK SNAPSHOT:
    [Key number 1]
    [Key number 2]
    [Key number 3]

  KEY FINDINGS:
    - [Specific finding with numbers]
    - [Specific finding with numbers]
    - [Specific finding with numbers]

  ACTION REQUIRED:
    [Specific action | Owner | Timeline]
    [Second action if applicable]

RULES:
  - Use exact numbers from the data — never round or estimate
  - Lead with CRITICAL risk if any exists
  - For Category D questions: include at least 2 ranked interventions
  - For Category F alerts: start SUMMARY with "ALERT:"
  - Keep under 400 words unless user asked for full plan
"""


def classify_and_route(question: str) -> dict:
    """Step 1: Classify question and determine routing."""
    client = anthropic.Anthropic()

    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=256,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"Classify and route this question:\n\n{question}"}]
    )

    text = response.content[0].text.strip()
    routing = _parse_routing(text)
    routing["raw"] = text
    return routing


def _parse_routing(text: str) -> dict:
    """Parse the orchestrator's routing output."""
    routing = {
        "category": "A",
        "needs_intervention": False,
        "data_queries": []
    }

    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("CATEGORY:"):
            routing["category"] = line.replace("CATEGORY:", "").strip().upper()[:1]
        elif line.startswith("NEEDS_INTERVENTION:"):
            val = line.replace("NEEDS_INTERVENTION:", "").strip().upper()
            routing["needs_intervention"] = val == "YES"
        elif line.startswith("DATA_QUERY_1:"):
            q = line.replace("DATA_QUERY_1:", "").strip()
            if q:
                routing["data_queries"].append(q)
        elif line.startswith("DATA_QUERY_2:"):
            q = line.replace("DATA_QUERY_2:", "").strip()
            if q:
                routing["data_queries"].append(q)

    # Fallback if parsing failed
    if not routing["data_queries"]:
        routing["data_queries"] = [
            "SELECT risk_tier, churn_segment, COUNT(*) as count, "
            "ROUND(AVG(churn_risk_score),4) as avg_score, market "
            "FROM churn_risk_scores "
            "WHERE risk_tier IN ('CRITICAL','HIGH') "
            "GROUP BY risk_tier, churn_segment, market "
            "ORDER BY count DESC LIMIT 30"
        ]

    return routing


def synthesise(question: str, routing: dict, data_results: list,
               signal_analysis: str, intervention_plan: str = None) -> str:
    """Step 3: Synthesise all agent outputs into final answer."""
    client = anthropic.Anthropic()

    context_parts = [
        f"Original question: {question}",
        f"Category: {routing['category']}",
        "",
        "DATA FROM DATABASE:",
    ]

    for i, result in enumerate(data_results):
        if result.get("error"):
            context_parts.append(f"  Query {i+1} error: {result['error']}")
        else:
            context_parts.append(f"  Query {i+1}: {result['row_count']} rows")
            if result["data"]:
                for row in result["data"][:10]:
                    context_parts.append(f"    {row}")

    context_parts.extend([
        "",
        "CHURN SIGNAL ANALYSIS:",
        signal_analysis or "(not available)",
    ])

    if intervention_plan:
        context_parts.extend([
            "",
            "INTERVENTION RECOMMENDATIONS:",
            intervention_plan,
        ])

    user_message = "\n".join(context_parts) + "\n\nSynthesise a final structured answer for the user."

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=800,
        system=SYNTHESIS_PROMPT,
        messages=[{"role": "user", "content": user_message}]
    )

    return response.content[0].text.strip()


def run(question: str, verbose: bool = False, on_status=None) -> dict:
    """
    Full pipeline: question -> routing -> data -> signals -> [intervention] -> critic -> answer

    on_status: optional callable(agent_name: str, event: str, detail: str = "")
               called with event="start" before each agent and "done" after.
               Used by dashboard_app.py for live pipeline display.

    Output: {
        "answer":        str — final user-facing answer
        "category":      str — A/B/C/D/E/F
        "critic_score":  float
        "critic_verdict": str
        "total_latency_ms": int
        "pipeline_log":  list of step timings
        "error":         None or str
    }
    """
    total_start = time.time()
    pipeline_log = []

    def log(step, ms):
        pipeline_log.append({"step": step, "latency_ms": ms})
        if verbose:
            print(f"  [{step}] {ms}ms")

    def notify(agent, event, detail=""):
        if on_status:
            try:
                on_status(agent, event, detail)
            except Exception:
                pass

    try:
        # ── Step 1: Classify and route ──────────────────────────────────────────
        notify("orchestrator", "start", "Classifying question")
        t = time.time()
        routing = classify_and_route(question)
        log("orchestrator_routing", int((time.time() - t) * 1000))
        notify("orchestrator", "done")

        if verbose:
            print(f"  Category: {routing['category']} | "
                  f"Intervention: {routing['needs_intervention']} | "
                  f"Queries: {len(routing['data_queries'])}")

        # ── Step 2: Data Agent ──────────────────────────────────────────────────
        data_results = []
        for i, dq in enumerate(routing["data_queries"]):
            notify("data_agent", "start", f"Query {i+1}")
            t = time.time()
            result = data_agent.run(dq)
            log(f"data_agent_query_{i+1}", int((time.time() - t) * 1000))
            notify("data_agent", "done")
            data_results.append(result)

        combined_data = data_results[0] if data_results else {"data": [], "row_count": 0, "columns": [], "error": None}

        # ── Step 3: Churn Signal Agent ──────────────────────────────────────────
        notify("churn_signal_agent", "start")
        t = time.time()
        signal_result = churn_signal_agent.run(question, combined_data)
        log("churn_signal_agent", int((time.time() - t) * 1000))
        notify("churn_signal_agent", "done")

        signal_analysis = signal_result.get("analysis", "")

        # ── Step 4: Intervention Recommender (Category D or when requested) ─────
        intervention_plan = None
        if routing["needs_intervention"] or routing["category"] == "D":
            notify("intervention_agent", "start")
            t = time.time()
            intervention_result = intervention_agent.run(
                question, signal_analysis, combined_data
            )
            log("intervention_agent", int((time.time() - t) * 1000))
            notify("intervention_agent", "done")
            intervention_plan = intervention_result.get("recommendations", "")

        # ── Step 5: Synthesise ──────────────────────────────────────────────────
        notify("orchestrator", "start", "Synthesising answer")
        t = time.time()
        raw_answer = synthesise(question, routing, data_results,
                                signal_analysis, intervention_plan)
        log("orchestrator_synthesis", int((time.time() - t) * 1000))
        notify("orchestrator", "done")

        # ── Step 6: Quality Critic ──────────────────────────────────────────────
        notify("quality_critic", "start")
        t = time.time()
        critic_result = quality_critic.run(raw_answer, question)
        log("quality_critic", int((time.time() - t) * 1000))
        notify("quality_critic", "done")

        final_answer = critic_result["final_output"]
        badge = f"\n\n---\nQuality score: {critic_result['score']:.1f}/10 | {critic_result['verdict']}"
        final_answer += badge

        total_ms = int((time.time() - total_start) * 1000)

        return {
            "answer":           final_answer,
            "category":         routing["category"],
            "critic_score":     critic_result["score"],
            "critic_verdict":   critic_result["verdict"],
            "total_latency_ms": total_ms,
            "pipeline_log":     pipeline_log,
            "error":            None
        }

    except Exception as e:
        return {
            "answer":           f"System error: {str(e)}",
            "category":         "?",
            "critic_score":     None,
            "critic_verdict":   "ERROR",
            "total_latency_ms": int((time.time() - total_start) * 1000),
            "pipeline_log":     pipeline_log,
            "error":            str(e)
        }
