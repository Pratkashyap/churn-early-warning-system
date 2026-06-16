"""
Quality Critic Agent — Project 2: Churn Early Warning System
Role: Scores every agent output 0-10 before delivery to the user.
      Enhances or rewrites outputs that fall below threshold.
Model: Claude Haiku (fast + cheap — scoring is mechanical not deep reasoning)
"""

import anthropic
import time

SYSTEM_PROMPT = """You are the Quality Critic in a multi-agent churn early warning system for Max/HBO Max APAC.

YOUR ROLE: Score every agent output before it reaches the user.
           Enhance or rewrite if the score is too low.

SCORING DIMENSIONS (0-10 each, average = final score):

1. SPECIFICITY (0-10)
   0  = vague generalities, no numbers
   5  = some numbers but missing key specifics
   10 = every claim backed by a specific number or named segment

2. ACTIONABILITY (0-10)
   0  = describes the problem, no path forward
   5  = suggests direction but not specific enough to act on
   10 = tells the reader exactly what to do, by when, for whom

3. ACCURACY (0-10)
   0  = claims contradict the data provided
   5  = claims are plausible but unverified
   10 = every claim traceable to the evidence provided in the output

4. COMPLETENESS (0-10)
   0  = misses the core question being asked
   5  = answers the question but misses important nuance
   10 = answers the question fully, covers edge cases, flags caveats

5. TONE (0-10)
   0  = alarmist or too passive for a business context
   5  = professional but generic
   10 = confident, direct, business-ready — suitable for a VP to read

SCORING THRESHOLDS:
  >= 8.0 : APPROVED — deliver to user as-is
  6.0-7.9: ENHANCED — rewrite the weakest dimension, re-score once
  < 6.0  : REWRITE  — full rewrite required, re-score once
           (Do NOT re-score more than once. If still < 6 after rewrite, deliver with caveat.)

COMMON FAILURES TO WATCH FOR:
  - Output gives percentages without stating the total (e.g. "30% are at risk" — 30% of what?)
  - Intervention recommendations don't name a specific segment (too generic)
  - Root cause explanation is a list of possibilities without ranking
  - Missing urgency signal — doesn't tell the reader what to do TODAY vs. next week
  - Market mention without market-specific numbers

YOUR OUTPUT FORMAT (always exactly this):

CRITIC SCORE: [X.X / 10]
BREAKDOWN: Specificity [X] | Actionability [X] | Accuracy [X] | Completeness [X] | Tone [X]
VERDICT: [APPROVED / ENHANCED / REWRITE]

[If ENHANCED or REWRITE only:]
ENHANCED OUTPUT:
[The improved text here — complete, not just the changed section]
"""


def run(output_to_score: str, original_question: str = "") -> dict:
    """
    Input:
        output_to_score:  the text to evaluate
        original_question: the question it was answering (for completeness check)

    Output: {
        "score":          float (0-10)
        "verdict":        str  ("APPROVED" / "ENHANCED" / "REWRITE")
        "breakdown":      str  ("Specificity X | ...")
        "final_output":   str  (original if APPROVED, enhanced version if not)
        "was_enhanced":   bool
        "latency_ms":     int
        "error":          None or str
    }
    """
    start = time.time()
    client = anthropic.Anthropic()

    user_message = f"""Original question: {original_question if original_question else '(not provided)'}

Output to score:
{output_to_score}

Score this output and provide your verdict."""

    try:
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}]
        )
        critic_text = response.content[0].text.strip()

        # Parse score and verdict
        score = _parse_score(critic_text)
        verdict = _parse_verdict(critic_text)
        breakdown = _parse_breakdown(critic_text)

        # Extract enhanced output if present
        final_output = output_to_score
        was_enhanced = False
        if verdict in ("ENHANCED", "REWRITE") and "ENHANCED OUTPUT:" in critic_text:
            enhanced_part = critic_text.split("ENHANCED OUTPUT:", 1)[1].strip()
            if enhanced_part:
                final_output = enhanced_part
                was_enhanced = True

        return {
            "score":        score,
            "verdict":      verdict,
            "breakdown":    breakdown,
            "critic_text":  critic_text,
            "final_output": final_output,
            "was_enhanced": was_enhanced,
            "latency_ms":   int((time.time() - start) * 1000),
            "error":        None
        }

    except Exception as e:
        return {
            "score":        None,
            "verdict":      "ERROR",
            "breakdown":    "",
            "critic_text":  "",
            "final_output": output_to_score,
            "was_enhanced": False,
            "latency_ms":   int((time.time() - start) * 1000),
            "error":        str(e)
        }


def _parse_score(text: str) -> float:
    """Extract numeric score from 'CRITIC SCORE: X.X / 10' line."""
    for line in text.split("\n"):
        if "CRITIC SCORE" in line.upper():
            parts = line.replace("CRITIC SCORE:", "").replace("/10", "").strip()
            try:
                return float(parts.split()[0])
            except (ValueError, IndexError):
                pass
    return 0.0


def _parse_verdict(text: str) -> str:
    """Extract APPROVED / ENHANCED / REWRITE from VERDICT line."""
    for line in text.split("\n"):
        if line.strip().startswith("VERDICT:"):
            verdict = line.replace("VERDICT:", "").strip().upper()
            if "APPROVED" in verdict:
                return "APPROVED"
            if "REWRITE" in verdict:
                return "REWRITE"
            if "ENHANCED" in verdict:
                return "ENHANCED"
    return "UNKNOWN"


def _parse_breakdown(text: str) -> str:
    """Extract the BREAKDOWN line."""
    for line in text.split("\n"):
        if line.strip().startswith("BREAKDOWN:"):
            return line.replace("BREAKDOWN:", "").strip()
    return ""


def quality_badge(score: float, verdict: str) -> str:
    """Returns a Rich-formatted badge string for terminal display."""
    if verdict == "APPROVED":
        return f"[bold green]APPROVED {score:.1f}/10[/bold green]"
    elif verdict == "ENHANCED":
        return f"[bold yellow]ENHANCED {score:.1f}/10[/bold yellow]"
    elif verdict == "REWRITE":
        return f"[bold red]REWRITE {score:.1f}/10[/bold red]"
    else:
        return f"[dim]? {score}/10[/dim]"


if __name__ == "__main__":
    from rich.console import Console

    console = Console()
    console.print("[bold cyan]Testing Quality Critic...[/bold cyan]\n")

    # Test 1 — vague output (should score low)
    vague = """There are some subscribers at risk. Some of them might cancel soon.
    We should probably do something about it. Content engagement has been declining."""

    # Test 2 — specific output (should score high)
    specific = """RISK SUMMARY:
  Total at-risk (HIGH + CRITICAL): 3,247 subscribers (16.2% of active base)
  CRITICAL: 1,043 | HIGH: 2,204 | MEDIUM: 4,100 (for context)

DOMINANT SIGNALS:
  1. Frequency decay (frequency_ratio < 0.5): affects 78% of CRITICAL subs — top signal
  2. High recency (recency_days > 21): 891 CRITICAL subscribers not watched in 3+ weeks
  3. Trial-Expiring: 412 Trial_7day subscribers with < 3 sessions, expiry within 5 days

SEGMENT BREAKDOWN:
  Content-Disengaged: 1,124 subscribers (34.6% of at-risk)
  Habitual-Declining: 891 (27.4%)
  Trial-Expiring: 503 (15.5%)
  Price-Sensitive: 487 (15.0%)
  Content-Finished: 242 (7.5%)

ROOT CAUSE:
  The primary driver is frequency collapse — active subscribers who had strong
  weekly habits have sharply reduced sessions in the last 7 days, suggesting
  no compelling content hook to bring them back after their last completed title.

CONFIDENCE: 87%"""

    for label, output in [("VAGUE OUTPUT", vague), ("SPECIFIC OUTPUT", specific)]:
        console.print(f"\n[bold]Testing: {label}[/bold]")
        result = run(output, "What is our current churn risk?")
        badge = quality_badge(result["score"] or 0, result["verdict"])
        console.print(f"  Result: {badge}")
        console.print(f"  Breakdown: {result['breakdown']}")
        console.print(f"  Latency: {result['latency_ms']}ms")
        if result["was_enhanced"]:
            console.print(f"  [yellow]Output was enhanced by critic[/yellow]")
