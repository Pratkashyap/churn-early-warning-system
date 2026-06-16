"""
Churn Early Warning System — Dashboard
APAC Streaming | Project 2
"""
import os, sys, time, logging, traceback
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import duckdb

_ROOT = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, os.path.join(_ROOT, "src"))

DB_PATH    = os.path.join(_ROOT, "data", "apac_churn.db")
_LOG_PATH  = os.path.join(_ROOT, "logs", "dashboard_errors.log")

# ── Error logger ──────────────────────────────────────────────
os.makedirs(os.path.join(_ROOT, "logs"), exist_ok=True)
_logger = logging.getLogger("churn_dashboard")
if not _logger.handlers:
    _fh = logging.FileHandler(_LOG_PATH, encoding="utf-8")
    _fh.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S"))
    _logger.addHandler(_fh)
    _logger.setLevel(logging.ERROR)

def _log_error(context: str, exc: Exception):
    """Log an error with full traceback to the error log file."""
    _logger.error("[%s] %s\n%s", context, str(exc), traceback.format_exc())

# ─────────────────────────────────────────────────────────────
st.set_page_config(page_title="Churn Early Warning System",
                   layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
.stApp { background:#F8F9FC !important; }
.block-container { padding-top:0.8rem !important; }
#MainMenu,footer,header { visibility:hidden; }
section[data-testid="stSidebar"] { background:#fff; border-right:1px solid #E2E8F0; }

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    background:#fff; border:1px solid #E2E8F0; border-radius:6px; padding:2px; gap:2px;
}
.stTabs [data-baseweb="tab"] {
    color:#64748B; font-weight:600; font-size:13px;
    border-radius:4px; padding:6px 18px; background:transparent;
}
.stTabs [aria-selected="true"] { background:#003087 !important; color:#fff !important; }

/* KPI cards */
.kpi { background:#fff; border:1px solid #E2E8F0; border-radius:8px; padding:16px; }
.kpi-label { color:#64748B; font-size:10px; font-weight:700; letter-spacing:.8px;
             text-transform:uppercase; margin-bottom:4px; }
.kpi-value { color:#003087; font-size:22px; font-weight:800; line-height:1; }
.kpi-crit  { color:#DC2626; font-size:22px; font-weight:800; line-height:1; }
.kpi-high  { color:#D97706; font-size:22px; font-weight:800; line-height:1; }
.kpi-up    { color:#16A34A; font-size:11px; margin-top:3px; }
.kpi-down  { color:#DC2626; font-size:11px; margin-top:3px; }

/* Section headings */
.sec { font-size:13px; font-weight:700; color:#0F172A;
       border-left:3px solid #003087; padding-left:8px; margin:18px 0 8px; }

/* Pipeline */
.ps { border-left:2px solid #C7D2FE; padding:4px 8px; margin:2px 0;
      font-size:11px; color:#64748B; font-family:monospace; background:#F8F9FC;
      border-radius:0 4px 4px 0; }
.pd { border-left-color:#16A34A !important; color:#16A34A !important; background:#F0FDF4 !important; }
.pr { border-left:2px solid #F59E0B; padding:4px 8px; margin:2px 0;
      font-size:11px; color:#92400E; font-family:monospace; background:#FFFBEB;
      border-radius:0 4px 4px 0; font-weight:600; }
.timer-total {
    background:#F0FDF4; border:1px solid #BBF7D0; border-radius:6px;
    padding:8px 12px; font-size:12px; font-weight:700; color:#16A34A;
    margin:8px 0 4px; text-align:center;
}
.timer-running {
    background:#FEF9C3; border:1px solid #FDE047; border-radius:6px;
    padding:8px 12px; font-size:12px; font-weight:700; color:#92400E;
    margin:8px 0 4px; text-align:center; animation:pulse 1.5s infinite;
}
.agent-active {
    background:#EFF6FF; border:1px solid #BFDBFE; border-radius:6px;
    padding:6px 10px; font-size:11px; font-weight:700; color:#1D4ED8;
    margin:4px 0; text-align:center;
}
@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.6} }
.apill {
    display:inline-block; background:#EEF2FF; border:1px solid #C7D2FE;
    border-radius:12px; padding:2px 10px; font-size:11px;
    color:#003087; font-weight:600; margin:2px 0; line-height:1.8;
}
/* Risk tier pills */
.pill-crit { display:inline-block; background:#FEF2F2; border:1px solid #FECACA;
    border-radius:10px; padding:1px 8px; font-size:11px; color:#DC2626; font-weight:700; }
.pill-high { display:inline-block; background:#FFFBEB; border:1px solid #FDE68A;
    border-radius:10px; padding:1px 8px; font-size:11px; color:#D97706; font-weight:700; }
.pill-med  { display:inline-block; background:#EFF6FF; border:1px solid #BFDBFE;
    border-radius:10px; padding:1px 8px; font-size:11px; color:#1D4ED8; font-weight:700; }
.pill-low  { display:inline-block; background:#F0FDF4; border:1px solid #BBF7D0;
    border-radius:10px; padding:1px 8px; font-size:11px; color:#16A34A; font-weight:700; }
/* Buttons */
.stButton > button {
    background:#F1F5F9 !important; color:#0F172A !important;
    border:1px solid #CBD5E1 !important; border-radius:6px !important;
    font-size:13px !important; font-weight:500 !important;
}
.stButton > button:hover { background:#E0E7FF !important; color:#003087 !important; border-color:#A5B4FC !important; }
.stButton > button[kind="primary"] { background:#003087 !important; color:#ffffff !important; border:none !important; }
.stButton > button[kind="primary"]:hover { background:#00236B !important; }
section[data-testid="stSidebar"] .stButton > button { text-align:left !important; width:100% !important; padding:8px 12px !important; }
.stTextArea textarea { background:#ffffff !important; color:#0F172A !important; border:1px solid #CBD5E1 !important; border-radius:8px !important; }
.stTextArea textarea:focus { border-color:#003087 !important; background:#ffffff !important; }
.stTextArea textarea::placeholder { color:#94A3B8 !important; }
[data-testid="stChatMessage"] { background:#fff; border:1px solid #E2E8F0; border-radius:10px; padding:4px 8px; margin:4px 0; }
[data-testid="stChatMessage"] p,[data-testid="stChatMessage"] li { font-size:14px; line-height:1.6; color:#0F172A; }
</style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────
st.markdown("""
<div style="background:#003087;padding:14px 22px;border-radius:6px;
     margin-bottom:16px;display:flex;align-items:center;justify-content:space-between;">
  <div>
    <span style="color:#fff;font-size:20px;font-weight:800;letter-spacing:1px;">
      CHURN EARLY WARNING SYSTEM
    </span>
    <span style="color:rgba(255,255,255,0.55);font-size:12px;margin-left:14px;">
      APAC Streaming
    </span>
  </div>
  <span style="color:rgba(255,255,255,0.45);font-size:11px;">5 Agents · Live Data</span>
</div>""", unsafe_allow_html=True)

# ── DB helper ─────────────────────────────────────────────────
@st.cache_data(ttl=60)
def qry(sql):
    try:
        con = duckdb.connect(DB_PATH, read_only=True)
        df  = con.execute(sql).df()
        con.close()
        return df
    except Exception as e:
        _log_error(f"qry() SQL={sql[:80]}", e)
        return pd.DataFrame({"error": [str(e)]})

def fmt_n(n):
    n = float(n or 0)
    if n >= 1_000_000: return f"{n/1_000_000:.1f}M"
    if n >= 1_000:     return f"{n/1_000:.0f}K"
    return str(int(n))

NAVY="#003087"; RED="#DC2626"; AMBER="#D97706"; GREEN="#16A34A"
BORDER="#E2E8F0"; TEXT="#0F172A"; MUTED="#64748B"; WHITE="#FFFFFF"
INDIGO="#6366F1"; TEAL="#0D9488"

SEGMENT_COLORS = {
    "Content-Disengaged":  NAVY,
    "Habitual-Declining":  INDIGO,
    "Trial-Expiring":      RED,
    "Price-Sensitive":     AMBER,
    "Content-Finished":    TEAL,
    "Low-Risk":            GREEN,
}

# ── Quick queries (sidebar) ───────────────────────────────────
QUICK_QUERIES = {
    "Risk Detection": [
        "Which subscribers are at critical churn risk this week?",
        "How many CRITICAL and HIGH risk subscribers do we have by market?",
        "Which plan type has the highest churn risk right now?",
    ],
    "Root Cause": [
        "Why are IN subscribers churning at a higher rate than AU?",
        "What are the top behavioural signals driving churn risk this month?",
        "Why are Trial subscribers not converting — what is their pattern?",
    ],
    "Segmentation": [
        "Break down at-risk subscribers by churn segment.",
        "How many Content-Disengaged vs Habitual-Declining subscribers do we have?",
        "What does the average at-risk subscriber look like in KR vs AU?",
    ],
    "Interventions": [
        "What is the recommended intervention for each at-risk segment?",
        "Break down at-risk subscribers by segment and tell me what to do.",
        "Generate an intervention plan for Trial-Expiring subscribers in MY.",
    ],
    "Trends": [
        "Is our overall churn risk improving or worsening this month?",
        "Which APAC market has the fastest-growing churn risk?",
        "Show me the churn risk breakdown for Trial subscribers in IN.",
    ],
    "Alerts": [
        "Flag any market where CRITICAL risk subscribers exceeded 8%.",
        "Alert me: Trial subscribers with fewer than 3 sessions expiring this week.",
        "Give me a daily churn risk summary across all APAC markets.",
    ],
}

# ── Session state init ────────────────────────────────────────
_defaults = {
    "messages":       [],
    "pipeline_log":   [],
    "total_time":     None,
    "selected_cat":   "",
    "prefill_text":   "",
    "do_clear_input": False,
    "run_now":        "",
}
for k, v in _defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Sidebar ───────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="padding:10px 0 6px;">
      <div style="font-size:11px;font-weight:700;color:#003087;letter-spacing:1px;text-transform:uppercase;">
        Quick Queries
      </div>
      <div style="font-size:10px;color:#94A3B8;margin-top:2px;">Click a topic to see questions</div>
    </div>
    <hr style="border:none;border-top:1px solid #E2E8F0;margin:6px 0 8px;">
    """, unsafe_allow_html=True)

    for i, cat in enumerate(QUICK_QUERIES.keys()):
        is_open = (st.session_state["selected_cat"] == cat)
        label   = f"▼  {cat}" if is_open else cat
        if st.button(label, key=f"cat{i}"):
            st.session_state["selected_cat"] = "" if is_open else cat
            st.rerun()

    st.markdown("""
    <div style="margin-top:16px;padding-top:12px;border-top:1px solid #E2E8F0;">
      <div style="font-size:10px;color:#94A3B8;font-weight:600;letter-spacing:.8px;
           text-transform:uppercase;margin-bottom:6px;">Active Agents</div>
    </div>
    """, unsafe_allow_html=True)
    for a in ["Orchestrator","Data Agent","Churn Signal Agent",
              "Intervention Recommender","Quality Critic"]:
        st.markdown(f'<div class="apill">{a}</div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-size:10px;color:#94A3B8;padding-top:8px;border-top:1px solid #E2E8F0;">
      <b>Risk Tiers</b><br>
    </div>""", unsafe_allow_html=True)
    for pill, label in [("pill-crit","CRITICAL — act today"),
                        ("pill-high","HIGH — act this week"),
                        ("pill-med","MEDIUM — monitor"),
                        ("pill-low","LOW — stable")]:
        st.markdown(f'<div class="{pill}" style="margin:3px 0;">{label}</div>', unsafe_allow_html=True)

    # ── Error log viewer ────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-size:10px;color:#94A3B8;padding-top:8px;border-top:1px solid #E2E8F0;">
      <b>System Log</b>
    </div>""", unsafe_allow_html=True)
    if os.path.exists(_LOG_PATH):
        try:
            with open(_LOG_PATH, encoding="utf-8") as _f:
                _lines = _f.readlines()
            _recent = _lines[-6:] if len(_lines) > 6 else _lines
            if _recent:
                for _ln in _recent:
                    st.markdown(
                        f'<div style="font-size:9px;color:#DC2626;font-family:monospace;'
                        f'white-space:pre-wrap;word-break:break-all;line-height:1.4;">'
                        f'{_ln.strip()}</div>', unsafe_allow_html=True)
            else:
                st.markdown(
                    '<div style="font-size:9px;color:#16A34A;">No errors logged.</div>',
                    unsafe_allow_html=True)
        except Exception:
            pass
    else:
        st.markdown(
            '<div style="font-size:9px;color:#16A34A;">No errors logged.</div>',
            unsafe_allow_html=True)

# ── Tabs ──────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    "Agent Chat", "Churn Risk Dashboard", "Subscriber Segments", "Data Explorer"
])

_AGENT_MAP = {
    "orchestrator":       "Orchestrator",
    "data_agent":         "Data Agent",
    "churn_signal_agent": "Churn Signal Agent",
    "intervention_agent": "Intervention Recommender",
    "quality_critic":     "Quality Critic",
}

# ══════════════════════════════════════════════════════════════
# TAB 1 — AGENT CHAT
# ══════════════════════════════════════════════════════════════
with tab1:
    left, right = st.columns([3, 1])

    with right:
        st.markdown('<div class="sec">Pipeline</div>', unsafe_allow_html=True)
        pipe_status_ph = st.empty()
        pipe_agent_ph  = st.empty()
        pipe_steps_ph  = st.empty()

        if st.session_state["total_time"] and not st.session_state.get("_running"):
            with pipe_status_ph.container():
                st.markdown(
                    f'<div class="timer-total">Complete — '
                    f'{st.session_state["total_time"]:.1f}s</div>',
                    unsafe_allow_html=True)
            with pipe_steps_ph.container():
                for step in st.session_state.pipeline_log:
                    cls = "pd" if "done" in step.lower() else "ps"
                    st.markdown(f'<div class="{cls}">{step}</div>', unsafe_allow_html=True)
        elif not st.session_state.pipeline_log:
            with pipe_steps_ph.container():
                st.markdown(
                    '<div style="color:#94A3B8;font-size:12px;padding:8px 0;line-height:1.9;">'
                    'Agent steps and timings appear here live as they run.'
                    '</div>', unsafe_allow_html=True)
                for a in ["Orchestrator","Data Agent","Churn Signal Agent",
                          "Intervention Recommender","Quality Critic"]:
                    st.markdown(f'<div class="apill">{a}</div>', unsafe_allow_html=True)

    with left:
        st.markdown('<div class="sec">Ask your churn early warning team</div>',
                    unsafe_allow_html=True)

        if st.session_state["do_clear_input"]:
            st.session_state["chat_val"] = ""
            st.session_state["do_clear_input"] = False
        elif st.session_state["prefill_text"]:
            st.session_state["chat_val"] = st.session_state.pop("prefill_text")

        user_q = st.text_area(
            "question",
            placeholder="e.g. Which subscribers are at critical churn risk this week?",
            label_visibility="collapsed",
            height=90, key="chat_val",
        )

        b1, b2 = st.columns([5, 1])
        with b1:
            send_btn  = st.button("Send to Agent Team", key="send_btn",
                                  type="primary", use_container_width=True)
        with b2:
            clear_btn = st.button("Clear", key="clear_btn", use_container_width=True)

        if clear_btn:
            st.session_state.update({
                "messages": [], "pipeline_log": [], "total_time": None,
                "do_clear_input": True, "selected_cat": "",
            })
            st.rerun()

        cat = st.session_state["selected_cat"]
        if cat and cat in QUICK_QUERIES:
            st.markdown(
                f'<div style="background:#F0F4FF;border:1px solid #C7D2FE;'
                f'border-radius:8px;padding:12px 14px;margin:10px 0 4px;">'
                f'<div style="font-size:12px;font-weight:700;color:#003087;'
                f'margin-bottom:8px;">{cat} — choose a question:</div>',
                unsafe_allow_html=True)
            for qi, q in enumerate(QUICK_QUERIES[cat]):
                short = q[:90] + "..." if len(q) > 90 else q
                if st.button(f"  {short}", key=f"subq_{qi}"):
                    st.session_state["prefill_text"] = q
                    st.session_state["run_now"]      = q
                    st.session_state["selected_cat"] = ""
                    st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

        query_to_run = ""
        if send_btn:
            typed = st.session_state.get("chat_val", "").strip()
            if typed:
                query_to_run = typed
        if not query_to_run and st.session_state.get("run_now"):
            query_to_run = st.session_state.pop("run_now")

        if query_to_run:
            steps        = []
            agent_starts = {}
            current      = {"lbl": None, "start": None}
            t0           = time.time()

            def _render_pipeline():
                elapsed = time.time() - t0
                with pipe_status_ph.container():
                    st.markdown(
                        f'<div class="timer-running">Running... {elapsed:.1f}s</div>',
                        unsafe_allow_html=True)
                with pipe_agent_ph.container():
                    if current["lbl"]:
                        a_el = time.time() - (current["start"] or t0)
                        st.markdown(
                            f'<div class="agent-active">▶ {current["lbl"]} — {a_el:.1f}s</div>',
                            unsafe_allow_html=True)
                with pipe_steps_ph.container():
                    for step in steps:
                        cls = "pd" if " done" in step else ("pr" if "starting" in step else "ps")
                        st.markdown(f'<div class="{cls}">{step}</div>', unsafe_allow_html=True)

            def on_status(agent, event, detail=""):
                now = time.time()
                lbl = _AGENT_MAP.get(agent, agent.replace("_", " ").title())
                if event == "start":
                    agent_starts[agent] = now
                    current["lbl"]   = lbl
                    current["start"] = now
                    steps.append(f"{lbl} · starting...")
                elif event == "done":
                    dur = now - agent_starts.get(agent, now)
                    for idx, s in enumerate(steps):
                        if s == f"{lbl} · starting...":
                            steps[idx] = f"{lbl} · done [{dur:.1f}s]"
                            break
                    if current["lbl"] == lbl:
                        current["lbl"] = None
                else:
                    steps.append(f"{lbl} · {event}")
                _render_pipeline()

            _render_pipeline()

            try:
                import orchestrator as orch
                result   = orch.run(query_to_run, verbose=False, on_status=on_status)
                response = result.get("answer") or "No response from agent team."
                if result.get("error"):
                    _log_error(f"orchestrator.run() q={query_to_run[:60]}", Exception(result["error"]))
            except Exception as e:
                _log_error(f"dashboard agent call q={query_to_run[:60]}", e)
                response = f"**Agent error:** {e}"

            total = time.time() - t0

            with pipe_status_ph.container():
                st.markdown(
                    f'<div class="timer-total">Complete — {total:.1f}s</div>',
                    unsafe_allow_html=True)
            pipe_agent_ph.empty()
            with pipe_steps_ph.container():
                for step in steps:
                    cls = "pd" if " done" in step else "ps"
                    st.markdown(f'<div class="{cls}">{step}</div>', unsafe_allow_html=True)

            st.session_state["messages"].append({"role": "user",      "content": query_to_run})
            st.session_state["messages"].append({"role": "assistant", "content": response})
            st.session_state["pipeline_log"]   = steps
            st.session_state["total_time"]     = total
            st.session_state["do_clear_input"] = True
            st.rerun()

        st.markdown('<hr style="border:none;border-top:1px solid #E2E8F0;margin:14px 0 8px;">',
                    unsafe_allow_html=True)

        if not st.session_state.messages:
            st.markdown(
                '<div style="color:#94A3B8;font-size:13px;padding:20px 0;text-align:center;">'
                'No messages yet — type a question above or pick a topic from the sidebar.'
                '</div>', unsafe_allow_html=True)
        else:
            msgs = st.session_state.messages
            pairs = []
            i = 0
            while i < len(msgs) - 1:
                if msgs[i]["role"] == "user" and msgs[i+1]["role"] == "assistant":
                    pairs.append((msgs[i], msgs[i+1]))
                    i += 2
                else:
                    i += 1
            for u_msg, a_msg in reversed(pairs):
                with st.chat_message("user"):
                    st.markdown(u_msg["content"])
                content = a_msg["content"]
                badge   = ""
                lines   = content.split("\n")
                if lines and any(x in lines[-1] for x in ["Quality score", "APPROVED", "ENHANCED"]):
                    badge   = lines[-1]
                    content = "\n".join(lines[:-1]).strip()
                with st.chat_message("assistant", avatar="📊"):
                    if badge:
                        st.caption(badge)
                    st.markdown(content)


# ══════════════════════════════════════════════════════════════
# TAB 2 — CHURN RISK DASHBOARD
# ══════════════════════════════════════════════════════════════
with tab2:
    st.markdown('<div class="sec">Churn Risk Snapshot — Current</div>', unsafe_allow_html=True)

    kpi = qry("""
        SELECT
          (SELECT COUNT(*) FROM subscribers WHERE is_churned = FALSE) AS active,
          SUM(CASE WHEN risk_tier = 'CRITICAL' THEN 1 ELSE 0 END)    AS critical_n,
          SUM(CASE WHEN risk_tier = 'HIGH'     THEN 1 ELSE 0 END)    AS high_n,
          SUM(CASE WHEN risk_tier = 'MEDIUM'   THEN 1 ELSE 0 END)    AS medium_n,
          ROUND(AVG(churn_risk_score), 4)                              AS avg_risk
        FROM churn_risk_scores
    """)
    churned_kpi = qry("""
        SELECT COUNT(*) AS churned_total
        FROM subscribers WHERE is_churned = TRUE
    """)
    worst_market = qry("""
        SELECT market, COUNT(*) AS crit_n
        FROM churn_risk_scores WHERE risk_tier = 'CRITICAL'
        GROUP BY market ORDER BY crit_n DESC LIMIT 1
    """)

    if len(kpi) > 0 and "error" not in kpi.columns:
        r = kpi.iloc[0]
        active     = int(r.active or 0)
        crit_n     = int(r.critical_n or 0)
        high_n     = int(r.high_n or 0)
        med_n      = int(r.medium_n or 0)
        avg_risk   = float(r.avg_risk or 0)
        churned_n  = int(churned_kpi.iloc[0].churned_total) if len(churned_kpi) > 0 else 0
        wm         = worst_market.iloc[0].market if len(worst_market) > 0 else "—"
        crit_pct   = round(crit_n / active * 100, 1) if active else 0

        cols = st.columns(6)
        kpi_data = [
            ("Active Subscribers",  fmt_n(active),         "kpi-value", ""),
            ("CRITICAL Risk",       f"{fmt_n(crit_n)} ({crit_pct}%)", "kpi-crit", "Needs immediate action"),
            ("HIGH Risk",           fmt_n(high_n),          "kpi-high",  "Act this week"),
            ("Already Churned",     fmt_n(churned_n),       "kpi-value", ""),
            ("Avg Risk Score",      f"{avg_risk:.3f}",      "kpi-value", "0 = safe · 1 = certain churn"),
            ("Hottest Market",      wm,                     "kpi-value", "Most CRITICAL subscribers"),
        ]
        for col, (lbl, val, cls, note) in zip(cols, kpi_data):
            with col:
                note_html = f'<div class="kpi-down">{note}</div>' if note else ""
                st.markdown(
                    f'<div class="kpi"><div class="kpi-label">{lbl}</div>'
                    f'<div class="{cls}">{val}</div>{note_html}</div>',
                    unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    ca, cb = st.columns([3, 2])

    with ca:
        st.markdown('<div class="sec">At-Risk Subscribers by Market</div>', unsafe_allow_html=True)
        mkt = qry("""
            SELECT market,
                   SUM(CASE WHEN risk_tier='CRITICAL' THEN 1 ELSE 0 END) AS critical,
                   SUM(CASE WHEN risk_tier='HIGH'     THEN 1 ELSE 0 END) AS high
            FROM churn_risk_scores
            WHERE risk_tier IN ('CRITICAL','HIGH')
            GROUP BY market ORDER BY critical DESC
        """)
        if len(mkt) > 0 and "error" not in mkt.columns:
            fig = go.Figure()
            fig.add_trace(go.Bar(x=mkt.market, y=mkt.critical, name="CRITICAL",
                                 marker_color=RED))
            fig.add_trace(go.Bar(x=mkt.market, y=mkt.high, name="HIGH",
                                 marker_color=AMBER))
            fig.update_layout(
                barmode="stack", paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
                height=280, margin=dict(l=0,r=0,t=10,b=0), font_color=TEXT,
                legend=dict(orientation="h", y=1.08, bgcolor="rgba(0,0,0,0)"),
                xaxis=dict(gridcolor=BORDER, tickfont_color=TEXT),
                yaxis=dict(title="Subscribers", gridcolor=BORDER,
                           tickfont_color=TEXT, title_font_color=TEXT),
            )
            st.plotly_chart(fig, use_container_width=True)

    with cb:
        st.markdown('<div class="sec">Risk Tier Distribution</div>', unsafe_allow_html=True)
        tier = qry("""
            SELECT risk_tier, COUNT(*) AS n
            FROM churn_risk_scores
            GROUP BY risk_tier ORDER BY n DESC
        """)
        if len(tier) > 0 and "error" not in tier.columns:
            tier_colors = {"CRITICAL":RED,"HIGH":AMBER,"MEDIUM":INDIGO,"LOW":GREEN}
            colors = [tier_colors.get(t, NAVY) for t in tier.risk_tier]
            fig = go.Figure(go.Pie(
                labels=tier.risk_tier, values=tier.n, hole=0.52,
                marker=dict(colors=colors, line=dict(color=WHITE, width=2)),
            ))
            fig.update_layout(
                paper_bgcolor="#FFFFFF", height=280,
                margin=dict(l=0,r=0,t=10,b=0), font_color=TEXT,
                legend=dict(font_size=11, bgcolor="rgba(0,0,0,0)"),
            )
            st.plotly_chart(fig, use_container_width=True)

    cc, cd = st.columns([2, 3])

    with cc:
        st.markdown('<div class="sec">Risk by Plan Type</div>', unsafe_allow_html=True)
        plan_risk = qry("""
            SELECT plan_type,
                   ROUND(AVG(churn_risk_score),4) AS avg_risk,
                   SUM(CASE WHEN risk_tier='CRITICAL' THEN 1 ELSE 0 END) AS critical_n,
                   COUNT(*) AS total
            FROM churn_risk_scores GROUP BY plan_type ORDER BY avg_risk DESC
        """)
        if len(plan_risk) > 0 and "error" not in plan_risk.columns:
            pct = plan_risk["critical_n"] / plan_risk["total"] * 100
            colors = [RED if p > 15 else AMBER if p > 8 else INDIGO for p in pct]
            fig = go.Figure(go.Bar(
                x=plan_risk.plan_type, y=plan_risk.avg_risk,
                marker_color=colors, opacity=0.9,
                text=[f"{v:.3f}" for v in plan_risk.avg_risk],
                textposition="outside", textfont_color=TEXT,
            ))
            fig.update_layout(
                paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
                height=260, margin=dict(l=0,r=0,t=10,b=0), font_color=TEXT,
                xaxis=dict(gridcolor=BORDER, tickangle=-10, tickfont_color=TEXT),
                yaxis=dict(title="Avg Risk Score", gridcolor=BORDER,
                           tickfont_color=TEXT, title_font_color=TEXT, range=[0,1]),
            )
            st.plotly_chart(fig, use_container_width=True)

    with cd:
        st.markdown('<div class="sec">Top CRITICAL Risk Subscribers</div>', unsafe_allow_html=True)
        top = qry("""
            SELECT s.subscriber_id, c.market, c.plan_type, c.churn_segment,
                   ROUND(c.churn_risk_score,4) AS risk_score,
                   c.recency_days, ROUND(c.frequency_ratio,4) AS freq_ratio
            FROM churn_risk_scores c
            JOIN subscribers s ON c.subscriber_id = s.subscriber_id
            WHERE c.risk_tier = 'CRITICAL'
            ORDER BY c.churn_risk_score DESC LIMIT 12
        """)
        if len(top) > 0 and "error" not in top.columns:
            d = top.copy()
            d.columns = ["Subscriber","Market","Plan","Segment","Risk Score","Recency Days","Freq Ratio"]
            st.dataframe(d, use_container_width=True, hide_index=True, height=240)


# ══════════════════════════════════════════════════════════════
# TAB 3 — SUBSCRIBER SEGMENTS
# ══════════════════════════════════════════════════════════════
with tab3:
    st.markdown('<div class="sec">Churn Segment Breakdown — HIGH + CRITICAL Subscribers</div>',
                unsafe_allow_html=True)

    seg = qry("""
        SELECT churn_segment,
               COUNT(*) AS count,
               ROUND(AVG(churn_risk_score),4) AS avg_risk,
               ROUND(AVG(recency_days),1) AS avg_recency,
               ROUND(AVG(frequency_ratio),4) AS avg_freq_ratio,
               ROUND(AVG(completion_decay),4) AS avg_completion_decay
        FROM churn_risk_scores
        WHERE risk_tier IN ('CRITICAL','HIGH')
        GROUP BY churn_segment ORDER BY count DESC
    """)

    sa, sb = st.columns([2, 3])

    with sa:
        if len(seg) > 0 and "error" not in seg.columns:
            colors = [SEGMENT_COLORS.get(s, NAVY) for s in seg.churn_segment]
            fig = go.Figure(go.Bar(
                y=seg.churn_segment, x=seg["count"], orientation="h",
                marker_color=colors, opacity=0.85,
                text=[f"{v:,}" for v in seg["count"]],
                textposition="outside", textfont_color=TEXT,
            ))
            fig.update_layout(
                paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
                height=300, margin=dict(l=0,r=60,t=10,b=0), font_color=TEXT,
                xaxis=dict(title="Subscribers", gridcolor=BORDER, tickfont_color=TEXT, title_font_color=TEXT),
                yaxis=dict(gridcolor="rgba(0,0,0,0)", tickfont_color=TEXT),
            )
            st.plotly_chart(fig, use_container_width=True)

    with sb:
        if len(seg) > 0 and "error" not in seg.columns:
            d = seg.copy()
            d.columns = ["Segment","Count","Avg Risk","Avg Recency (days)","Avg Freq Ratio","Avg Completion Decay"]
            st.dataframe(d, use_container_width=True, hide_index=True)
            st.caption("Freq Ratio < 0.5 = collapsing engagement. Completion Decay < -0.15 = worsening viewing quality.")

    st.markdown('<div class="sec">Market × Segment Heatmap — Count of At-Risk Subscribers</div>',
                unsafe_allow_html=True)
    heat = qry("""
        SELECT market, churn_segment, COUNT(*) AS n
        FROM churn_risk_scores
        WHERE risk_tier IN ('CRITICAL','HIGH')
        GROUP BY market, churn_segment
    """)
    if len(heat) > 0 and "error" not in heat.columns:
        piv = heat.pivot(index="market", columns="churn_segment", values="n").fillna(0)
        fig = go.Figure(go.Heatmap(
            z=piv.values, x=piv.columns.tolist(), y=piv.index.tolist(),
            colorscale=[[0,"#EEF2FF"],[0.5,"#3B5BDB"],[1,NAVY]],
            text=[[f"{int(v)}" for v in row] for row in piv.values],
            texttemplate="%{text}", textfont_size=11,
        ))
        fig.update_layout(
            paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF", font_color=TEXT,
            height=320, margin=dict(l=0,r=0,t=10,b=0),
            xaxis=dict(tickfont_color=TEXT, tickangle=-20),
            yaxis=dict(tickfont_color=TEXT),
        )
        st.plotly_chart(fig, use_container_width=True)

    st.markdown('<div class="sec">Key Signal Summary by Segment</div>', unsafe_allow_html=True)
    sig_summary = qry("""
        SELECT churn_segment,
               ROUND(AVG(recency_days),0)           AS avg_days_silent,
               ROUND(AVG(sessions_last_7d),1)        AS avg_sessions_7d,
               ROUND(AVG(sessions_last_30d),1)       AS avg_sessions_30d,
               ROUND(AVG(genre_diversity_30d),1)     AS avg_genre_diversity,
               ROUND(AVG(completion_rate_7d),3)      AS avg_completion_7d,
               ROUND(AVG(completion_rate_30d),3)     AS avg_completion_30d
        FROM churn_risk_scores
        WHERE risk_tier IN ('CRITICAL','HIGH')
        GROUP BY churn_segment ORDER BY avg_days_silent DESC
    """)
    if len(sig_summary) > 0 and "error" not in sig_summary.columns:
        d = sig_summary.copy()
        d.columns = ["Segment","Avg Days Silent","Sessions (7d)","Sessions (30d)",
                     "Genre Diversity","Completion Rate (7d)","Completion Rate (30d)"]
        st.dataframe(d, use_container_width=True, hide_index=True)


# ══════════════════════════════════════════════════════════════
# TAB 4 — DATA EXPLORER
# ══════════════════════════════════════════════════════════════
with tab4:
    st.markdown('<div class="sec">SQL Query on Live Churn Data</div>', unsafe_allow_html=True)

    EXAMPLES = {
        "CRITICAL risk by market": (
            "SELECT market, COUNT(*) AS critical_subscribers,\n"
            "       ROUND(AVG(churn_risk_score),4) AS avg_risk\n"
            "FROM churn_risk_scores\n"
            "WHERE risk_tier = 'CRITICAL'\n"
            "GROUP BY market ORDER BY critical_subscribers DESC"
        ),
        "Segment breakdown (HIGH+CRITICAL)": (
            "SELECT churn_segment, risk_tier, COUNT(*) AS count,\n"
            "       ROUND(AVG(churn_risk_score),4) AS avg_risk\n"
            "FROM churn_risk_scores\n"
            "WHERE risk_tier IN ('CRITICAL','HIGH')\n"
            "GROUP BY churn_segment, risk_tier ORDER BY count DESC"
        ),
        "Trial subscribers at risk of not converting": (
            "SELECT s.subscriber_id, s.market, c.sessions_last_7d,\n"
            "       c.sessions_last_30d, c.churn_risk_score\n"
            "FROM churn_risk_scores c\n"
            "JOIN subscribers s ON c.subscriber_id = s.subscriber_id\n"
            "WHERE c.plan_type IN ('Trial_7day','Trial_30day')\n"
            "  AND c.sessions_last_30d < 5\n"
            "ORDER BY c.churn_risk_score DESC LIMIT 20"
        ),
        "Frequency decay — worst performers": (
            "SELECT subscriber_id, market, plan_type,\n"
            "       sessions_last_30d, sessions_last_7d,\n"
            "       ROUND(frequency_ratio,4) AS freq_ratio,\n"
            "       churn_segment\n"
            "FROM churn_risk_scores\n"
            "WHERE frequency_ratio < 0.25\n"
            "  AND sessions_last_30d >= 8\n"
            "ORDER BY frequency_ratio ASC LIMIT 20"
        ),
        "Subscribers by market and plan type": (
            "SELECT market, plan_type, COUNT(*) AS total,\n"
            "       SUM(CASE WHEN is_churned THEN 1 ELSE 0 END) AS churned\n"
            "FROM subscribers\n"
            "GROUP BY market, plan_type ORDER BY market, total DESC"
        ),
        "Top viewed titles by at-risk subscribers": (
            "SELECT t.title_name, t.genre, COUNT(*) AS sessions,\n"
            "       ROUND(AVG(v.watch_time_mins),1) AS avg_watch_mins\n"
            "FROM viewing_history v\n"
            "JOIN titles t ON v.title_id = t.title_id\n"
            "JOIN churn_risk_scores c ON v.subscriber_id = c.subscriber_id\n"
            "WHERE c.risk_tier IN ('CRITICAL','HIGH')\n"
            "  AND v.session_date >= DATE '2026-05-15'\n"
            "GROUP BY t.title_name, t.genre ORDER BY sessions DESC LIMIT 15"
        ),
    }

    ex = st.selectbox("Load example query", ["Write your own"] + list(EXAMPLES.keys()))
    sql_default = EXAMPLES.get(ex, "") if ex != "Write your own" else ""
    sql_in = st.text_area("SQL", value=sql_default, height=160,
                          placeholder="SELECT ... FROM churn_risk_scores WHERE ...")

    if st.button("Run Query", type="primary"):
        if sql_in.strip():
            with st.spinner("Querying..."):
                res = qry(sql_in.strip())
            if "error" in res.columns:
                st.error(f"Query error: {res['error'].iloc[0]}")
            elif len(res) == 0:
                st.info("No rows returned.")
            else:
                st.success(f"{len(res):,} rows")
                st.dataframe(res, use_container_width=True, hide_index=True)
                st.download_button("Download CSV",
                                   res.to_csv(index=False).encode("utf-8"),
                                   "churn_data.csv", "text/csv")

    st.markdown('<div class="sec">Schema Reference</div>', unsafe_allow_html=True)
    schema = {
        "subscribers (20K rows)":
            ["subscriber_id PK","market","plan_type","subscriber_segment",
             "signup_date","last_watch_date","total_watch_sessions",
             "is_churned BOOLEAN","churn_date"],
        "churn_risk_scores (20K rows)":
            ["subscriber_id","computed_date","recency_days","sessions_last_7d",
             "sessions_last_30d","frequency_ratio","completion_rate_30d",
             "completion_decay","churn_risk_score","risk_tier","churn_segment"],
        "viewing_history (~120K rows)":
            ["session_id","subscriber_id","title_id","genre",
             "session_date","watch_time_mins","completed","market"],
        "subscription_events (~60K rows)":
            ["event_id","subscriber_id","event_date","event_type",
             "plan_from","plan_to","market"],
        "titles (60 rows)":
            ["title_id PK","title_name","genre","format",
             "total_episodes","release_date","primary_market","strength"],
    }
    cols3 = st.columns(3)
    for idx, (tbl, cols) in enumerate(schema.items()):
        rows_html = "".join(
            f'<div style="color:#64748B;font-size:11px;font-family:monospace;padding:1px 0;">{c}</div>'
            for c in cols)
        with cols3[idx % 3]:
            st.markdown(
                f'<div style="background:#fff;border:1px solid #E2E8F0;border-radius:6px;'
                f'padding:12px;margin-bottom:10px;">'
                f'<div style="color:#003087;font-size:12px;font-weight:700;'
                f'margin-bottom:6px;">{tbl}</div>{rows_html}</div>',
                unsafe_allow_html=True)
