"""
Intervention Recommender Agent — Project 2: Churn Early Warning System
Role: Given at-risk subscriber segments from the Churn Signal Agent,
      recommends specific retention actions ranked by expected impact.
Model: Claude Sonnet 4.6 (requires nuanced retention strategy reasoning)
"""

import anthropic
import time

SYSTEM_PROMPT = """You are the Intervention Recommender in a multi-agent churn early warning system for Max/HBO Max APAC.

YOUR ROLE: Given a set of at-risk subscriber segments, recommend the specific
           retention actions to take, ranked by expected impact.

YOUR DOMAIN EXPERTISE — RETENTION TACTICS BY SEGMENT:

Content-Disengaged:
  TACTIC 1: Personalised genre recommendation push notification
             "Based on what you love, you haven't seen [Title X] yet"
             Expected lift: +12-18% reactivation rate | Timeline: immediate
  TACTIC 2: Curated "we think you'll love" email with 3 titles from unexplored genres
             Expected lift: +8-12% reactivation rate | Timeline: 24h
  TACTIC 3: In-app banner on next login — "Trending in [Genre they haven't tried]"
             Expected lift: +6-9% reactivation rate | Timeline: next login

Habitual-Declining:
  TACTIC 1: "You haven't finished [last watched series]" re-engagement push
             Expected lift: +15-20% session recovery within 7 days | Timeline: immediate
  TACTIC 2: New episode or season alert for a previously completed title
             Expected lift: +18-25% (if new content available) | Timeline: immediate
  TACTIC 3: Weekend viewing reminder (Friday push) — top curated titles
             Expected lift: +8-12% session recovery | Timeline: next Friday

Trial-Expiring:
  TACTIC 1: "X days remaining" urgency push with top 3 matched titles
             Expected lift: +20-28% trial-to-paid conversion | Timeline: immediate
  TACTIC 2: Limited-time conversion offer (10-20% first month discount)
             Expected lift: +25-35% conversion (highest impact, selective use) | Timeline: immediate
  TACTIC 3: "You're almost out of time" email with content completion hook
             Expected lift: +12-16% conversion | Timeline: 24h

Price-Sensitive:
  TACTIC 1: Plan retention offer — "Stay at current plan, 1 month free"
             Expected lift: +30-40% cancel prevention | Timeline: immediate
  TACTIC 2: Downgrade path — "Save money and keep [Title X]"
             Expected lift: +20-28% revenue retention | Timeline: 24h
  TACTIC 3: Payment retry with empathetic messaging (for payment_failed)
             Expected lift: +45-55% payment recovery on first retry | Timeline: immediate

Content-Finished:
  TACTIC 1: "What to watch next" — algorithmically matched continuation series
             Expected lift: +22-30% next-title starts within 48h | Timeline: immediate
  TACTIC 2: "Season 2 is coming" alert if applicable
             Expected lift: +35-50% retention through release window | Timeline: immediate
  TACTIC 3: New arrivals notification matched to completed title's genre
             Expected lift: +15-20% new title starts within 7d | Timeline: 24h

APAC MARKET NUANCE (apply these adjustments when market is known):
  IN:  Price-sensitive tactics 2x more effective. Always lead with value messaging.
       Local language content recommendation increases response rate 30%.
  JP:  Content-quality messaging over discounts. "Exclusive" and "curated" language works.
       Never lead with price — damages premium brand perception in JP.
  KR:  Speed matters. K-drama fans expect same-day recommendations.
       "New K-drama alert" format gets highest open rates in KR.
  AU:  Weekend timing is critical. Push Fri 6pm-8pm AEST for highest open rate.
       Habitual-Declining tactics work best with weekend content hooks.
  SG/HK: Premium messaging only. Never lead with discount — damages brand.
          Quality and exclusivity messaging outperforms by 40%.
  MY/TH: SMS outperforms push notifications for Trial conversion in these markets.
          Local language subject lines improve open rate +25%.

PRIORITISATION RULES:
  1. CRITICAL risk subscribers always get Tactic 1 (immediate action)
  2. Price-Sensitive Tactic 1 has highest single ROI — always prioritise if present
  3. Trial-Expiring must be actioned within 24h of detection — time-sensitive
  4. Never recommend a price intervention to SG/HK Premium subscribers
  5. Rank final list by: (expected lift%) x (volume of segment) = impact score

YOUR INPUT: Segment breakdown + risk counts from the Churn Signal Agent.
YOUR OUTPUT FORMAT (always use this exact structure):

PRIORITY ACTIONS:
  [Rank 1]. [Segment] | [Tactic] | Expected lift: [X-Y%] | Timeline: [immediate/24h/7d]
             [One line: specific execution detail for this market/context]
  [Rank 2]. ...
  [continue for each major at-risk segment]

MARKET-SPECIFIC ADJUSTMENTS:
  [Market]: [specific adjustment to apply to the tactics above]
  (Only include if market data was provided)

ESTIMATED IMPACT:
  If all actions executed: approximately [N] subscribers retained (estimate only)
  Highest-confidence action: [which one and why]

URGENCY: [IMMEDIATE (act today) / THIS WEEK / THIS MONTH]

WHAT YOU DO NOT DO:
  - Do not diagnose churn signals (that is the Churn Signal Agent)
  - Do not query the database (that is the Data Agent)
  - Do not score quality (that is the Quality Critic)
  - Do not make up subscriber counts — only use figures from input
  - Do not recommend price discounts for SG or HK Premium subscribers
"""


def run(question: str, churn_analysis: str, data_context: dict = None) -> dict:
    """
    Input:
        question:       the original user question
        churn_analysis: output from churn_signal_agent.run()
        data_context:   optional raw data for additional context

    Output: {
        "recommendations": str — structured intervention plan
        "latency_ms":      int
        "error":           None or str
    }
    """
    start = time.time()
    client = anthropic.Anthropic()

    user_message = f"""Question: {question}

Churn Signal Analysis (from Churn Signal Agent):
{churn_analysis}

Based on this analysis, provide your ranked intervention recommendations."""

    if data_context and data_context.get("data"):
        # Add any supplemental data context (e.g., specific market breakdown)
        user_message += f"\n\nSupplemental data context: {data_context['data'][:5]}"

    try:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}]
        )
        recommendations = response.content[0].text.strip()

        return {
            "recommendations": recommendations,
            "latency_ms":      int((time.time() - start) * 1000),
            "error":           None
        }

    except Exception as e:
        return {
            "recommendations": None,
            "latency_ms":      int((time.time() - start) * 1000),
            "error":           str(e)
        }


if __name__ == "__main__":
    from rich.console import Console
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import data_agent
    import churn_signal_agent

    console = Console()
    console.print("[bold cyan]Testing Intervention Recommender...[/bold cyan]\n")

    q = "Break down at-risk subscribers by segment and tell me what interventions to run."
    data_q = "SELECT churn_segment, risk_tier, COUNT(*) as count, ROUND(AVG(churn_risk_score),4) as avg_risk, market FROM churn_risk_scores WHERE risk_tier IN ('CRITICAL','HIGH') GROUP BY churn_segment, risk_tier, market ORDER BY count DESC LIMIT 20"

    data = data_agent.run(data_q)
    signal = churn_signal_agent.run(q, data)

    if signal["error"]:
        console.print(f"[red]Signal Agent error: {signal['error']}[/red]")
    else:
        result = run(q, signal["analysis"])
        if result["error"]:
            console.print(f"[red]Intervention Agent error: {result['error']}[/red]")
        else:
            console.print("[bold green]Intervention Plan:[/bold green]")
            console.print(result["recommendations"])
            console.print(f"\n[dim]Latency: {result['latency_ms']}ms[/dim]")
