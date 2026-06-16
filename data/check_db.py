import duckdb
conn = duckdb.connect(r"C:\Users\pkashyap\.gemini\antigravity\scratch\project2\data\apac_churn.db", read_only=True)
tbls = conn.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='main'").fetchall()
print("Tables:", [t[0] for t in tbls])
for t in [r[0] for r in tbls]:
    n = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"  {t}: {n:,}")
if any(t[0] == "churn_risk_scores" for t in tbls):
    rows = conn.execute("SELECT risk_tier, COUNT(*) FROM churn_risk_scores GROUP BY risk_tier ORDER BY COUNT(*) DESC").fetchall()
    print("Risk tiers:", rows)
    seg = conn.execute("SELECT churn_segment, COUNT(*) FROM churn_risk_scores WHERE risk_tier IN ('CRITICAL','HIGH') GROUP BY churn_segment ORDER BY COUNT(*) DESC").fetchall()
    print("Segments (HIGH+CRITICAL):", seg)
conn.close()
print("DB check complete.")
