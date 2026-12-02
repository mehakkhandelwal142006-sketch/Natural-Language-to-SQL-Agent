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

import base64

# ===========================================================
# Theme (light / dark)
# ===========================================================

PALETTE = {
    "dark": {
        "bg": "#0B1020", "surface": "#111729", "surface-2": "#161D33",
        "border": "#252E48", "text": "#E6E9F2", "muted": "#8A94B2",
        "accent": "#818CF8", "accent-2": "#22D3EE",
        "ok": "#34D399", "warn": "#FBBF24",
        "h1-from": "#FFFFFF", "h1-to": "#B7BEFF", "chip-text": "#C7CCE6",
        "glow-1": "rgba(129,140,248,.18)", "glow-2": "rgba(34,211,238,.10)",
        "on-accent": "#0B1020", "hover": "rgba(129,140,248,.10)",
        "pill-bg": "rgba(129,140,248,.12)", "pill-border": "rgba(129,140,248,.30)",
        "shadow": "none",
    },
    "light": {
        "bg": "#F5F6FB", "surface": "#FFFFFF", "surface-2": "#EEF0F8",
        "border": "#E0E4F0", "text": "#161B2E", "muted": "#5D6685",
        "accent": "#4F46E5", "accent-2": "#0891B2",
        "ok": "#059669", "warn": "#D97706",
        "h1-from": "#161B2E", "h1-to": "#4F46E5", "chip-text": "#3B4468",
        "glow-1": "rgba(79,70,229,.10)", "glow-2": "rgba(8,145,178,.08)",
        "on-accent": "#FFFFFF", "hover": "rgba(79,70,229,.07)",
        "pill-bg": "rgba(79,70,229,.08)", "pill-border": "rgba(79,70,229,.25)",
        "shadow": "0 1px 2px rgba(20,27,60,.06), 0 10px 28px rgba(20,27,60,.06)",
    },
}

theme = "dark" if st.session_state.get("dark_mode", True) else "light"
P = PALETTE[theme]

st.session_state["_theme"] = theme


def hero_art(p):
    """Original illustration: question -> SQL -> result table."""
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 240" fill="none">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="{p['accent']}"/><stop offset="1" stop-color="{p['accent-2']}"/>
</linearGradient></defs>
<rect x="1" y="1" width="358" height="238" rx="20" fill="{p['surface-2']}" stroke="{p['border']}"/>
<rect x="22" y="22" width="190" height="46" rx="14" fill="url(#g)"/>
<rect x="38" y="36" width="122" height="7" rx="3.5" fill="{p['on-accent']}" opacity=".95"/>
<rect x="38" y="50" width="82" height="7" rx="3.5" fill="{p['on-accent']}" opacity=".6"/>
<ellipse cx="304" cy="32" rx="26" ry="9" fill="url(#g)"/>
<path d="M278 32 v24 c0 5 12 9 26 9 s26-4 26-9 v-24" fill="url(#g)" opacity=".35"/>
<path d="M278 44 c0 5 12 9 26 9 s26-4 26-9" stroke="url(#g)" stroke-width="1.5" opacity=".8"/>
<path d="M117 68 C117 92 132 116 152 116" stroke="url(#g)" stroke-width="2" stroke-dasharray="4 5" stroke-linecap="round"/>
<circle cx="152" cy="116" r="4.5" fill="{p['accent-2']}"/>
<rect x="152" y="86" width="186" height="64" rx="12" fill="{p['surface']}" stroke="{p['border']}"/>
<rect x="168" y="100" width="34" height="7" rx="3.5" fill="{p['accent']}"/>
<rect x="208" y="100" width="64" height="7" rx="3.5" fill="{p['muted']}" opacity=".45"/>
<rect x="168" y="116" width="26" height="7" rx="3.5" fill="{p['accent']}"/>
<rect x="200" y="116" width="50" height="7" rx="3.5" fill="{p['accent-2']}"/>
<rect x="168" y="132" width="40" height="7" rx="3.5" fill="{p['accent']}"/>
<rect x="214" y="132" width="72" height="7" rx="3.5" fill="{p['muted']}" opacity=".45"/>
<rect x="22" y="164" width="316" height="56" rx="12" fill="{p['surface']}" stroke="{p['border']}"/>
<rect x="32" y="172" width="296" height="11" rx="5.5" fill="url(#g)" opacity=".9"/>
<rect x="32" y="190" width="70" height="6" rx="3" fill="{p['muted']}" opacity=".45"/>
<rect x="130" y="190" width="90" height="6" rx="3" fill="{p['muted']}" opacity=".45"/>
<rect x="250" y="190" width="60" height="6" rx="3" fill="{p['muted']}" opacity=".45"/>
<rect x="32" y="204" width="90" height="6" rx="3" fill="{p['muted']}" opacity=".3"/>
<rect x="130" y="204" width="60" height="6" rx="3" fill="{p['muted']}" opacity=".3"/>
<rect x="250" y="204" width="76" height="6" rx="3" fill="{p['muted']}" opacity=".3"/>
</svg>"""
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


# ===========================================================
# Styling
# ===========================================================

STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root{ __VARS__ }

html, body, [class*="css"], .stApp{
    font-family:'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif;
}
.stApp{ background: var(--bg); color: var(--text); }

/* hide default chrome */
#MainMenu, footer{ visibility:hidden; }
header[data-testid="stHeader"]{ background:transparent; }
[data-testid="stBottom"] > div{ background: var(--bg); }

/* native text follows the theme */
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li,
[data-testid="stWidgetLabel"] p,
[data-testid="stMetricValue"],
[data-testid="stExpander"] summary p,
.stTabs [data-baseweb="tab"] p{ color: var(--text); }
[data-testid="stCaptionContainer"], [data-testid="stMetricLabel"] p{ color: var(--muted); }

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

.brand{ display:flex; align-items:center; gap:.7rem; margin-bottom:1.2rem; }
.brand-mark{
    width:38px; height:38px; border-radius:11px;
    background:linear-gradient(135deg,var(--accent),var(--accent-2));
    display:flex; align-items:center; justify-content:center;
    font-weight:700; color:var(--on-accent); font-size:.95rem;
}
.brand-name{ font-weight:600; font-size:1rem; color:var(--text); line-height:1.15; }
.brand-sub{ font-size:.72rem; color:var(--muted); }

.side-label{
    font-size:.7rem; letter-spacing:.12em; text-transform:uppercase;
    color:var(--muted); margin:1.3rem 0 .45rem 0; font-weight:600;
}

/* ---------- Hero ---------- */
.hero{
    display:flex; align-items:center; justify-content:space-between; gap:2rem;
    padding:2rem 2.2rem;
    border-radius:20px;
    border:1px solid var(--border);
    box-shadow: var(--shadow);
    background:
        radial-gradient(900px 260px at 0% 0%, var(--glow-1), transparent 60%),
        radial-gradient(700px 240px at 100% 100%, var(--glow-2), transparent 60%),
        var(--surface);
    margin-bottom:1.1rem;
}
.hero-text{ flex:1; min-width:0; }
.hero-art{ flex:0 0 300px; }
.hero-art img{ width:100%; display:block; border-radius:20px; box-shadow: var(--shadow); }
@media (max-width: 860px){ .hero-art{ display:none; } }

.eyebrow{
    font-size:.72rem; letter-spacing:.16em; text-transform:uppercase;
    color:var(--accent); font-weight:600; margin-bottom:.55rem;
}
.hero h1{
    margin:0; padding:0; font-size:2.1rem; font-weight:700; letter-spacing:-.02em;
    background:linear-gradient(90deg,var(--h1-from),var(--h1-to));
    -webkit-background-clip:text; background-clip:text; color:transparent;
}
.hero p.tagline{ color:var(--muted); margin:.5rem 0 1rem 0; font-size:1rem; max-width:560px; }

.pill{
    display:inline-block; padding:.22rem .7rem; margin:0 .4rem .3rem 0;
    border-radius:999px; font-size:.74rem; font-weight:500;
    color:var(--text); background:var(--pill-bg);
    border:1px solid var(--pill-border);
}

/* ---------- Status cards ---------- */
.stat{
    border:1px solid var(--border); border-radius:14px;
    background:var(--surface); padding:.8rem 1rem; box-shadow: var(--shadow);
}
.stat-label{ font-size:.68rem; letter-spacing:.12em; text-transform:uppercase; color:var(--muted); }
.stat-value{ font-size:.95rem; font-weight:600; color:var(--text); margin-top:.15rem; word-break:break-word; }
.dot{ display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:.45rem; }
.dot.ok{ background:var(--ok); box-shadow:0 0 8px var(--ok); }
.dot.warn{ background:var(--warn); box-shadow:0 0 8px var(--warn); }

/* ---------- Tabs ---------- */
.stTabs [data-baseweb="tab-list"]{ gap:.4rem; border-bottom:1px solid var(--border); }
.stTabs [data-baseweb="tab"]{
    height:42px; padding:0 1rem; background:transparent; font-weight:500;
}
.stTabs [data-baseweb="tab"] p{ color:var(--muted); }
.stTabs [aria-selected="true"] p{ color:var(--text) !important; }
.stTabs [data-baseweb="tab-highlight"]{ background:var(--accent); height:2px; }

/* ---------- Section titles ---------- */
.section-title{ font-size:1.05rem; font-weight:600; color:var(--text); margin:.4rem 0 .15rem 0; }
.section-sub{ font-size:.85rem; color:var(--muted); margin-bottom:.8rem; }

/* ---------- Metrics ---------- */
div[data-testid="stMetric"]{
    border:1px solid var(--border); background:var(--surface);
    padding:.9rem 1.1rem; border-radius:14px; box-shadow: var(--shadow);
}

/* ---------- Column chips ---------- */
.chip{
    display:inline-block; margin:0 .4rem .45rem 0; padding:.25rem .65rem;
    border-radius:8px; background:var(--surface-2); border:1px solid var(--border);
    font-family:'JetBrains Mono', monospace; font-size:.78rem; color:var(--chip-text);
}

/* ---------- Buttons ---------- */
.stButton > button, .stDownloadButton > button{
    border-radius:12px; border:1px solid var(--border);
    background:var(--surface); color:var(--text);
    min-height:44px; font-weight:500; transition:all .15s ease;
}
.stButton > button p, .stDownloadButton > button p{ color:inherit; }
.stButton > button:hover, .stDownloadButton > button:hover{
    border-color:var(--accent); color:var(--accent);
    background:var(--hover);
}
.suggest .stButton > button{
    text-align:left; justify-content:flex-start; width:100%;
    font-weight:400; color:var(--chip-text);
}

/* ---------- Chat ---------- */
div[data-testid="stChatMessage"]{
    background:var(--surface); border:1px solid var(--border);
    border-radius:16px; padding:1rem 1.2rem; margin-bottom:.9rem;
    box-shadow: var(--shadow);
}
div[data-testid="stChatInput"]{ border-radius:14px; border:1px solid var(--border); }
div[data-testid="stChatInput"] textarea{ color:var(--text); }

/* ---------- Code / dataframes / inputs ---------- */
.stCodeBlock, pre{ border-radius:12px !important; }
div[data-testid="stCode"] pre, .stCodeBlock pre{ background:var(--surface-2) !important; }
div[data-testid="stDataFrame"]{
    border:1px solid var(--border); border-radius:12px; overflow:hidden;
}
div[data-baseweb="select"] > div, .stTextInput input{
    border-radius:10px !important; background:var(--surface-2) !important;
    border-color:var(--border) !important; color:var(--text) !important;
}
[data-testid="stFileUploaderDropzone"]{
    background:var(--surface-2); border:1px dashed var(--border); border-radius:12px;
}
[data-testid="stFileUploaderDropzone"] *{ color:var(--muted); }
div[data-testid="stExpander"]{
    border:1px solid var(--border); border-radius:12px; background:var(--surface);
}
hr{ border-color:var(--border); }

.footer{
    text-align:center; color:var(--muted); font-size:.78rem;
    margin-top:2.5rem; padding-top:1rem; border-top:1px solid var(--border);
}

/* ---------- Native widgets follow the chosen theme ---------- */
.stTextInput [data-baseweb="input"], .stTextInput [data-baseweb="base-input"],
.stSelectbox [data-baseweb="select"] > div{
    background:var(--surface-2) !important; border:1px solid var(--border) !important;
    border-radius:10px !important;
}
.stTextInput input, .stSelectbox [data-baseweb="select"] *{
    color:var(--text) !important; -webkit-text-fill-color:var(--text) !important;
    background:transparent !important;
}
.stTextInput input::placeholder{ color:var(--muted) !important; -webkit-text-fill-color:var(--muted) !important; opacity:.8; }
.stTextInput button, .stSelectbox svg{ color:var(--muted) !important; fill:var(--muted) !important; background:transparent !important; }
div[data-baseweb="popover"] > div, div[data-baseweb="popover"] ul,
div[data-baseweb="menu"]{ background:var(--surface) !important; color:var(--text) !important; border:1px solid var(--border); border-radius:12px; }
div[data-baseweb="popover"] li{ color:var(--text) !important; background:transparent !important; }
div[data-baseweb="popover"] li:hover, div[data-baseweb="popover"] li[aria-selected="true"]{ background:var(--hover) !important; }

[data-testid="stFileUploaderDropzone"] button{
    background:var(--surface) !important; color:var(--text) !important;
    border:1px solid var(--border) !important; border-radius:10px !important;
}
[data-testid="stFileUploaderDropzone"] small{ color:var(--muted) !important; }

div[data-testid="stChatInput"], div[data-testid="stChatInput"] > div{
    background:var(--surface) !important; border-color:var(--border) !important;
}
div[data-testid="stChatInput"] textarea{
    background:transparent !important; color:var(--text) !important;
    -webkit-text-fill-color:var(--text) !important;
}
div[data-testid="stChatInput"] textarea::placeholder{ color:var(--muted) !important; -webkit-text-fill-color:var(--muted) !important; }
div[data-testid="stChatInput"] button{ background:var(--surface-2) !important; color:var(--accent) !important; }

div[data-testid="stExpander"] details, div[data-testid="stExpander"] summary{
    background:var(--surface) !important; color:var(--text) !important; border-radius:12px;
}
div[data-testid="stExpander"] summary:hover{ background:var(--hover) !important; }
div[data-testid="stStatus"], div[data-testid="stStatusWidget"]{ background:var(--surface) !important; border-color:var(--border) !important; color:var(--text); }
[data-testid="stToggle"] p{ color:var(--text); }
div[data-testid="stAlert"] p{ color:var(--text); }

/* test-id based selectors (newer Streamlit builds) */
[data-testid="stTextInputRootElement"], [data-testid="stSelectbox"] [data-baseweb="select"] > div{
    background:var(--surface-2) !important; border:1px solid var(--border) !important; border-radius:10px !important;
}
[data-testid="stTextInputRootElement"] input, [data-testid="stSelectbox"] [data-baseweb="select"] *{
    color:var(--text) !important; -webkit-text-fill-color:var(--text) !important; background:transparent !important;
}
[data-testid="stTextInputRootElement"] button, [data-testid="stSelectbox"] svg{
    color:var(--muted) !important; fill:var(--muted) !important; background:transparent !important;
}

[data-testid="stSelectbox"] div:has(> input){
    background:var(--surface-2) !important; border:1px solid var(--border) !important; border-radius:10px !important;
}
[data-testid="stSelectbox"] input{ color:var(--text) !important; -webkit-text-fill-color:var(--text) !important; background:transparent !important; }
[role="listbox"], [data-testid="stSelectboxVirtualDropdown"], ul[role="listbox"]{
    background:var(--surface) !important; color:var(--text) !important; border:1px solid var(--border) !important; border-radius:12px !important;
}
[role="option"]{ background:transparent !important; color:var(--text) !important; }
[role="option"]:hover, [role="option"][aria-selected="true"]{ background:var(--hover) !important; }

__DF__
</style>
"""

STYLE = STYLE.replace("__DF__", (
    'div[data-testid="stDataFrame"]{ filter:invert(.93) hue-rotate(180deg); }'
    if theme == "dark" else ""
))
STYLE = STYLE.replace("__VARS__", " ".join(f"--{k}:{v};" for k, v in P.items()))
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

    # ---- Appearance ----
    st.markdown('<div class="side-label">Appearance</div>', unsafe_allow_html=True)
    st.toggle("Dark mode", value=True, key="dark_mode")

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
    "".join([
        '<div class="hero">',
        '<div class="hero-text">',
        '<div class="eyebrow">AI · Natural language to SQL</div>',
        f"<h1>{esc(APP_NAME)}</h1>",
        f'<p class="tagline">{esc(APP_DESCRIPTION)}</p>',
        '<span class="pill">Google Gemini</span>',
        '<span class="pill">LangChain</span>',
        '<span class="pill">SQLite</span>',
        '<span class="pill">Streamlit</span>',
        "</div>",
        f'<div class="hero-art"><img src="{hero_art(P)}" alt="Question to SQL to results"/></div>',
        "</div>",
    ]),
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
