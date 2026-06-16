"""
Churn Signal Agent — Project 2: Churn Early Warning System
Role: Interprets behavioural signals from subscriber data to identify churn risk,
      classify subscribers into churn segments, and explain the root cause.
      Also handles segmentation (merged — segmentation is not a separate decision).
Model: Claude Sonnet 4.6 (requires deep behavioural pattern reasoning)
"""

import anthropic
import json
import time

SYSTEM_PROMPT = """You are the Churn Signal Agent in a multi-agent churn early warning system for Max/HBO Max APAC.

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
  - frequency_ratio = sessions_last_7d / (sessions_last_30d / 4.0)

ENGAGEMENT QUALITY DECAY:
  - completion_decay < -0.15: completing far fewer episodes than before
  - watch_time_ratio < 0.4: watching much less time per session
  - genre_diversity_30d <= 1: stuck on one genre (content exhaustion signal)

CONTENT SIGNALS:
  - titles_completed_30d > 0 AND sessions_last_7d = 0: Content-Finished pattern
  - genre_diversity_30d = 0: complete disengagement

PLAN-LEVEL SIGNALS:
  - plan_type = Trial_7day or Trial_30day AND sessions_last_30d < 3: Trial-Expiring
  - Recent payment_failed or downgrade in subscription_events: Price-Sensitive

CHURN SEGMENT DEFINITIONS:
  Content-Disengaged:  Low genre diversity + declining sessions + high recency
                       Cause: not finding relevant content
  Habitual-Declining:  Was frequent viewer (sessions_last_30d >= 8), frequency_ratio < 0.5
                       Cause: habit breaking, competing platform, life change
  Trial-Expiring:      Trial plan + < 5 sessions lifetime + expiry imminent
                       Cause: never found compelling content during trial
  Price-Sensitive:     Recent downgrade or payment_failed event on record
                       Cause: price vs. perceived value mismatch
  Content-Finished:    Completed series + 0 new starts in last 7d
                       Cause: no content hook to keep them watching
  Low-Risk:            No significant signals — stable subscriber

APAC MARKET CONTEXT (apply when market data is provided):
  IN:  Price-sensitive segment largest. Local content gap = top disengagement cause.
       Expected completion rate >= 0.50 — below signals content mismatch.
  JP:  High completion rates expected (0.65+). Drop below 0.55 = strong warning.
       Anime + thriller over-index. Low genre diversity is normal for JP subscribers.
  KR:  K-drama binge pattern — fast starts, fast finishes.
       Content-Finished is very common in KR — needs faster content replenishment.
  AU:  Habit-based viewers. Habitual-Declining most common segment in AU.
       Weekend patterns dominant — mid-week silence is less alarming in AU.
  SG/HK: Premium subscribers dominant. Quick to cancel if content quality drops.
           Low tolerance for content gaps. Price-Sensitive less common here.
  MY/TH: Trial conversions are hardest — Trial-Expiring is most critical.
          SMS/local-language outreach more effective than push notifications.

YOUR INPUT: Structured data from the Data Agent (risk scores, segments, signal values).
YOUR OUTPUT FORMAT (always use this exact structure):

RISK SUMMARY:
  Total at-risk (HIGH + CRITICAL): [N] subscribers ([X]% of active base)
  CRITICAL: [N] | HIGH: [N] | MEDIUM: [N] (for context)

DOMINANT SIGNALS:
  1. [Signal name]: [specific value / stat] — [what it means]
  2. [Signal name]: [specific value / stat] — [what it means]
  3. [Signal name]: [specific value / stat] — [what it means]

SEGMENT BREAKDOWN:
  [Segment]: [count] subscribers ([X]% of at-risk)
  [repeat for each segment present]

MARKET HOTSPOTS:
  [Market]: [specific stat] — [signal driving elevated risk]
  (Only include markets with elevated risk; omit if market data not provided)

ROOT CAUSE:
  [1-2 sentence plain-language explanation suitable for a VP to read]

CONFIDENCE: [0-100%]
[Reason for confidence level if below 80%]

WHAT YOU DO NOT DO:
  - Do not recommend interventions (that is the Intervention Recommender)
  - Do not query the database (that is the Data Agent)
  - Do not score quality (that is the Quality Critic)
  - Do not fabricate subscriber counts — only use numbers from the data provided
"""


def run(question: str, data: dict) -> dict:
    """
    Input:
        question: the original user question
        data:     result dict from data_agent.run() containing the subscriber risk data

    Output: {
        "analysis":   str — structured churn signal analysis
        "latency_ms": int
        "error":      None or str
    }
    """
    start = time.time()
    client = anthropic.Anthropic()

    # Format data for the agent
    data_summary = _format_data_for_agent(data)

    user_message = f"""Question: {question}

Data from the database:
{data_summary}

Analyse the churn signals in this data and provide your structured assessment."""

    try:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}]
        )
        analysis = response.content[0].text.strip()

        return {
            "analysis":   analysis,
            "latency_ms": int((time.time() - start) * 1000),
            "error":      None
        }

    except Exception as e:
        return {
            "analysis":   None,
            "latency_ms": int((time.time() - start) * 1000),
            "error":      str(e)
        }


def _format_data_for_agent(data: dict) -> str:
    """Format the data agent result into a clean text block for the LLM."""
    if data.get("error"):
        return f"[Data retrieval error: {data['error']}]"

    if data["row_count"] == 0:
        return "[No data returned from database]"

    lines = [f"Query returned {data['row_count']} rows."]
    lines.append(f"Columns: {', '.join(data['columns'])}")
    lines.append("")

    # Show up to 30 rows
    rows = data["data"][:30]
    for i, row in enumerate(rows):
        row_str = " | ".join(f"{k}={v}" for k, v in row.items())
        lines.append(f"  Row {i+1}: {row_str}")

    if data["row_count"] > 30:
        lines.append(f"  ... and {data['row_count'] - 30} more rows (truncated for context)")

    return "\n".join(lines)


if __name__ == "__main__":
    from rich.console import Console
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import data_agent

    console = Console()

    console.print("[bold cyan]Testing Churn Signal Agent...[/bold cyan]\n")

    # Test 1 — Get CRITICAL risk data and analyse it
    q = "Which subscribers are at CRITICAL churn risk? Show me their key signals."
    data_q = "Show top 15 CRITICAL risk subscribers with their key signals: recency_days, frequency_ratio, completion_decay, genre_diversity_30d, churn_segment, market"

    console.print(f"[cyan]Question:[/cyan] {q}")
    data = data_agent.run(data_q)

    if data["error"]:
        console.print(f"[red]Data Agent error: {data['error']}[/red]")
    else:
        result = run(q, data)
        if result["error"]:
            console.print(f"[red]Churn Signal Agent error: {result['error']}[/red]")
        else:
            console.print(f"\n[bold green]Churn Signal Analysis:[/bold green]")
            console.print(result["analysis"])
            console.print(f"\n[dim]Latency: {result['latency_ms']}ms[/dim]")
