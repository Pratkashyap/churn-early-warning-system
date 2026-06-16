"""
Data Agent — Project 2: Churn Early Warning System
Role: ONLY agent that touches the database.
      Converts natural language to SQL, runs it, returns clean data.
      No interpretation. No reasoning. Data only.
Model: Claude Haiku (fast + cheap for SQL generation)
"""

import duckdb
import anthropic
import json
import time

DB_PATH = r"C:\Users\pkashyap\.gemini\antigravity\scratch\project2\data\wbd_apac_churn.db"

SCHEMA_CONTEXT = """
You generate DuckDB SQL queries for a Max/HBO Max APAC subscriber churn analytics database.

TABLES & COLUMNS:

subscribers (subscriber_id, market, plan_type, subscriber_segment, signup_date,
             first_watch_date, last_watch_date, total_watch_sessions,
             total_watch_time_mins, is_churned, churn_date, days_on_platform)
  - market: AU, SG, HK, IN, JP, KR, TW, MY, TH, NZ
  - plan_type: Annual, Monthly, Trial_7day, Trial_30day
  - subscriber_segment: Premium, Standard, Trial
  - is_churned: BOOLEAN — TRUE means already cancelled
  - churn_date: date of cancellation (NULL if still active)

titles (title_id, title_name, genre, format, total_episodes, release_date,
        primary_market, strength)
  - genre: Drama, Thriller, Comedy, Action, Documentary, Fantasy, Reality, Animation, Crime, Sci-Fi
  - strength: 0.4-2.0 performance benchmark score

viewing_history (session_id, subscriber_id, title_id, genre, session_date,
                 watch_time_mins, completed, market, days_since_signup)

churn_risk_scores (subscriber_id, computed_date, recency_days, days_since_last_complete,
                   sessions_last_7d, sessions_last_30d, frequency_ratio,
                   completion_rate_30d, completion_rate_7d, completion_decay,
                   watch_time_30d_mins, watch_time_7d_mins, watch_time_ratio,
                   genre_diversity_30d, titles_started_30d, titles_completed_30d,
                   plan_type, market, days_on_platform,
                   churn_risk_score, risk_tier, churn_segment)
  - risk_tier: CRITICAL (>0.7), HIGH (0.5-0.7), MEDIUM (0.3-0.5), LOW (<0.3)
  - churn_segment: Content-Disengaged, Habitual-Declining, Trial-Expiring,
                   Price-Sensitive, Content-Finished, Low-Risk
  - frequency_ratio: sessions_last_7d / (sessions_last_30d/4) — < 0.5 = danger signal
  - completion_decay: completion_rate_7d - completion_rate_30d — negative = worsening

subscription_events (event_id, subscriber_id, event_date, event_type, plan_from, plan_to, market)
  - event_type: signup, renewal, upgrade, downgrade, cancel, payment_failed, pause, resume

RULES:
- Always use single quotes for string literals
- Date comparisons: use DATE 'YYYY-MM-DD' format
- Current date: 2026-06-14
- Default time window if unspecified: last 30 days (>= DATE '2026-05-15')
- Always ROUND floats to 4 decimal places
- For market comparisons, always GROUP BY market
- Return max 50 rows unless asked for more
- If the question is ambiguous, choose the most useful interpretation
- Return ONLY the SQL query, no explanation, no markdown
"""

SYSTEM_PROMPT = f"""You are the Data Agent in a multi-agent churn early warning system for Max/HBO Max APAC.

YOUR ROLE: Convert natural language questions into DuckDB SQL queries. Return data only. Never interpret or explain results.

YOUR EXPERTISE: Deep knowledge of the subscriber churn database schema. You write precise, efficient SQL for cohort analysis, time-window comparisons, and risk segmentation queries.

{SCHEMA_CONTEXT}

YOUR OUTPUT: Return ONLY a valid DuckDB SQL query. Nothing else. No markdown fences. No explanation."""


def run(question: str, context: dict = None) -> dict:
    """
    Input:  Natural language question about churn risk.
    Output: {
        "sql":       the SQL that was run,
        "data":      list of row dicts,
        "columns":   list of column names,
        "row_count": int,
        "latency_ms": int,
        "error":     None or error string
    }
    """
    start = time.time()
    client = anthropic.Anthropic()

    user_message = question
    if context:
        user_message = f"Context: {json.dumps(context)}\n\nQuestion: {question}"

    # Step 1 — Generate SQL via Haiku
    try:
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}]
        )
        sql = response.content[0].text.strip()

        # Strip markdown fences if model adds them
        if sql.startswith("```"):
            sql = sql.split("\n", 1)[1].rsplit("```", 1)[0].strip()

    except Exception as e:
        return _error_result(str(e), time.time() - start)

    # Step 2 — Execute against DuckDB
    try:
        conn = duckdb.connect(DB_PATH, read_only=True)
        result = conn.execute(sql).df()
        conn.close()

        return {
            "sql":       sql,
            "data":      result.to_dict(orient="records"),
            "columns":   list(result.columns),
            "row_count": len(result),
            "latency_ms": int((time.time() - start) * 1000),
            "error":     None
        }

    except Exception as e:
        # Retry once with error context
        try:
            retry = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                messages=[
                    {"role": "user",      "content": user_message},
                    {"role": "assistant", "content": sql},
                    {"role": "user",      "content": f"That query failed: {str(e)}\nFix the SQL and return only the corrected query."}
                ]
            )
            sql = retry.content[0].text.strip()
            if sql.startswith("```"):
                sql = sql.split("\n", 1)[1].rsplit("```", 1)[0].strip()

            conn = duckdb.connect(DB_PATH, read_only=True)
            result = conn.execute(sql).df()
            conn.close()

            return {
                "sql":       sql,
                "data":      result.to_dict(orient="records"),
                "columns":   list(result.columns),
                "row_count": len(result),
                "latency_ms": int((time.time() - start) * 1000),
                "error":     None,
                "retried":   True
            }

        except Exception as e2:
            return _error_result(f"Failed after retry: {str(e2)}", time.time() - start, sql)


def _error_result(error: str, elapsed: float, sql: str = None) -> dict:
    return {
        "sql":       sql,
        "data":      [],
        "columns":   [],
        "row_count": 0,
        "latency_ms": int(elapsed * 1000),
        "error":     error
    }


if __name__ == "__main__":
    from rich.console import Console
    from rich.table import Table

    console = Console()
    tests = [
        "How many subscribers are at CRITICAL churn risk right now?",
        "Show me churn risk breakdown by market — count per risk tier.",
        "Which churn segment has the most subscribers at HIGH or CRITICAL risk?",
    ]

    for q in tests:
        console.print(f"\n[bold cyan]Q:[/bold cyan] {q}")
        result = run(q)
        if result["error"]:
            console.print(f"[red]ERROR: {result['error']}[/red]")
        else:
            console.print(f"[green]SQL:[/green] {result['sql'][:120]}...")
            console.print(f"[green]Rows:[/green] {result['row_count']} | [green]Latency:[/green] {result['latency_ms']}ms")
            if result["data"]:
                t = Table(*result["columns"], show_header=True)
                for row in result["data"][:8]:
                    t.add_row(*[str(v) for v in row.values()])
                console.print(t)
