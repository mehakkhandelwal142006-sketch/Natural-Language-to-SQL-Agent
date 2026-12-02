"""
===========================================================
Natural Language to SQL Agent
Elegant Streamlit UI  (backend logic unchanged)
===========================================================
"""

import html
import random
import time
from datetime import datetime

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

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
import math

# ===========================================================
# Theme (light / dark)
# ===========================================================

PALETTE = {
    # Dusk: aubergine ink, orchid + sea-glass accents
    "dark": {
        "bg": "#150F33", "surface": "#1E1747", "surface-2": "#271F59",
        "border": "#3A3178", "text": "#EFEBFF", "muted": "#A59DCF",
        "accent": "#B79BFF", "accent-2": "#4FE3C8",
        "ok": "#4FE3C8", "warn": "#FFC46B",
        "h1-from": "#EFEBFF", "h1-to": "#EFEBFF", "chip-text": "#D8D0FF",
        "glow-1": "rgba(183,155,255,.16)", "glow-2": "rgba(79,227,200,.09)",
        "on-accent": "#1A1240", "hover": "rgba(183,155,255,.12)",
        "pill-bg": "rgba(183,155,255,.12)", "pill-border": "rgba(183,155,255,.32)",
        "shadow": "0 12px 40px rgba(5,2,25,.35)",
        "orb-1": "rgba(139,92,246,.34)", "orb-2": "rgba(79,227,200,.13)",
        "dot": "rgba(183,155,255,.10)",
    },
    # Linen sky: pale periwinkle paper, indigo + teal accents
    "light": {
        "bg": "#EEF0FF", "surface": "#FFFFFF", "surface-2": "#F3F2FF",
        "border": "#DAD8F5", "text": "#1A1540", "muted": "#5F5A8C",
        "accent": "#5A3FD8", "accent-2": "#0E9F94",
        "ok": "#0E9F94", "warn": "#C77700",
        "h1-from": "#1A1540", "h1-to": "#1A1540", "chip-text": "#3A3470",
        "glow-1": "rgba(90,63,216,.10)", "glow-2": "rgba(14,159,148,.08)",
        "on-accent": "#FFFFFF", "hover": "rgba(90,63,216,.07)",
        "pill-bg": "rgba(90,63,216,.08)", "pill-border": "rgba(90,63,216,.25)",
        "shadow": "0 1px 2px rgba(40,30,110,.06), 0 14px 36px rgba(40,30,110,.08)",
        "orb-1": "rgba(124,92,255,.22)", "orb-2": "rgba(14,159,148,.14)",
        "dot": "rgba(90,63,216,.12)",
    },
}

theme = "dark" if st.session_state.get("dark_mode", True) else "light"


def native_theme():
    """Theme Streamlit itself is drawing with (from config.toml or the browser)."""
    try:
        t = st.context.theme.type
        return t if t in ("light", "dark") else "light"
    except Exception:
        return "light"   # older Streamlit: assume the light base that config.toml ships
P = PALETTE[theme]

st.session_state["_theme"] = theme


def hero_art(p):
    """Abstract artwork built from the subject: table rows bent along a curve,
    with a query path threading through them."""
    W, H = 520, 440
    lens = [210, 150, 260, 190, 120, 240, 170, 220, 140, 250, 180, 130, 230, 160]
    parts, ends = [], []
    for i, L in enumerate(lens):
        y = 30 + i * 28
        x = 78 + 58 * math.sin(i * 0.5) + i * 6
        fill = "url(#gA)" if i % 3 else "url(#gB)"
        op = 0.38 + 0.58 * abs(math.sin(i * 0.9))
        parts.append(
            f'<rect class="b" style="animation-delay:{i * 0.05:.2f}s" x="{x:.1f}" y="{y}" '
            f'width="{L}" height="14" rx="7" fill="{fill}" opacity="{op:.2f}"/>'
        )
        parts.append(f'<circle cx="{x - 15:.1f}" cy="{y + 7}" r="3.5" fill="{p["accent-2"]}" opacity=".85"/>')
        ends.append((x + L, y + 7))

    # smooth query path through every third bar end
    pts = ends[0::3] + [ends[-1]]
    d = f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        mx = (x0 + x1) / 2
        d += f" C {mx + 70:.1f} {y0:.1f}, {mx - 70:.1f} {y1:.1f}, {x1:.1f} {y1:.1f}"
    nodes = "".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="{p["bg"]}" stroke="{p["accent-2"]}" stroke-width="2"/>'
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{p["accent-2"]}"/>'
        for x, y in pts
    )
    rings = "".join(
        f'<circle cx="430" cy="70" r="{r}" stroke="{p["border"]}" stroke-width="1.2" fill="none" opacity="{o}"/>'
        for r, o in ((50, .9), (95, .7), (140, .5), (185, .3))
    )
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" fill="none">
<defs>
<linearGradient id="gA" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{p['accent']}"/><stop offset="1" stop-color="{p['accent-2']}"/></linearGradient>
<linearGradient id="gB" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{p['accent-2']}"/><stop offset="1" stop-color="{p['accent']}"/></linearGradient>
</defs>
<style>.b{{transform-box:fill-box;transform-origin:left center;animation:grow .9s cubic-bezier(.2,.7,.2,1) both}}
@keyframes grow{{from{{transform:scaleX(0);opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.b{{animation:none}}}}</style>
{rings}
{''.join(parts)}
<path d="{d}" stroke="{p['text']}" stroke-opacity=".55" stroke-width="1.6" stroke-dasharray="3 6" stroke-linecap="round"/>
{nodes}
</svg>"""
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


# ===========================================================
# Styling
# ===========================================================

STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600;9..144,700&family=Manrope:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root{ __VARS__ }

html, body, [class*="css"], .stApp{
    font-family:'Manrope', system-ui, -apple-system, 'Segoe UI', sans-serif;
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

/* ---------- Background: soft orbs + dot grid ---------- */
.stApp::before{
    content:""; position:fixed; inset:0; pointer-events:none; z-index:0;
    background:
        radial-gradient(640px 440px at 88% -6%, var(--orb-1), transparent 70%),
        radial-gradient(560px 400px at -6% 98%, var(--orb-2), transparent 70%),
        radial-gradient(circle, var(--dot) 1px, transparent 1.5px) 0 0 / 26px 26px;
}
[data-testid="stMain"]{ position:relative; z-index:1; }
section[data-testid="stSidebar"]{ z-index:2; }
[data-testid="stToolbar"], [data-testid="stDeployButton"]{ display:none !important; }

/* ---------- Hero ---------- */
.hero{
    display:grid; grid-template-columns: minmax(0,1.05fr) minmax(0,.95fr);
    align-items:center; gap:1.5rem;
    padding:2.4rem 2.6rem; border-radius:28px;
    border:1px solid var(--border); box-shadow: var(--shadow);
    background:
        radial-gradient(760px 300px at 0% 0%, var(--glow-1), transparent 62%),
        radial-gradient(620px 260px at 100% 100%, var(--glow-2), transparent 62%),
        var(--surface);
    margin-bottom:1rem; overflow:hidden;
}
.hero-text{ min-width:0; }
.hero h1{
    margin:0 !important; padding:0 !important; font-family:'Fraunces', Georgia, serif;
    font-weight:600; font-size:3.3rem; line-height:1.05; letter-spacing:-.025em;
    color:var(--text);
}
.hero p.tagline{ color:var(--muted); margin:1rem 0 1.4rem 0 !important; font-size:1rem; line-height:1.6; max-width:30rem; }
.hero-art img{ width:100%; display:block; }
@media (max-width: 900px){ .hero{ grid-template-columns:1fr; } .hero-art{ display:none; } .hero h1{ font-size:2.4rem; } }

.pill{
    display:inline-block; padding:.22rem .75rem; margin:0 .4rem .35rem 0;
    border-radius:999px; font-size:.76rem; font-weight:600;
    color:var(--text); background:var(--pill-bg); border:1px solid var(--pill-border);
}

/* ---------- Status strip ---------- */
.status{
    display:grid; grid-template-columns:repeat(3,1fr);
    border:1px solid var(--border); border-radius:18px; background:var(--surface);
    box-shadow: var(--shadow); overflow:hidden;
}
.status > div{ padding:.85rem 1.2rem; border-left:1px solid var(--border); min-width:0; }
.status > div:first-child{ border-left:none; }
.stat-label{ font-size:.78rem; color:var(--muted); }
.stat-value{ font-size:.98rem; font-weight:600; color:var(--text); margin-top:.1rem; word-break:break-word; }
.dot{ display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:.5rem; }
.dot.ok{ background:var(--ok); box-shadow:0 0 8px var(--ok); }
.dot.warn{ background:var(--warn); box-shadow:0 0 8px var(--warn); }
@media (max-width: 700px){ .status{ grid-template-columns:1fr; } .status > div{ border-left:none; border-top:1px solid var(--border); } .status > div:first-child{ border-top:none; } }

/* suggestion buttons: left aligned with an accent edge */
[class*="st-key-suggest_"] button{
    justify-content:flex-start !important; text-align:left !important;
    border-left:3px solid var(--accent) !important; border-radius:12px !important;
    font-weight:500;
}
[class*="st-key-suggest_"] button > div, [class*="st-key-suggest_"] button [data-testid="stMarkdownContainer"]{
    width:100%; justify-content:flex-start !important; text-align:left !important;
}
[class*="st-key-suggest_"] button p{ text-align:left !important; width:100%; }

/* ---------- Tabs ---------- */
.stTabs [data-baseweb="tab-list"]{ gap:.4rem; border-bottom:1px solid var(--border); }
.stTabs [data-baseweb="tab"]{
    height:42px; padding:0 1rem; background:transparent; font-weight:500;
}
.stTabs [data-baseweb="tab"] p{ color:var(--muted); }
.stTabs [aria-selected="true"] p{ color:var(--text) !important; }
.stTabs [data-baseweb="tab-highlight"]{ background:var(--accent); height:2px; }

/* ---------- Section titles ---------- */
.section-title{ font-family:'Fraunces', Georgia, serif; font-size:1.35rem; font-weight:600; color:var(--text); margin:.4rem 0 .15rem 0; }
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
    border-radius:20px; padding:1rem 1.2rem; margin-bottom:.9rem;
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

/* ---------- Live pipeline stepper ---------- */
.pipe{ display:flex; align-items:center; gap:.7rem; padding:.55rem .15rem; flex-wrap:wrap; }
.step{ display:flex; align-items:center; gap:.5rem; font-size:.92rem; font-weight:500; color:var(--muted); }
.step .bullet{ width:11px; height:11px; border-radius:50%; border:2px solid var(--border); }
.step.active{ color:var(--text); }
.step.active .bullet{ border-color:var(--accent-2); background:var(--accent-2); animation:pulse 1.1s ease-in-out infinite; }
.step.done{ color:var(--text); }
.step.done .bullet{ background:var(--ok); border-color:var(--ok); }
.step.err{ color:var(--warn); }
.step.err .bullet{ background:var(--warn); border-color:var(--warn); }
.pipe .bar{ flex:0 0 34px; height:2px; border-radius:2px; background:var(--border); }
@keyframes pulse{ 0%,100%{ box-shadow:0 0 0 0 var(--accent-2); } 55%{ box-shadow:0 0 0 7px transparent; } }

/* ---------- Accent colours (independent of config.toml) ---------- */
[data-testid="stCheckbox"] label[data-selected="true"] > div:first-of-type{ background:var(--accent) !important; }
[role="tablist"] div:empty{ background:var(--accent) !important; }

/* ---------- Toast ---------- */
[data-testid="stToast"], [data-testid="stToastContainer"] > div{
    background:var(--surface) !important; border:1px solid var(--border) !important;
    border-radius:14px !important; box-shadow:var(--shadow) !important;
}
[data-testid="stToast"] *, [data-testid="stToastContainer"] *{ color:var(--text) !important; }

/* ---------- Hover lift + highlight button ---------- */
.stButton > button:hover, .stDownloadButton > button:hover{ transform:translateY(-2px); box-shadow:var(--shadow); }
[class*="st-key-surprise"] button{
    background:linear-gradient(135deg,var(--accent),var(--accent-2)) !important;
    color:var(--on-accent) !important; border:none !important; font-weight:700 !important;
}
[class*="st-key-surprise"] button:hover{ filter:brightness(1.08); }
@media (prefers-reduced-motion:reduce){
    .stButton > button:hover, .stDownloadButton > button:hover{ transform:none; }
    .step.active .bullet{ animation:none; }
}

__DF__
</style>
"""

_native = native_theme()
if _native != theme:
    # Streamlit draws tables and code in its own theme: flip them to match ours.
    _fix = (
        'div[data-testid="stDataFrame"]{ filter:invert(.93) hue-rotate(180deg); } '
        '[data-testid="stCode"] pre code, .stCodeBlock pre code{ filter:invert(.92) hue-rotate(180deg); }'
    )
elif theme == "dark":
    # Same theme, but Streamlit's dark table is a warm black: tint it toward our purple.
    _fix = 'div[data-testid="stDataFrame"]{ filter:hue-rotate(215deg) saturate(1.4); }'
else:
    _fix = ""
STYLE = STYLE.replace("__DF__", _fix)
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


def chart_columns(df):
    """Pick (category, number) columns when a result is worth charting."""
    if df is None or df.empty or not (2 <= len(df) <= 60):
        return None
    nums = [
        c for c in df.columns
        if pd.api.types.is_numeric_dtype(df[c]) and str(c).lower() not in ("id",)
        and not str(c).lower().endswith("_id")
    ]
    cats = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
    if not nums or not cats:
        return None
    return cats[0], nums[0]


def draw_chart(df, x, y, key):
    try:
        import plotly.express as px

        fig = px.bar(
            df, x=x, y=y, color=y,
            color_continuous_scale=[P["accent"], P["accent-2"]],
        )
        fig.update_traces(marker_line_width=0)
        fig.update_layout(
            coloraxis_showscale=False,
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color=P["text"], family="Manrope, sans-serif"),
            margin=dict(l=0, r=0, t=10, b=0), height=340,
            xaxis=dict(title=None, gridcolor=P["border"], linecolor=P["border"]),
            yaxis=dict(title=None, gridcolor=P["border"], linecolor=P["border"]),
            hoverlabel=dict(bgcolor=P["surface"], font_color=P["text"], bordercolor=P["border"]),
        )
        st.plotly_chart(fig, use_container_width=True, key=f"chart_{key}", config={"displayModeBar": False})
    except ImportError:
        st.bar_chart(df.set_index(x)[y], color=P["accent"])


def render_response(sql, result, error, explanation, key, note=None, defer_explanation=False):
    """Results / Chart / SQL / Explanation tabs for one assistant answer."""
    if error:
        st.error(error)

    if sql is None:
        return None

    slot = None
    chart = chart_columns(result)
    labels = ["Results"] + (["Chart"] if chart else []) + ["SQL", "Explanation"]
    tabs = dict(zip(labels, st.tabs(labels)))

    with tabs["Results"]:
        if result is None:
            st.info("The query was not executed.")
        elif result.empty:
            st.warning("No matching records found.")
        else:
            st.caption(
                f"{len(result):,} {'row' if len(result) == 1 else 'rows'}  ·  "
                f"{len(result.columns)} {'column' if len(result.columns) == 1 else 'columns'}"
                + (f"  ·  {note}" if note else "")
            )
            st.dataframe(result, use_container_width=True)
            csv = result.to_csv(index=False).encode("utf-8")
            st.download_button(
                "Download as CSV",
                csv,
                f"query_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                "text/csv",
                key=f"dl_{key}",
            )

    if chart:
        with tabs["Chart"]:
            st.caption(f"{chart[1]} by {chart[0]}. Hover a bar for the exact value.")
            draw_chart(result, chart[0], chart[1], key)

    with tabs["SQL"]:
        st.code(sql, language="sql")

    with tabs["Explanation"]:
        if defer_explanation:
            slot = st.empty()
        else:
            st.write(explanation or "No explanation available.")

    return slot


BUSY_MARKERS = ("503", "unavailable", "429", "resource_exhausted", "overloaded", "high demand")


def is_busy_error(err):
    """True when Gemini is overloaded or rate limited (temporary, worth another model)."""
    text = str(err).lower()
    return any(marker in text for marker in BUSY_MARKERS)


def friendly_error(err):
    if is_busy_error(err):
        return (
            "Gemini is under heavy demand right now, so the request did not finish. "
            "Wait a few seconds and ask again, or choose another model in the sidebar."
        )
    return f"Failed to generate SQL: {err}"


STAGES = ["Write SQL", "Run query"]


def stepper(active, state="run"):
    """Progress indicator that follows the real pipeline stages."""
    parts = []
    for i, name in enumerate(STAGES):
        if state == "error" and i == active:
            cls = "err"
        elif state == "done" or i < active:
            cls = "done"
        elif i == active:
            cls = "active"
        else:
            cls = ""
        parts.append(f'<div class="step {cls}"><span class="bullet"></span>{name}</div>')
    return '<div class="pipe">' + '<span class="bar"></span>'.join(parts) + "</div>"


def run_pipeline(question, model, api_key, db, key):
    """Write SQL and run it, show the answer straight away, then explain it.

    The explanation is a second Gemini call, so it fills in after the results
    are already on screen instead of making people wait for both calls.
    """
    sql, result, error = None, None, None
    blocked = False
    ph = st.empty()
    ph.markdown(stepper(0), unsafe_allow_html=True)

    t0 = time.perf_counter()
    # The chosen model first. If Gemini says it is busy, try up to two others.
    candidates = [model] + [m for m in AVAILABLE_MODELS if m != model][:2]
    used_model, last_err, generated = model, None, False
    for candidate in candidates:
        try:
            sql = generate_sql(
                question=question, model_name=candidate, api_key=api_key, db_path=db
            )
            used_model, generated = candidate, True
            break
        except Exception as e:
            last_err = e
            if not is_busy_error(e):
                break

    if not generated:
        ph.markdown(stepper(0, "error"), unsafe_allow_html=True)
        time.sleep(0.4)
        ph.empty()
        msg = {
            "role": "assistant", "sql": None, "result": None,
            "error": friendly_error(last_err), "explanation": "", "note": None,
        }
        render_response(None, None, msg["error"], "", key)
        return msg
    t_sql = time.perf_counter() - t0

    ph.markdown(stepper(1), unsafe_allow_html=True)
    if not is_read_only(sql):
        blocked = True
        error = (
            "Only read-only queries (SELECT) are executed. "
            "Please rephrase your request as a question about the data."
        )
    else:
        try:
            result = execute_query(sql, db_path=db)
        except Exception as e:
            error = f"Database execution failed: {e}"

    ph.markdown(stepper(1, "error" if error else "done"), unsafe_allow_html=True)
    time.sleep(0.35)
    ph.empty()

    note = f"SQL written in {t_sql:.1f} s"
    if used_model != model:
        note += f". {model} was busy, so {used_model} answered"
    slot = render_response(
        sql, result, error, None, key, note=note, defer_explanation=True
    )

    if blocked:
        explanation = "The query was not run, so there is nothing to explain."
    else:
        slot.caption("Writing the explanation…")
        try:
            explanation = explain_sql(
                sql_query=sql, model_name=used_model, api_key=api_key
            )
        except Exception as e:
            explanation = (
                "Gemini was too busy to write the explanation. The SQL and results above are unaffected."
                if is_busy_error(e) else "Explanation could not be generated."
            )
    slot.write(explanation)

    return {
        "role": "assistant", "sql": sql, "result": result,
        "error": error, "explanation": explanation, "note": note,
    }


def hero_html(p):
    css_vars = " ".join(f"--{k}:{v};" for k, v in p.items())
    return HERO_TMPL.replace("__VARS__", css_vars)


HERO_TMPL = r'''<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=Manrope:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');
:root{__VARS__}
*{box-sizing:border-box}
html,body{margin:0;background:transparent;font-family:'Manrope',system-ui,-apple-system,'Segoe UI',sans-serif;color:var(--text)}
.hero{position:relative;height:500px;margin:4px 2px;border-radius:28px;border:1px solid var(--border);overflow:hidden;
  display:grid;grid-template-columns:minmax(0,.92fr) minmax(0,1.08fr);align-items:center;gap:1.5rem;padding:0 2.2rem;
  background:radial-gradient(760px 300px at 0% 0%,var(--glow-1),transparent 62%),radial-gradient(620px 260px at 100% 100%,var(--glow-2),transparent 62%),var(--surface)}
.bars{position:absolute;right:-30px;top:18px;width:520px;height:470px;pointer-events:none;opacity:.95}
.rings{position:absolute;right:-110px;top:-150px;width:460px;height:460px;pointer-events:none}
.bar{position:absolute;height:14px;border-radius:7px;transform-origin:left center;
  animation:grow .9s cubic-bezier(.2,.7,.2,1) both;transition:translate .35s ease-out}
.dotn{position:absolute;width:7px;height:7px;border-radius:50%;background:var(--accent-2);opacity:.85;transition:translate .35s ease-out}
@keyframes grow{from{transform:scaleX(0);opacity:0}}
.left{position:relative;z-index:2}
h1{font-family:'Fraunces',Georgia,serif;font-weight:600;font-size:3.1rem;line-height:1.05;letter-spacing:-.025em;margin:0}
.tag{color:var(--muted);margin:1rem 0 1.3rem;font-size:1rem;line-height:1.6;max-width:28rem}
.pill{display:inline-block;padding:.22rem .75rem;margin:0 .4rem .35rem 0;border-radius:999px;font-size:.76rem;font-weight:600;
  color:var(--text);background:var(--pill-bg);border:1px solid var(--pill-border)}
.demo{position:relative;z-index:2;background:color-mix(in srgb,var(--surface) 74%,transparent);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);
  border:1px solid var(--border);border-radius:20px;padding:.9rem 1rem 1rem;box-shadow:var(--shadow)}
.seg{display:flex;gap:.35rem;margin-bottom:.8rem;flex-wrap:wrap}
.seg button{font:inherit;font-size:.78rem;font-weight:600;padding:.3rem .75rem;border-radius:999px;border:1px solid var(--border);
  background:transparent;color:var(--muted);cursor:pointer;transition:all .15s ease}
.seg button:hover{border-color:var(--accent);color:var(--text);transform:translateY(-1px)}
.seg button.on{background:var(--pill-bg);border-color:var(--pill-border);color:var(--text)}
.seg button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.q{font-size:1rem;font-weight:600;min-height:1.55rem;margin-bottom:.7rem}
.sql{font-family:'JetBrains Mono',monospace;font-size:.78rem;line-height:1.55;white-space:pre;overflow:hidden;
  background:var(--surface-2);border:1px solid var(--border);border-radius:12px;padding:.7rem .85rem;min-height:96px;color:var(--chip-text)}
.sql b{color:var(--accent);font-weight:600}
.typing::after{content:"\258C";margin-left:2px;color:var(--accent-2)}
.tbl{min-height:150px}
table{width:100%;border-collapse:collapse;margin-top:.65rem;font-size:.76rem}
th{text-align:left;color:var(--muted);font-weight:600;padding:.25rem .4rem;border-bottom:1px solid var(--border)}
td{padding:.28rem .4rem;border-bottom:1px solid var(--border)}
.num{text-align:right;font-variant-numeric:tabular-nums}
tr.row{opacity:0;animation:rowin .35s ease forwards}
@keyframes rowin{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:none}}
.note{margin-top:.4rem;font-size:.72rem;color:var(--muted);display:flex;justify-content:space-between;gap:1rem}
@media (max-width:820px){.hero{grid-template-columns:1fr;padding:1.6rem}.demo,.bars{display:none}h1{font-size:2.3rem}}
@media (prefers-reduced-motion:reduce){.bar,tr.row{animation:none;opacity:1}.bar,.dotn{transition:none}}
</style></head>
<body>
<div class="hero" id="hero">
  <svg class="rings" viewBox="0 0 460 460" fill="none" aria-hidden="true"><circle cx="230" cy="230" r="70" stroke="var(--border)" stroke-width="1.4"/><circle cx="230" cy="230" r="120" stroke="var(--border)" stroke-width="1.3" opacity=".8"/><circle cx="230" cy="230" r="170" stroke="var(--border)" stroke-width="1.2" opacity=".6"/><circle cx="230" cy="230" r="220" stroke="var(--border)" stroke-width="1.1" opacity=".4"/></svg>
  <div class="bars" id="bars" aria-hidden="true"></div>
  <div class="left">
    <h1>SQL Query Generator</h1>
    <p class="tag">Describe what you want to know in everyday language. Gemini turns it into SQL, runs it on your data and explains each step.</p>
    <span class="pill">Google Gemini</span><span class="pill">LangChain</span><span class="pill">SQLite</span><span class="pill">Streamlit</span>
  </div>
  <div class="demo" aria-label="Sample run">
    <div class="seg" id="seg"></div>
    <div class="q" id="q"></div>
    <div class="sql" id="sql"></div>
    <div class="tbl" id="tbl"></div>
    <div class="note"><span id="stat">&nbsp;</span><span>Sample run on made-up data</span></div>
  </div>
</div>
<script>
const EX=[
 {label:"Top earners", q:"Who are the 5 highest paid employees?",
  sql:"SELECT name, department, salary\nFROM employees\nORDER BY salary DESC\nLIMIT 5;",
  cols:[["name",0],["department",0],["salary",1]],
  rows:[["Aarav Mehta","Engineering",185000],["Isha Kapoor","Finance",172000],["Rohan Das","Engineering",168500],["Meera Nair","Sales",154000],["Kabir Shah","Operations",149000]]},
 {label:"By department", q:"How many employees are in each department?",
  sql:"SELECT department, COUNT(*) AS headcount\nFROM employees\nGROUP BY department\nORDER BY headcount DESC;",
  cols:[["department",0],["headcount",1]],
  rows:[["Engineering",42],["Sales",28],["Operations",19],["Finance",11]]},
 {label:"Latest orders", q:"Show the three latest orders with their totals",
  sql:"SELECT order_id, order_date, total_amount\nFROM orders\nORDER BY order_date DESC\nLIMIT 3;",
  cols:[["order_id",0],["order_date",0],["total_amount",1]],
  rows:[["1048","2026-11-28",12400],["1047","2026-11-27",8950],["1046","2026-11-27",23100]]}
];
const reduce=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
const hl=s=>esc(s).replace(/\b(SELECT|FROM|WHERE|GROUP BY|ORDER BY|DESC|ASC|LIMIT|COUNT|AS|JOIN|ON)\b/g,'<b>$1</b>');
const sleep=ms=>new Promise(r=>setTimeout(r,ms));

/* ---- abstract bars with mouse parallax ---- */
const lens=[210,150,260,190,120,240,170,220,140,250,180,130,230,160];
const bars=$('bars'), items=[];
lens.forEach((L,i)=>{
  const y=30+i*28, x=78+58*Math.sin(i*.5)+i*6, op=.38+.58*Math.abs(Math.sin(i*.9));
  const b=document.createElement('div'); b.className='bar';
  b.style.cssText=`left:${x}px;top:${y}px;width:${L}px;opacity:${op};animation-delay:${i*.05}s;background:linear-gradient(90deg,${i%3?'var(--accent),var(--accent-2)':'var(--accent-2),var(--accent)'})`;
  const d=document.createElement('div'); d.className='dotn'; d.style.cssText=`left:${x-17}px;top:${y+3.5}px`;
  bars.appendChild(b); bars.appendChild(d); items.push([b,6+(i%5)*3],[d,6+(i%5)*3]);
});
if(!reduce){
  $('hero').addEventListener('mousemove',e=>{
    const r=e.currentTarget.getBoundingClientRect();
    const mx=(e.clientX-r.left)/r.width-.5, my=(e.clientY-r.top)/r.height-.5;
    items.forEach(([el,k])=>{el.style.translate=`${(mx*k*-2.2).toFixed(1)}px ${(my*k*-1.2).toFixed(1)}px`;});
  });
  $('hero').addEventListener('mouseleave',()=>items.forEach(([el])=>{el.style.translate='0 0';}));
}

/* ---- live sample demo ---- */
const seg=$('seg'), qEl=$('q'), sqlEl=$('sql'), tbl=$('tbl'), stat=$('stat');
let token=0, auto=true;
EX.forEach((ex,i)=>{
  const b=document.createElement('button'); b.type='button'; b.textContent=ex.label;
  b.onclick=()=>{auto=false; play(i);};
  seg.appendChild(b);
});
function setOn(i){[...seg.children].forEach((b,k)=>b.classList.toggle('on',k===i));}
function fmt(v,isNum){return isNum?Number(v).toLocaleString('en-IN'):esc(v);}
function tableHead(ex){return '<table><thead><tr>'+ex.cols.map(c=>`<th class="${c[1]?'num':''}">${esc(c[0])}</th>`).join('')+'</tr></thead><tbody id="tb"></tbody></table>';}
function rowHtml(ex,r,k,instant){
  return `<tr class="row" style="animation-delay:${instant?0:0}s">`+r.map((v,j)=>`<td class="${ex.cols[j][1]?'num':''}">${fmt(v,ex.cols[j][1])}</td>`).join('')+'</tr>';
}
async function play(i){
  const my=++token, ex=EX[i]; setOn(i);
  qEl.textContent=''; sqlEl.innerHTML=''; tbl.innerHTML=''; stat.innerHTML='&nbsp;';
  qEl.classList.remove('typing'); sqlEl.classList.remove('typing');
  if(reduce){
    qEl.textContent=ex.q; sqlEl.innerHTML=hl(ex.sql); tbl.innerHTML=tableHead(ex);
    $('tb').innerHTML=ex.rows.map((r,k)=>rowHtml(ex,r,k,true)).join(''); stat.textContent=ex.rows.length+' rows'; return;
  }
  qEl.classList.add('typing');
  for(let c=1;c<=ex.q.length;c++){ if(my!==token) return; qEl.textContent=ex.q.slice(0,c); await sleep(26); }
  qEl.classList.remove('typing'); await sleep(320);
  sqlEl.classList.add('typing');
  for(let c=1;c<=ex.sql.length;c++){ if(my!==token) return; sqlEl.innerHTML=hl(ex.sql.slice(0,c)); await sleep(13); }
  sqlEl.classList.remove('typing'); await sleep(300);
  if(my!==token) return;
  tbl.innerHTML=tableHead(ex); const tb=$('tb');
  for(const r of ex.rows){ if(my!==token) return; tb.insertAdjacentHTML('beforeend',rowHtml(ex,r)); await sleep(120); }
  stat.textContent=ex.rows.length+' rows returned';
  await sleep(4200);
  if(my===token && auto) play((i+1)%EX.length);
}
play(0);
</script></body></html>
'''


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

dot, label = ("ok", "Connected") if api_key else ("warn", "API key needed")
components.html(hero_html(P), height=520, scrolling=False)

st.markdown(
    "".join([
        '<div class="status">',
        f'<div><div class="stat-label">Database</div><div class="stat-value">{esc(current_db_name)}</div></div>',
        f'<div><div class="stat-label">Model</div><div class="stat-value">{esc(selected_model)}</div></div>',
        f'<div><div class="stat-label">Gemini</div><div class="stat-value"><span class="dot {dot}"></span>{label}</div></div>',
        "</div>",
    ]),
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
            '<div class="section-title">Start with a question</div>'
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
                if st.button("Surprise me", key="surprise_btn"):
                    st.session_state.pending_question = random.choice(suggestions)
                    st.rerun()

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
                    note=message.get("note"),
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
                    question, selected_model, api_key,
                    st.session_state.active_db,
                    key=f"new_{len(st.session_state.messages)}",
                )

            st.session_state.messages.append(response)
            if response["sql"] and not response["error"]:
                rows_n = 0 if response["result"] is None else len(response["result"])
                st.toast(f"Query ready: {rows_n:,} rows", icon=":material/check_circle:")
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
