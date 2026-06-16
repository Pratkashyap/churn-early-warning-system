"""
Project 2 — Churn Early Warning System
Main Entry Point — Interactive terminal interface with Rich UI

Usage:
  python src/main.py                    # Interactive mode
  python src/main.py --test             # Run all 5 test cases
  python src/main.py --question "..."   # Single question mode

Prerequisite: python data/generate_data.py must be run first.
"""

import sys
import os
import time
import argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.rule import Rule
from rich import box
import orchestrator
import quality_critic

console = Console()

BANNER = """
WBD APAC — Churn Early Warning System
Max / HBO Max | Project 2 | Powered by Claude
"""

TEST_CASES = [
    {
        "id": "TEST 1 (Category A — Risk Detection)",
        "q": "Which subscribers are at critical churn risk this week?"
    },
    {
        "id": "TEST 2 (Category B — Root Cause)",
        "q": "Why are IN subscribers churning at a higher rate than AU?"
    },
    {
        "id": "TEST 3 (Category C+D — Segmentation + Intervention)",
        "q": "Break down at-risk subscribers by segment and tell me what to do."
    },
    {
        "id": "TEST 4 (Category E — Trend)",
        "q": "Is our overall churn risk improving or worsening compared to last month?"
    },
    {
        "id": "TEST 5 (Category F — Alert)",
        "q": "Flag any market where CRITICAL risk subscribers exceeded 8% of active subscribers."
    },
]

EXAMPLE_QUESTIONS = [
    "Which subscribers are at critical churn risk this week?",
    "Why are Trial subscribers not converting in MY?",
    "Break down at-risk subscribers by segment and give me an intervention plan.",
    "Is churn risk improving week over week?",
    "How many Content-Disengaged subscribers do we have by market?",
    "Alert me if any market has more than 10% CRITICAL risk subscribers.",
]


def print_banner():
    console.print(Panel(BANNER.strip(), style="bold blue", box=box.DOUBLE))
    console.print()


def print_pipeline_log(pipeline_log: list):
    table = Table("Step", "Latency", show_header=True, box=box.SIMPLE,
                  style="dim", header_style="dim")
    for step in pipeline_log:
        table.add_row(step["step"], f"{step['latency_ms']}ms")
    console.print(table)


def run_question(question: str, show_log: bool = True) -> dict:
    """Run a single question through the full pipeline with Rich output."""
    console.print(f"\n[bold cyan]Question:[/bold cyan] {question}")
    console.print(Rule(style="dim"))

    with console.status("[bold green]Processing through agent pipeline...[/bold green]"):
        result = orchestrator.run(question, verbose=False)

    # Answer panel
    verdict = result.get("critic_verdict", "?")
    score = result.get("critic_score") or 0

    if verdict == "APPROVED":
        panel_style = "green"
    elif verdict == "ENHANCED":
        panel_style = "yellow"
    else:
        panel_style = "red"

    console.print()
    console.print(Panel(
        result["answer"],
        title=f"[bold]Answer — Category {result['category']}[/bold]",
        border_style=panel_style
    ))

    # Pipeline metrics
    if show_log and result.get("pipeline_log"):
        console.print()
        console.print("[dim]Pipeline breakdown:[/dim]")
        print_pipeline_log(result["pipeline_log"])

    console.print(f"\n[dim]Total latency: {result['total_latency_ms']}ms | "
                  f"Quality: {score:.1f}/10 | {verdict}[/dim]")

    if result.get("error"):
        console.print(f"\n[red]Error: {result['error']}[/red]")

    return result


def run_tests():
    """Run all 5 official test cases."""
    print_banner()
    console.print("[bold]Running all 5 test cases...[/bold]")
    console.print()

    results = []
    for tc in TEST_CASES:
        console.print(Rule(f"[bold blue]{tc['id']}[/bold blue]"))
        result = run_question(tc["q"], show_log=True)
        results.append({
            "test": tc["id"],
            "score": result.get("critic_score"),
            "verdict": result.get("critic_verdict"),
            "latency_ms": result.get("total_latency_ms"),
            "error": result.get("error")
        })
        console.print()

    # Summary table
    console.print(Rule("[bold]Test Results Summary[/bold]"))
    table = Table("Test", "Score", "Verdict", "Latency", "Status",
                  show_header=True, box=box.SIMPLE_HEAVY)

    all_passed = True
    for r in results:
        score = r["score"] or 0
        score_str = f"{score:.1f}" if r["score"] is not None else "?"
        latency_str = f"{r['latency_ms']}ms" if r["latency_ms"] else "?"
        status = "[green]PASS[/green]" if score >= 7.0 and not r["error"] else "[red]FAIL[/red]"
        if score < 7.0 or r["error"]:
            all_passed = False
        table.add_row(r["test"][:40], score_str, r["verdict"] or "?", latency_str, status)

    console.print(table)
    if all_passed:
        console.print("\n[bold green]All tests passed.[/bold green]")
    else:
        console.print("\n[bold yellow]Some tests need review — check scores above.[/bold yellow]")


def interactive_mode():
    """Interactive REPL."""
    print_banner()

    console.print("[bold]Example questions:[/bold]")
    for i, q in enumerate(EXAMPLE_QUESTIONS, 1):
        console.print(f"  {i}. {q}")

    console.print("\n[dim]Type a question, a number (1-6) to use an example, "
                  "or 'quit' to exit.[/dim]\n")

    while True:
        try:
            user_input = console.input("[bold cyan]> [/bold cyan]").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Goodbye.[/dim]")
            break

        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "q"):
            console.print("[dim]Goodbye.[/dim]")
            break

        # Shortcut: number selects example
        if user_input.isdigit() and 1 <= int(user_input) <= len(EXAMPLE_QUESTIONS):
            question = EXAMPLE_QUESTIONS[int(user_input) - 1]
            console.print(f"[dim]Using example: {question}[/dim]")
        else:
            question = user_input

        run_question(question)
        console.print()


def main():
    parser = argparse.ArgumentParser(description="Churn Early Warning System — Project 2")
    parser.add_argument("--test",     action="store_true", help="Run all 5 test cases")
    parser.add_argument("--question", type=str,            help="Run a single question")
    args = parser.parse_args()

    if args.test:
        run_tests()
    elif args.question:
        print_banner()
        run_question(args.question)
    else:
        interactive_mode()


if __name__ == "__main__":
    main()
