"""
===========================================================
Natural Language to SQL Agent
Elegant Streamlit UI  (backend logic unchanged)
===========================================================
"""

import html
from datetime import datetime

import streamlit as st

from config import (
    APP_NAME,
    APP_DESCRIPTION,
    AVAILABLE_MODELS,
    DEFAULT_MODEL,
    PAGE_TITLE,
    PAGE_ICON,
    LAYOUT,
    CHAT_PLACEHOLDER,
    WELCOME_MESSAGE,
)
from ai_agent import generate_sql, explain_sql
from database import (
    execute_query,
    load_custom_file_to_sqlite,
    get_tables,
    preview_table,
    table_info,
)

# ===========================================================
# Page configuration
# ===========================================================

st.set_page_config(
    page_title=PAGE_TITLE,
    page_icon=PAGE_ICON,
    layout=LAYOUT,
    initial_sidebar_state="expanded",
)

# ===========================================================
# Styling
# ===========================================================

STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root{
    --bg:#0B1020;
    --surface:#111729;
    --surface-2:#161D33;
    --border:#252E48;
    --text:#E6E9F2;
    --muted:#8A94B2;
    --accent:#818CF8;
    --accent-2:#22D3EE;
    --ok:#34D399;
    --warn:#FBBF24;
    --err:#F87171;
}

html, body, [class*="css"], .stApp{
    font-family:'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif;
}
.stApp{ background: var(--bg); }

/* hide default chrome */
#MainMenu, footer{ visibility:hidden; }
header[data-testid="stHeader"]{ background:transparent; }

.block-container{
    max-width:1120px;
    padding-top:2.2rem;
    padding-bottom:6rem;
}

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"]{
    background: var(--surface);
    border-right:1px solid var(--border);
}
section[data-testid="stSidebar"] .block-container{ padding-top:1.5rem; }

.brand{
    display:flex; align-items:center; gap:.7rem;
    margin-bottom:1.2rem;
}
.brand-mark{
    width:38px; height:38px; border-radius:11px;
    background:linear-gradient(135deg,var(--accent),var(--accent-2));
    display:flex; align-items:center; justify-content:center;
    font-weight:700; color:#0B1020; font-size:.95rem;
}
.brand-name{ font-weight:600; font-size:1rem; color:var(--text); line-height:1.15; }
.brand-sub{ font-size:.72rem; color:var(--muted); }

.side-label{
    font-size:.7rem; letter-spacing:.12em; text-transform:uppercase;
    color:var(--muted); margin:1.3rem 0 .45rem 0; font-weight:600;
}

/* ---------- Hero ---------- */
.hero{
    position:relative;
    padding:2rem 2.2rem;
    border-radius:20px;
    border:1px solid var(--border);
    background:
        radial-gradient(900px 260px at 0% 0%, rgba(129,140,248,.18), transparent 60%),
        radial-gradient(700px 240px at 100% 100%, rgba(34,211,238,.10), transparent 60%),
        var(--surface);
    margin-bottom:1.1rem;
}
.eyebrow{
    font-size:.72rem; letter-spacing:.16em; text-transform:uppercase;
    color:var(--accent); font-weight:600; margin-bottom:.55rem;
}
.hero h1{
    margin:0; padding:0; font-size:2.1rem; font-weight:700; letter-spacing:-.02em;
    background:linear-gradient(90deg,#FFFFFF,#B7BEFF);
    -webkit-background-clip:text; background-clip:text; color:transparent;
}
.hero p{ color:var(--muted); margin:.5rem 0 1rem 0; font-size:1rem; max-width:680px; }

.pill{
    display:inline-block; padding:.22rem .7rem; margin:0 .4rem .3rem 0;
    border-radius:999px; font-size:.74rem; font-weight:500;
    color:var(--text); background:rgba(129,140,248,.12);
    border:1px solid rgba(129,140,248,.30);
}

/* ---------- Status cards ---------- */
.stat{
    border:1px solid var(--border); border-radius:14px;
    background:var(--surface); padding:.8rem 1rem;
}
.stat-label{ font-size:.68rem; letter-spacing:.12em; text-transform:uppercase; color:var(--muted); }
.stat-value{ font-size:.95rem; font-weight:600; color:var(--text); margin-top:.15rem; word-break:break-word; }
.dot{ display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:.45rem; }
.dot.ok{ background:var(--ok); box-shadow:0 0 8px rgba(52,211,153,.6); }
.dot.warn{ background:var(--warn); box-shadow:0 0 8px rgba(251,191,36,.5); }

/* ---------- Tabs ---------- */
.stTabs [data-baseweb="tab-list"]{ gap:.4rem; border-bottom:1px solid var(--border); }
.stTabs [data-baseweb="tab"]{
    height:42px; padding:0 1rem; background:transparent;
    color:var(--muted); font-weight:500;
}
.stTabs [aria-selected="true"]{ color:var(--text) !important; }
.stTabs [data-baseweb="tab-highlight"]{ background:var(--accent); height:2px; }

/* ---------- Section titles ---------- */
.section-title{ font-size:1.05rem; font-weight:600; color:var(--text); margin:.4rem 0 .15rem 0; }
.section-sub{ font-size:.85rem; color:var(--muted); margin-bottom:.8rem; }

/* ---------- Metrics ---------- */
div[data-testid="stMetric"]{
    border:1px solid var(--border); background:var(--surface);
    padding:.9rem 1.1rem; border-radius:14px;
}
div[data-testid="stMetricLabel"]{ color:var(--muted); }

/* ---------- Column chips ---------- */
.chip{
    display:inline-block; margin:0 .4rem .45rem 0; padding:.25rem .65rem;
    border-radius:8px; background:var(--surface-2); border:1px solid var(--border);
    font-family:'JetBrains Mono', monospace; font-size:.78rem; color:#C7CCE6;
}

/* ---------- Buttons ---------- */
.stButton > button, .stDownloadButton > button{
    border-radius:12px; border:1px solid var(--border);
    background:var(--surface); color:var(--text);
    min-height:44px; font-weight:500; transition:all .15s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover{
    border-color:var(--accent); color:#FFFFFF;
    background:rgba(129,140,248,.10);
}
.suggest .stButton > button{
    text-align:left; justify-content:flex-start; width:100%;
    font-weight:400; color:#C7CCE6;
}

/* ---------- Chat ---------- */
div[data-testid="stChatMessage"]{
    background:var(--surface); border:1px solid var(--border);
    border-radius:16px; padding:1rem 1.2rem; margin-bottom:.9rem;
}
div[data-testid="stChatInput"]{
    border-radius:14px; border:1px solid var(--border);
}

/* ---------- Code / dataframes / inputs ---------- */
.stCodeBlock, pre{ border-radius:12px !important; }
div[data-testid="stDataFrame"]{
    border:1px solid var(--border); border-radius:12px; overflow:hidden;
}
div[data-baseweb="select"] > div, .stTextInput input{
    border-radius:10px !important; background:var(--surface-2) !important;
    border-color:var(--border) !important;
}
div[data-testid="stExpander"]{
    border:1px solid var(--border); border-radius:12px; background:var(--surface);
}
hr{ border-color:var(--border); }

.footer{
    text-align:center; color:var(--muted); font-size:.78rem;
    margin-top:2.5rem; padding-top:1rem; border-top:1px solid var(--border);
}
</style>
"""

st.markdown(STYLE, unsafe_allow_html=True)

# ===========================================================
# Session state
# ===========================================================

defaults = {
    "messages": [],
    "active_db": None,          # None = default company.db
    "uploaded_file_name": None,
    "selected_table": None,
    "query_history": [],        # list of dicts: time, question, sql
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ===========================================================
# Helpers
# ===========================================================


def esc(value):
    return html.escape(str(value))


def build_suggestions(table, columns):
    """Context-aware example questions for the selected table."""
    suggestions = [
        f"Show all records from {table}",
        f"Count total records in {table}",
    ]
    for column in columns:
        col = column.lower()
        if "name" in col:
            suggestions.append(f"Show only the {column} column")
        if "department" in col or "category" in col:
            suggestions.append(f"Group records by {column}")
        if "salary" in col or "amount" in col:
            suggestions.append(f"Find average {column}")
            suggestions.append(f"Show records where {column} is greater than 50000")
        if "price" in col:
            suggestions.append(f"Find maximum {column}")
        if "age" in col:
            suggestions.append(f"Show records where {column} is greater than 30")
        if "date" in col:
            suggestions.append(f"Sort records by {column}")
    return list(dict.fromkeys(suggestions))[:6]


def is_read_only(sql):
    """The agent is read-only: only SELECT / WITH queries are executed."""
    cleaned = (sql or "").strip().lstrip("(").strip().lower()
    return cleaned.startswith(("select", "with"))


def render_response(sql, result, error, explanation, key):
    """Results / SQL / Explanation tabs for one assistant answer."""
    if error:
        st.error(error)

    if sql is None:
        return

    tab_results, tab_sql, tab_explain = st.tabs(["Results", "SQL", "Explanation"])

    with tab_results:
        if result is None:
            st.info("The query was not executed.")
        elif result.empty:
            st.warning("No matching records found.")
        else:
            st.caption(f"{len(result):,} rows  ·  {len(result.columns)} columns")
            st.dataframe(result, use_container_width=True)
            csv = result.to_csv(index=False).encode("utf-8")
            st.download_button(
                "Download as CSV",
                csv,
                f"query_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                "text/csv",
                key=f"dl_{key}",
            )

    with tab_sql:
        st.code(sql, language="sql")

    with tab_explain:
        st.write(explanation or "No explanation available.")


def run_pipeline(question, model, api_key, db):
    """Generate SQL, execute it and explain it. Returns a message dict."""
    sql, result, error, explanation = None, None, None, ""

    with st.status("Generating SQL with Gemini…", expanded=False) as status:
        try:
            sql = generate_sql(
                question=question,
                model_name=model,
                api_key=api_key,
                db_path=db,
            )
        except Exception as e:
            status.update(label="Could not generate SQL", state="error")
            return {
                "role": "assistant", "sql": None, "result": None,
                "error": f"Failed to generate SQL: {e}", "explanation": "",
            }

        if not is_read_only(sql):
            error = (
                "Only read-only queries (SELECT) are executed. "
                "Please rephrase your request as a question about the data."
            )
        else:
            status.update(label="Running query…")
            try:
                result = execute_query(sql, db_path=db)
            except Exception as e:
                error = f"Database execution failed: {e}"

        status.update(label="Explaining query…")
        try:
            explanation = explain_sql(
                sql_query=sql, model_name=model, api_key=api_key
            )
        except Exception:
            explanation = "Explanation could not be generated."

        status.update(
            label="Done" if not error else "Finished with an error",
            state="complete" if not error else "error",
        )

    return {
        "role": "assistant", "sql": sql, "result": result,
        "error": error, "explanation": explanation,
    }


# ===========================================================
# Sidebar
# ===========================================================

with st.sidebar:
    st.markdown(
        """
        <div class="brand">
            <div class="brand-mark">SQL</div>
            <div>
                <div class="brand-name">NL → SQL Agent</div>
                <div class="brand-sub">Powered by Gemini</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ---- Connection ----
    st.markdown('<div class="side-label">Connection</div>', unsafe_allow_html=True)
    api_key = st.text_input(
        "Gemini API key",
        type="password",
        placeholder="Paste your API key",
    )
    selected_model = st.selectbox(
        "Model",
        AVAILABLE_MODELS,
        index=AVAILABLE_MODELS.index(DEFAULT_MODEL),
    )

    # ---- Data ----
    st.markdown('<div class="side-label">Data source</div>', unsafe_allow_html=True)
    uploaded_file = st.file_uploader(
        "Upload CSV, Excel or SQLite",
        type=["csv", "xlsx", "xls", "db", "sqlite", "sqlite3"],
        key="dataset_uploader",
    )

    # Only process a NEW upload (avoids an endless rerun loop).
    if uploaded_file is not None and (
        uploaded_file.name != st.session_state.uploaded_file_name
    ):
        try:
            target_db = "data/uploaded.db"
            msg = load_custom_file_to_sqlite(uploaded_file, target_db=target_db)
            st.session_state.active_db = target_db
            st.session_state.uploaded_file_name = uploaded_file.name
            for key in ["selected_table", "table_preview"]:
                if key in st.session_state:
                    del st.session_state[key]
            st.success(msg)
            st.rerun()
        except Exception as e:
            st.error(f"Failed to process file: {e}")

    if st.session_state.active_db:
        if st.button("Reset to default database", use_container_width=True):
            st.session_state.active_db = None
            st.session_state.uploaded_file_name = None
            for key in ["table_preview", "selected_table"]:
                if key in st.session_state:
                    del st.session_state[key]
            st.rerun()

    # ---- Session ----
    st.markdown('<div class="side-label">Session</div>', unsafe_allow_html=True)
    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.query_history = []
        st.rerun()

    with st.expander("About this project"):
        st.write(
            "Converts plain-English questions into SQL using Google Gemini "
            "and LangChain, runs them on SQLite, and explains the result. "
            "Supports CSV, Excel and SQLite uploads with CSV export of results."
        )

# ===========================================================
# Active database context
# ===========================================================

if st.session_state.active_db:
    current_db = st.session_state.active_db
    current_db_name = st.session_state.uploaded_file_name
else:
    current_db = None
    current_db_name = "Default Company Database"

tables, explorer_error = [], None
try:
    tables = get_tables(current_db)
    if tables and st.session_state.selected_table not in tables:
        st.session_state.selected_table = tables[0]
except Exception as e:
    explorer_error = e

# ===========================================================
# Hero + status
# ===========================================================

st.markdown(
    f"""
    <div class="hero">
        <div class="eyebrow">AI · Natural language to SQL</div>
        <h1>{esc(APP_NAME)}</h1>
        <p>{esc(APP_DESCRIPTION)}</p>
        <span class="pill">Google Gemini</span>
        <span class="pill">LangChain</span>
        <span class="pill">SQLite</span>
        <span class="pill">Streamlit</span>
    </div>
    """,
    unsafe_allow_html=True,
)

s1, s2, s3 = st.columns(3)
with s1:
    st.markdown(
        f'<div class="stat"><div class="stat-label">Database</div>'
        f'<div class="stat-value">{esc(current_db_name)}</div></div>',
        unsafe_allow_html=True,
    )
with s2:
    st.markdown(
        f'<div class="stat"><div class="stat-label">Model</div>'
        f'<div class="stat-value">{esc(selected_model)}</div></div>',
        unsafe_allow_html=True,
    )
with s3:
    dot, label = ("ok", "Connected") if api_key else ("warn", "API key required")
    st.markdown(
        f'<div class="stat"><div class="stat-label">Gemini</div>'
        f'<div class="stat-value"><span class="dot {dot}"></span>{label}</div></div>',
        unsafe_allow_html=True,
    )

st.write("")

# ===========================================================
# Input (pinned to bottom) + pending question from suggestion click
# ===========================================================

typed_question = st.chat_input(CHAT_PLACEHOLDER)
pending_question = st.session_state.pop("pending_question", None)
question = pending_question or typed_question

# ===========================================================
# Tabs
# ===========================================================

tab_ask, tab_explorer, tab_history = st.tabs(
    ["Ask", "Database Explorer", "Query History"]
)

# -----------------------------------------------------------
# Ask
# -----------------------------------------------------------
with tab_ask:
    if len(st.session_state.messages) == 0 and not question:
        st.markdown(
            '<div class="section-title">Ask your data anything</div>'
            f'<div class="section-sub">{esc(WELCOME_MESSAGE)}</div>',
            unsafe_allow_html=True,
        )

        if tables:
            selected = st.session_state.selected_table
            try:
                _, cols = table_info(selected, current_db)
                suggestions = build_suggestions(selected, cols)
            except Exception:
                suggestions = []

            if suggestions:
                st.markdown(
                    f'<div class="section-sub">Try one of these on '
                    f'<b>{esc(selected)}</b>:</div>',
                    unsafe_allow_html=True,
                )
                st.markdown('<div class="suggest">', unsafe_allow_html=True)
                grid = st.columns(2)
                for i, text in enumerate(suggestions):
                    with grid[i % 2]:
                        if st.button(text, key=f"suggest_{i}", use_container_width=True):
                            st.session_state.pending_question = text
                            st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)

    # ---- Conversation history ----
    for idx, message in enumerate(st.session_state.messages):
        if message["role"] == "user":
            with st.chat_message("user"):
                st.write(message["content"])
        else:
            with st.chat_message("assistant"):
                render_response(
                    message.get("sql"),
                    message.get("result"),
                    message.get("error"),
                    message.get("explanation"),
                    key=f"hist_{idx}",
                )

    # ---- New question ----
    if question:
        if not api_key:
            st.warning("Please enter your Gemini API key in the sidebar to continue.")
        else:
            st.session_state.messages.append({"role": "user", "content": question})
            with st.chat_message("user"):
                st.write(question)

            with st.chat_message("assistant"):
                response = run_pipeline(
                    question, selected_model, api_key, st.session_state.active_db
                )
                render_response(
                    response["sql"],
                    response["result"],
                    response["error"],
                    response["explanation"],
                    key=f"new_{len(st.session_state.messages)}",
                )

            st.session_state.messages.append(response)
            if response["sql"]:
                st.session_state.query_history.append(
                    {
                        "time": datetime.now().strftime("%d %b %Y, %H:%M:%S"),
                        "question": question,
                        "sql": response["sql"],
                    }
                )

# -----------------------------------------------------------
# Database Explorer
# -----------------------------------------------------------
with tab_explorer:
    st.markdown(
        '<div class="section-title">Database Explorer</div>'
        '<div class="section-sub">Browse tables, columns and sample rows '
        "of the active database.</div>",
        unsafe_allow_html=True,
    )

    if explorer_error:
        st.error(f"Unable to load database explorer.\n\n{explorer_error}")
    elif not tables:
        st.warning("No tables found in the database.")
    else:
        table = st.selectbox(
            "Table",
            tables,
            index=tables.index(st.session_state.selected_table),
        )
        st.session_state.selected_table = table

        try:
            rows, columns = table_info(table, current_db)

            m1, m2, m3 = st.columns(3)
            m1.metric("Tables", len(tables))
            m2.metric("Rows", f"{int(rows):,}")
            m3.metric("Columns", len(columns))

            st.markdown(
                '<div class="section-title" style="margin-top:1.1rem">Columns</div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                "".join(f'<span class="chip">{esc(c)}</span>' for c in columns),
                unsafe_allow_html=True,
            )

            st.markdown(
                '<div class="section-title" style="margin-top:.8rem">Preview</div>',
                unsafe_allow_html=True,
            )
            st.dataframe(
                preview_table(table, current_db),
                use_container_width=True,
                height=360,
            )
            st.caption("Showing the first 100 rows.")
        except Exception as e:
            st.error(f"Unable to load table details.\n\n{e}")

# -----------------------------------------------------------
# Query History
# -----------------------------------------------------------
with tab_history:
    st.markdown(
        '<div class="section-title">Query History</div>'
        '<div class="section-sub">Every SQL query generated in this session.</div>',
        unsafe_allow_html=True,
    )

    if not st.session_state.query_history:
        st.info("No queries yet. Ask a question to get started.")
    else:
        for item in reversed(st.session_state.query_history):
            with st.expander(f"{item['time']}  ·  {item['question']}"):
                st.code(item["sql"], language="sql")

# ===========================================================
# Footer
# ===========================================================

st.markdown(
    '<div class="footer">Natural Language to SQL Agent · '
    "Google Gemini · LangChain · Streamlit · v1.0</div>",
    unsafe_allow_html=True,
)
