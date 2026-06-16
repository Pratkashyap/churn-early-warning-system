"""
Project 2 — Churn Early Warning System
Data Generator: Creates wbd_apac_churn.db with all 5 tables.

Tables:
  subscribers         (~20,000 rows)
  titles              (60 rows)
  viewing_history     (~300,000 rows)
  churn_risk_scores   (20,000 rows — one per subscriber)
  subscription_events (~60,000 rows)

Run: python data/generate_data.py
"""

import duckdb
import random
import math
from datetime import date, timedelta

random.seed(42)

DB_PATH = r"C:\Users\pkashyap\.gemini\antigravity\scratch\project2\data\wbd_apac_churn.db"
TODAY = date(2026, 6, 14)
WINDOW_START = TODAY - timedelta(days=90)


# ── Constants ──────────────────────────────────────────────────────────────────

MARKETS = ["IN", "JP", "KR", "AU", "TW", "SG", "MY", "HK", "TH", "NZ"]
MARKET_WEIGHTS = [0.25, 0.20, 0.15, 0.12, 0.08, 0.07, 0.06, 0.04, 0.02, 0.01]

PLAN_TYPES = ["Annual", "Monthly", "Trial_7day", "Trial_30day"]
PLAN_WEIGHTS = [0.30, 0.45, 0.10, 0.15]

SEGMENTS_BY_PLAN = {
    "Annual": "Premium",
    "Monthly": "Standard",
    "Trial_7day": "Trial",
    "Trial_30day": "Trial"
}

CHURN_RATE_BY_PLAN = {
    "Annual": 0.03, "Monthly": 0.10,
    "Trial_7day": 0.60, "Trial_30day": 0.25
}

GENRES = ["Drama", "Thriller", "Comedy", "Action", "Documentary",
          "Fantasy", "Reality", "Animation", "Crime", "Sci-Fi"]
FORMATS = ["Series", "Mini-Series", "Movie", "Documentary"]

TOTAL_SUBSCRIBERS = 20000

TITLES_DATA = [
    # (title_name, genre, format, total_episodes, market, strength)
    ("Seoul After Midnight",     "Drama",       "Series",     16, "KR", 1.8),
    ("The Iron Accord",          "Thriller",    "Series",     10, "JP", 1.7),
    ("Pacific Runaway",          "Action",      "Series",     12, "AU", 1.5),
    ("Fractured City",           "Crime",       "Series",     8,  "IN", 0.7),
    ("Night Precinct",           "Crime",       "Series",     10, "AU", 0.8),
    ("Laughter Capital",         "Comedy",      "Series",     20, "JP", 1.4),
    ("The Void Between",         "Sci-Fi",      "Series",     6,  "SG", 1.2),
    ("Dragon Keep",              "Fantasy",     "Series",     14, "AU", 1.6),
    ("Mumbai Nights",            "Drama",       "Series",     24, "IN", 1.5),
    ("Zero Gravity",             "Sci-Fi",      "Series",     8,  "JP", 1.1),
    ("Monsoon Season",           "Drama",       "Series",     12, "IN", 1.3),
    ("The Reef",                 "Documentary", "Documentary",4,  "AU", 1.0),
    ("Kpop Unfiltered",          "Reality",     "Series",     10, "KR", 1.4),
    ("Blood Orchid",             "Thriller",    "Series",     8,  "TW", 1.2),
    ("Tokyoscape",               "Documentary", "Documentary",6,  "JP", 0.9),
    ("Burning Coast",            "Action",      "Movie",      1,  "IN", 1.1),
    ("The Glass Mountain",       "Drama",       "Mini-Series",4,  "HK", 1.3),
    ("Sakura Protocol",          "Thriller",    "Series",     12, "JP", 1.5),
    ("Outback Detectives",       "Crime",       "Series",     10, "AU", 1.2),
    ("Lost Empire",              "Fantasy",     "Series",     16, "AU", 1.4),
    ("Digital Samurai",          "Action",      "Series",     10, "JP", 1.3),
    ("Haeundae Blues",           "Drama",       "Series",     16, "KR", 1.6),
    ("The Quiet Province",       "Thriller",    "Series",     8,  "SG", 0.9),
    ("Carnival of Stars",        "Reality",     "Series",     12, "IN", 0.8),
    ("Phantom Signal",           "Sci-Fi",      "Series",     10, "JP", 1.2),
    ("Red Lotus",                "Drama",       "Mini-Series",6,  "TW", 1.4),
    ("Wild Harbour",             "Documentary", "Documentary",4,  "AU", 1.1),
    ("The Midnight Rule",        "Crime",       "Series",     12, "HK", 1.3),
    ("Space Between Seconds",    "Sci-Fi",      "Mini-Series",4,  "JP", 1.0),
    ("Echoes of Busan",          "Drama",       "Series",     20, "KR", 1.7),
    ("New Delhi Blues",          "Drama",       "Series",     18, "IN", 1.4),
    ("The Silver Fox",           "Thriller",    "Series",     10, "AU", 1.1),
    ("Manga World",              "Animation",   "Series",     50, "JP", 1.5),
    ("Velocity",                 "Action",      "Movie",      1,  "AU", 1.2),
    ("Northern Lights",          "Drama",       "Series",     8,  "NZ", 0.9),
    ("Bangkok Underworld",       "Crime",       "Series",     10, "TH", 1.0),
    ("The Last Governor",        "Thriller",    "Series",     6,  "HK", 1.3),
    ("Bounce",                   "Comedy",      "Series",     16, "AU", 1.1),
    ("Spiral City",              "Sci-Fi",      "Series",     12, "SG", 1.2),
    ("Himalayan Drift",          "Documentary", "Documentary",3,  "IN", 0.8),
    ("Soju Nights",              "Comedy",      "Series",     20, "KR", 1.4),
    ("The Forgotten Coast",      "Thriller",    "Series",     8,  "NZ", 0.7),
    ("Fire in the Monsoon",      "Action",      "Movie",      1,  "IN", 1.3),
    ("Clockwork Soul",           "Fantasy",     "Series",     10, "TW", 1.1),
    ("Deep Blue Silence",        "Documentary", "Documentary",5,  "AU", 1.0),
    ("Terminal 9",               "Crime",       "Series",     10, "SG", 1.1),
    ("Starfall",                 "Sci-Fi",      "Series",     14, "JP", 1.4),
    ("Jade Garden",              "Drama",       "Series",     22, "HK", 1.5),
    ("Outpost Zero",             "Action",      "Series",     8,  "AU", 1.0),
    ("Tiger Mums",               "Comedy",      "Series",     18, "SG", 1.3),
    ("The Storm Seekers",        "Documentary", "Documentary",4,  "NZ", 0.9),
    ("Blackwood Estates",        "Drama",       "Series",     12, "AU", 1.2),
    ("Neon Jungle",              "Action",      "Series",     10, "MY", 1.0),
    ("Crossing Borders",         "Documentary", "Documentary",6,  "MY", 0.8),
    ("Glass Ceiling",            "Drama",       "Mini-Series",4,  "SG", 1.2),
    ("Crimson Protocol",         "Thriller",    "Series",     8,  "KR", 1.4),
    ("Island of Secrets",        "Mystery",     "Series",     10, "TH", 0.9),
    ("Rush Hour Tokyo",          "Comedy",      "Series",     14, "JP", 1.1),
    ("The Arrangement",          "Drama",       "Series",     16, "IN", 1.3),
    ("Midnight Frequency",       "Thriller",    "Series",     10, "KR", 1.5),
]


# ── Helper Functions ────────────────────────────────────────────────────────────

def weighted_choice(choices, weights):
    total = sum(weights)
    r = random.uniform(0, total)
    cumulative = 0
    for choice, weight in zip(choices, weights):
        cumulative += weight
        if r <= cumulative:
            return choice
    return choices[-1]


def random_date(start: date, end: date) -> date:
    delta = (end - start).days
    if delta <= 0:
        return start
    return start + timedelta(days=random.randint(0, delta))


def compute_churn_risk_score(recency_days, frequency_ratio, completion_decay,
                              genre_diversity_30d, plan_type, sessions_last_30d):
    score = 0.0

    # Recency (max 0.30)
    if recency_days > 30:   score += 0.30
    elif recency_days > 21: score += 0.22
    elif recency_days > 14: score += 0.14
    elif recency_days > 7:  score += 0.07

    # Frequency decay (max 0.30)
    if frequency_ratio < 0.25:   score += 0.30
    elif frequency_ratio < 0.50: score += 0.20
    elif frequency_ratio < 0.75: score += 0.10

    # Engagement quality (max 0.20)
    if completion_decay < -0.20:   score += 0.20
    elif completion_decay < -0.10: score += 0.12
    elif completion_decay < 0:     score += 0.06

    # Content signals (max 0.10)
    if genre_diversity_30d <= 1:   score += 0.10
    elif genre_diversity_30d <= 2: score += 0.05

    # Plan type (max 0.10)
    if plan_type == "Trial_7day" and sessions_last_30d < 3:
        score += 0.10
    elif plan_type == "Trial_30day" and sessions_last_30d < 5:
        score += 0.07

    return min(round(score, 4), 1.0)


def assign_risk_tier(score):
    if score > 0.70: return "CRITICAL"
    if score > 0.50: return "HIGH"
    if score > 0.30: return "MEDIUM"
    return "LOW"


def assign_churn_segment(plan_type, sessions_last_30d, sessions_last_7d,
                          frequency_ratio, titles_completed_30d,
                          genre_diversity_30d, recency_days, risk_tier):
    if plan_type in ("Trial_7day", "Trial_30day") and sessions_last_30d < 5:
        return "Trial-Expiring"
    if titles_completed_30d > 0 and sessions_last_7d == 0:
        return "Content-Finished"
    if sessions_last_30d >= 8 and frequency_ratio < 0.50:
        return "Habitual-Declining"
    if genre_diversity_30d <= 2 and recency_days > 14:
        return "Content-Disengaged"
    if risk_tier in ("CRITICAL", "HIGH"):
        return "Content-Disengaged"
    return "Low-Risk"


# ── Generation ──────────────────────────────────────────────────────────────────

def generate_titles():
    rows = []
    for i, (name, genre, fmt, eps, market, strength) in enumerate(TITLES_DATA):
        title_id = f"T{i+1:03d}"
        release_offset = random.randint(30, 730)
        release_date = TODAY - timedelta(days=release_offset)
        rows.append((title_id, name, genre, fmt, eps, release_date, market, strength))
    return rows


def generate_subscribers(title_ids):
    rows = []
    for i in range(TOTAL_SUBSCRIBERS):
        sub_id = f"SUB{i+1:06d}"
        market = weighted_choice(MARKETS, MARKET_WEIGHTS)
        plan_type = weighted_choice(PLAN_TYPES, PLAN_WEIGHTS)
        segment = SEGMENTS_BY_PLAN[plan_type]

        # Signup date: 1-730 days ago
        days_ago = random.randint(1, 730)
        signup_date = TODAY - timedelta(days=days_ago)
        days_on_platform = (TODAY - signup_date).days

        # Churn decision
        churn_rate = CHURN_RATE_BY_PLAN[plan_type]
        is_churned = random.random() < churn_rate
        churn_date = None
        if is_churned:
            churn_days_ago = random.randint(1, min(days_ago, 60))
            churn_date = TODAY - timedelta(days=churn_days_ago)

        # Watch dates (assigned later after session generation — placeholder here)
        rows.append({
            "subscriber_id": sub_id,
            "market": market,
            "plan_type": plan_type,
            "subscriber_segment": segment,
            "signup_date": signup_date,
            "first_watch_date": None,
            "last_watch_date": None,
            "total_watch_sessions": 0,
            "total_watch_time_mins": 0.0,
            "is_churned": is_churned,
            "churn_date": churn_date,
            "days_on_platform": days_on_platform,
        })
    return rows


def generate_viewing_history_and_risk(subscribers, title_ids, titles_dict):
    sessions = []
    risk_rows = []

    # Profile for each subscriber based on risk tier we'll assign
    session_id_counter = [0]

    for sub in subscribers:
        sub_id = sub["subscriber_id"]
        market = sub["market"]
        plan_type = sub["plan_type"]
        days_on_platform = sub["days_on_platform"]
        is_churned = sub["is_churned"]

        # If churned and recently, low/no sessions
        if is_churned and sub["churn_date"] and (TODAY - sub["churn_date"]).days < 30:
            risk_tier = "CRITICAL"
        elif is_churned:
            risk_tier = "CRITICAL"
        else:
            # Random risk tier weighted to realistic distribution
            r = random.random()
            if r < 0.05:   risk_tier = "CRITICAL"
            elif r < 0.15: risk_tier = "HIGH"
            elif r < 0.35: risk_tier = "MEDIUM"
            else:          risk_tier = "LOW"

        # Sessions parameters by tier
        if risk_tier == "CRITICAL":
            total_sessions_30d = random.randint(0, 4)
            sessions_7d_frac = random.uniform(0.0, 0.2)
            completion_rate_30d = round(random.uniform(0.15, 0.40), 4)
            completion_rate_7d  = round(max(0.0, completion_rate_30d - random.uniform(0.05, 0.25)), 4)
            genre_diversity = random.randint(0, 2)
        elif risk_tier == "HIGH":
            total_sessions_30d = random.randint(3, 12)
            sessions_7d_frac = random.uniform(0.05, 0.35)
            completion_rate_30d = round(random.uniform(0.35, 0.55), 4)
            completion_rate_7d  = round(max(0.0, completion_rate_30d - random.uniform(0.05, 0.15)), 4)
            genre_diversity = random.randint(1, 3)
        elif risk_tier == "MEDIUM":
            total_sessions_30d = random.randint(10, 22)
            sessions_7d_frac = random.uniform(0.2, 0.5)
            completion_rate_30d = round(random.uniform(0.50, 0.65), 4)
            completion_rate_7d  = round(random.uniform(0.45, 0.65), 4)
            genre_diversity = random.randint(2, 5)
        else:  # LOW
            total_sessions_30d = random.randint(18, 50)
            sessions_7d_frac = random.uniform(0.4, 0.8)
            completion_rate_30d = round(random.uniform(0.60, 0.80), 4)
            completion_rate_7d  = round(random.uniform(0.58, 0.80), 4)
            genre_diversity = random.randint(3, 8)

        sessions_last_30d = total_sessions_30d
        sessions_last_7d  = max(0, int(total_sessions_30d * sessions_7d_frac))

        # Frequency ratio: sessions_last_7d / (sessions_last_30d / 4)
        if sessions_last_30d > 0:
            frequency_ratio = round(sessions_last_7d / (sessions_last_30d / 4.0), 4)
        else:
            frequency_ratio = 0.0

        # Completion decay
        completion_decay = round(completion_rate_7d - completion_rate_30d, 4)

        # Watch time
        avg_session_mins = random.uniform(25, 52)
        watch_time_30d = round(sessions_last_30d * avg_session_mins * random.uniform(0.8, 1.2), 2)
        watch_time_7d  = round(sessions_last_7d * avg_session_mins * random.uniform(0.8, 1.2), 2)

        if sessions_last_30d > 0:
            watch_time_ratio = round(watch_time_7d / (watch_time_30d / 4.0), 4) if watch_time_30d > 0 else 0.0
        else:
            watch_time_ratio = 0.0

        # Recency
        if sessions_last_7d > 0:
            recency_days = random.randint(0, 7)
        elif sessions_last_30d > 0:
            recency_days = random.randint(7, 30)
        else:
            recency_days = random.randint(20, 60)

        # Titles started / completed
        genres_used = random.sample(GENRES, min(genre_diversity, len(GENRES))) if genre_diversity > 0 else []
        titles_started_30d = max(1, sessions_last_30d // 4) if sessions_last_30d > 0 else 0
        titles_completed_30d = max(0, int(titles_started_30d * completion_rate_30d))

        # Days since last complete
        if titles_completed_30d > 0:
            days_since_last_complete = random.randint(recency_days, min(recency_days + 14, 30))
        else:
            days_since_last_complete = random.randint(14, 60)

        # Compute risk score
        churn_risk_score = compute_churn_risk_score(
            recency_days, frequency_ratio, completion_decay,
            genre_diversity, plan_type, sessions_last_30d
        )
        assigned_tier = assign_risk_tier(churn_risk_score)
        churn_segment = assign_churn_segment(
            plan_type, sessions_last_30d, sessions_last_7d,
            frequency_ratio, titles_completed_30d,
            genre_diversity, recency_days, assigned_tier
        )

        # Risk row
        risk_rows.append((
            sub_id, TODAY,
            recency_days, days_since_last_complete,
            sessions_last_7d, sessions_last_30d, frequency_ratio,
            completion_rate_30d, completion_rate_7d, completion_decay,
            watch_time_30d, watch_time_7d, watch_time_ratio,
            genre_diversity, titles_started_30d, titles_completed_30d,
            plan_type, market, days_on_platform,
            churn_risk_score, assigned_tier, churn_segment
        ))

        # Generate actual viewing sessions
        sub_sessions = []
        session_genres = genres_used if genres_used else random.sample(GENRES, 1)

        # Generate sessions spread across 90-day window
        if sessions_last_30d > 0 and not is_churned:
            # Sessions in last 30d
            for _ in range(sessions_last_30d):
                days_back = random.randint(0, 29)
                session_date = TODAY - timedelta(days=days_back)
                if session_date < WINDOW_START:
                    continue
                genre = random.choice(session_genres)
                title_id = random.choice([t[0] for t in titles_dict if t[2] == genre] or title_ids)
                watch_time = round(random.uniform(18, 55), 2)
                completed = random.random() < completion_rate_30d
                session_id_counter[0] += 1
                sub_sessions.append((
                    f"SES{session_id_counter[0]:08d}",
                    sub_id, title_id, genre, session_date,
                    watch_time, completed, market,
                    (session_date - sub["signup_date"]).days
                ))

            # Earlier sessions (30-90 days ago) for context
            earlier_count = random.randint(sessions_last_30d, sessions_last_30d * 3)
            for _ in range(earlier_count):
                days_back = random.randint(30, 89)
                session_date = TODAY - timedelta(days=days_back)
                if session_date < WINDOW_START:
                    continue
                genre = random.choice(session_genres + GENRES)
                title_id = random.choice(title_ids)
                watch_time = round(random.uniform(18, 55), 2)
                completed = random.random() < (completion_rate_30d + 0.1)
                session_id_counter[0] += 1
                sub_sessions.append((
                    f"SES{session_id_counter[0]:08d}",
                    sub_id, title_id, genre, session_date,
                    watch_time, completed, market,
                    (session_date - sub["signup_date"]).days
                ))

        elif is_churned and sub["churn_date"]:
            # Generate sessions up to churn date
            churn_date = sub["churn_date"]
            early_sessions = random.randint(3, 20)
            for _ in range(early_sessions):
                days_back = random.randint(0, (TODAY - churn_date).days + 30)
                session_date = TODAY - timedelta(days=days_back)
                if session_date < WINDOW_START or session_date > churn_date:
                    continue
                genre = random.choice(GENRES)
                title_id = random.choice(title_ids)
                watch_time = round(random.uniform(18, 55), 2)
                completed = random.random() < 0.45
                session_id_counter[0] += 1
                sub_sessions.append((
                    f"SES{session_id_counter[0]:08d}",
                    sub_id, title_id, genre, session_date,
                    watch_time, completed, market,
                    (session_date - sub["signup_date"]).days
                ))

        sessions.extend(sub_sessions)

        # Update subscriber aggregate fields
        if sub_sessions:
            dates = [s[4] for s in sub_sessions]
            sub["first_watch_date"] = min(dates)
            sub["last_watch_date"] = max(dates)
            sub["total_watch_sessions"] = len(sub_sessions)
            sub["total_watch_time_mins"] = round(sum(s[5] for s in sub_sessions), 2)

    return sessions, risk_rows


def generate_subscription_events(subscribers):
    rows = []
    event_id_counter = [0]
    for sub in subscribers:
        sub_id = sub["subscriber_id"]
        market = sub["market"]
        signup_date = sub["signup_date"]
        plan_type = sub["plan_type"]

        # Signup event
        event_id_counter[0] += 1
        rows.append((f"EVT{event_id_counter[0]:08d}", sub_id, signup_date,
                      "signup", None, plan_type, market))

        # Renewals (monthly subscribers get monthly renewals)
        if plan_type == "Monthly":
            renewal_count = sub["days_on_platform"] // 30
            for m in range(1, min(renewal_count + 1, 24)):
                renewal_date = signup_date + timedelta(days=30 * m)
                if renewal_date > TODAY:
                    break
                event_id_counter[0] += 1
                rows.append((f"EVT{event_id_counter[0]:08d}", sub_id, renewal_date,
                              "renewal", plan_type, plan_type, market))

        # Payment failures (5% of Monthly subscribers)
        if plan_type == "Monthly" and random.random() < 0.05:
            fail_date = random_date(signup_date + timedelta(days=30), TODAY)
            event_id_counter[0] += 1
            rows.append((f"EVT{event_id_counter[0]:08d}", sub_id, fail_date,
                          "payment_failed", None, None, market))

        # Downgrades (3% of Annual subscribers)
        if plan_type == "Annual" and random.random() < 0.03:
            downgrade_date = random_date(signup_date + timedelta(days=60), TODAY)
            event_id_counter[0] += 1
            rows.append((f"EVT{event_id_counter[0]:08d}", sub_id, downgrade_date,
                          "downgrade", "Annual", "Monthly", market))

        # Cancel event for churned subscribers
        if sub["is_churned"] and sub["churn_date"]:
            event_id_counter[0] += 1
            rows.append((f"EVT{event_id_counter[0]:08d}", sub_id, sub["churn_date"],
                          "cancel", plan_type, None, market))

    return rows


# ── Main ────────────────────────────────────────────────────────────────────────

def main():
    print("=== Project 2 — Churn Early Warning System: Data Generator ===")
    print(f"Database: {DB_PATH}")
    print()

    conn = duckdb.connect(DB_PATH)

    # Drop existing tables
    for tbl in ["subscribers", "titles", "viewing_history",
                 "churn_risk_scores", "subscription_events"]:
        conn.execute(f"DROP TABLE IF EXISTS {tbl}")

    # ── Titles ──────────────────────────────────────────────────────────────────
    print("[1/5] Generating titles...")
    titles_rows = generate_titles()
    title_ids = [r[0] for r in titles_rows]
    conn.execute("""
        CREATE TABLE titles (
            title_id VARCHAR, title_name VARCHAR, genre VARCHAR, format VARCHAR,
            total_episodes INTEGER, release_date DATE, primary_market VARCHAR, strength FLOAT
        )
    """)
    conn.executemany("INSERT INTO titles VALUES (?,?,?,?,?,?,?,?)", titles_rows)
    print(f"  -> {len(titles_rows)} titles inserted")

    # Build lookup for genre-based title selection
    titles_dict = [(r[0], r[1], r[2]) for r in titles_rows]  # id, name, genre

    # ── Subscribers ─────────────────────────────────────────────────────────────
    print("[2/5] Generating subscribers...")
    subscribers = generate_subscribers(title_ids)
    print(f"  -> {len(subscribers)} subscriber profiles created (sessions next)")

    # ── Viewing History + Risk Scores ────────────────────────────────────────────
    print("[3/5] Generating viewing history + churn risk scores...")
    sessions, risk_rows = generate_viewing_history_and_risk(subscribers, title_ids, titles_dict)
    print(f"  -> {len(sessions)} viewing sessions generated")
    print(f"  -> {len(risk_rows)} risk score rows generated")

    # Insert subscribers (now with updated aggregate fields)
    conn.execute("""
        CREATE TABLE subscribers (
            subscriber_id VARCHAR, market VARCHAR, plan_type VARCHAR,
            subscriber_segment VARCHAR, signup_date DATE, first_watch_date DATE,
            last_watch_date DATE, total_watch_sessions INTEGER,
            total_watch_time_mins FLOAT, is_churned BOOLEAN,
            churn_date DATE, days_on_platform INTEGER
        )
    """)
    sub_rows = [(
        s["subscriber_id"], s["market"], s["plan_type"], s["subscriber_segment"],
        s["signup_date"], s["first_watch_date"], s["last_watch_date"],
        s["total_watch_sessions"], s["total_watch_time_mins"],
        s["is_churned"], s["churn_date"], s["days_on_platform"]
    ) for s in subscribers]
    conn.executemany("INSERT INTO subscribers VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", sub_rows)
    print(f"  -> {len(sub_rows)} subscribers inserted")

    # Insert viewing history
    conn.execute("""
        CREATE TABLE viewing_history (
            session_id VARCHAR, subscriber_id VARCHAR, title_id VARCHAR,
            genre VARCHAR, session_date DATE, watch_time_mins FLOAT,
            completed BOOLEAN, market VARCHAR, days_since_signup INTEGER
        )
    """)
    # Insert in batches to avoid memory issues
    batch_size = 10000
    for i in range(0, len(sessions), batch_size):
        conn.executemany("INSERT INTO viewing_history VALUES (?,?,?,?,?,?,?,?,?)",
                         sessions[i:i+batch_size])
    print(f"  -> {len(sessions)} viewing sessions inserted")

    # Insert churn risk scores
    conn.execute("""
        CREATE TABLE churn_risk_scores (
            subscriber_id VARCHAR, computed_date DATE, recency_days INTEGER,
            days_since_last_complete INTEGER, sessions_last_7d INTEGER,
            sessions_last_30d INTEGER, frequency_ratio FLOAT,
            completion_rate_30d FLOAT, completion_rate_7d FLOAT,
            completion_decay FLOAT, watch_time_30d_mins FLOAT,
            watch_time_7d_mins FLOAT, watch_time_ratio FLOAT,
            genre_diversity_30d INTEGER, titles_started_30d INTEGER,
            titles_completed_30d INTEGER, plan_type VARCHAR, market VARCHAR,
            days_on_platform INTEGER, churn_risk_score FLOAT,
            risk_tier VARCHAR, churn_segment VARCHAR
        )
    """)
    conn.executemany("INSERT INTO churn_risk_scores VALUES " +
                     "(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", risk_rows)
    print(f"  -> {len(risk_rows)} risk score rows inserted")

    # ── Subscription Events ──────────────────────────────────────────────────────
    print("[4/5] Generating subscription events...")
    event_rows = generate_subscription_events(subscribers)
    conn.execute("""
        CREATE TABLE subscription_events (
            event_id VARCHAR, subscriber_id VARCHAR, event_date DATE,
            event_type VARCHAR, plan_from VARCHAR, plan_to VARCHAR, market VARCHAR
        )
    """)
    conn.executemany("INSERT INTO subscription_events VALUES (?,?,?,?,?,?,?)", event_rows)
    print(f"  -> {len(event_rows)} subscription events inserted")

    # ── Verification ─────────────────────────────────────────────────────────────
    print()
    print("[5/5] Verification queries:")
    print()

    checks = [
        ("Total subscribers",          "SELECT COUNT(*) FROM subscribers"),
        ("Churned subscribers",         "SELECT COUNT(*) FROM subscribers WHERE is_churned = TRUE"),
        ("Total viewing sessions",      "SELECT COUNT(*) FROM viewing_history"),
        ("Churn risk score rows",       "SELECT COUNT(*) FROM churn_risk_scores"),
        ("Subscription events",         "SELECT COUNT(*) FROM subscription_events"),
        ("CRITICAL risk subscribers",   "SELECT COUNT(*) FROM churn_risk_scores WHERE risk_tier = 'CRITICAL'"),
        ("HIGH risk subscribers",       "SELECT COUNT(*) FROM churn_risk_scores WHERE risk_tier = 'HIGH'"),
        ("Risk by tier",                "SELECT risk_tier, COUNT(*) as n FROM churn_risk_scores GROUP BY risk_tier ORDER BY n DESC"),
        ("Segment breakdown",           "SELECT churn_segment, COUNT(*) as n FROM churn_risk_scores WHERE risk_tier IN ('CRITICAL','HIGH') GROUP BY churn_segment ORDER BY n DESC"),
        ("Subscribers by market",       "SELECT market, COUNT(*) as n FROM subscribers GROUP BY market ORDER BY n DESC"),
    ]

    for label, sql in checks:
        result = conn.execute(sql).fetchall()
        if len(result) == 1 and len(result[0]) == 1:
            print(f"  {label}: {result[0][0]:,}")
        else:
            print(f"  {label}:")
            for row in result:
                print(f"    {row}")

    conn.close()
    print()
    print("=== Data generation complete. wbd_apac_churn.db is ready. ===")


if __name__ == "__main__":
    main()
