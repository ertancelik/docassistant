"""
ui_components.py - Modern soft-light UI with Fraunces + Instrument Sans typography.
Warm sand + sage + sky palette. Full English. Model selector integrated.
"""
from __future__ import annotations
import datetime
import json
import urllib.request
from pathlib import Path
from typing import Dict, Callable, Optional, List
import streamlit as st

OLLAMA_BASE_URL = "http://localhost:11434"

def get_available_models() -> List[str]:
    """Fetch model list from Ollama API."""
    try:
        req = urllib.request.Request(OLLAMA_BASE_URL + "/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read())
            return [m["name"] for m in data.get("models", [])]
    except Exception:
        return ["llama3.1:8b"]


def apply_custom_css():
    st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,300;0,9..144,500;0,9..144,700;1,9..144,400&family=Instrument+Sans:wght@400;500;600&display=swap');

:root {
    /* Palette — warm sand + sage + sky */
    --bg:           #FAF8F5;
    --bg2:          #F2EFE9;
    --card:         #FFFFFF;
    --sidebar-bg:   #F5F2EC;
    --border:       #E8E2D9;
    --border2:      #D6CCBC;

    --sage:         #5C7A6A;
    --sage-l:       #EBF2EE;
    --sage-h:       #4A6456;

    --sky:          #3B7EC8;
    --sky-l:        #EBF3FC;
    --sky-h:        #2D6AAF;

    --amber:        #C4843A;
    --amber-l:      #FDF3E7;

    --text:         #1E1A15;
    --text2:        #4A4540;
    --muted:        #8C857C;

    --font-display: 'Fraunces', Georgia, serif;
    --font-body:    'Instrument Sans', sans-serif;
    --r:            14px;
    --r-sm:         8px;
    --shadow:       0 1px 4px rgba(30,26,21,.07);
    --shadow-md:    0 4px 20px rgba(30,26,21,.10);
    --shadow-lg:    0 8px 40px rgba(30,26,21,.13);
}

/* ── Reset ─────────────────────────────────────────────────────── */
html, body, [class*="st-"] {
    font-family: var(--font-body) !important;
    color: var(--text);
}
.stApp { background: var(--bg) !important; }

/* ── Sidebar ────────────────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: var(--sidebar-bg) !important;
    border-right: 1px solid var(--border) !important;
}
[data-testid="stSidebar"] * { font-family: var(--font-body) !important; }
[data-testid="stSidebar"] h3 {
    font-family: var(--font-display) !important;
    font-weight: 500;
    font-size: .95rem;
    color: var(--text2);
    letter-spacing: .01em;
}

/* ── Inputs ─────────────────────────────────────────────────────── */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stSelectbox"] select {
    background: var(--card) !important;
    border: 1.5px solid var(--border) !important;
    border-radius: var(--r-sm) !important;
    font-family: var(--font-body) !important;
    color: var(--text) !important;
    transition: border-color .2s !important;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {
    border-color: var(--sky) !important;
    box-shadow: 0 0 0 3px rgba(59,126,200,.12) !important;
}

/* ── Buttons ────────────────────────────────────────────────────── */
.stButton > button {
    font-family: var(--font-body) !important;
    font-weight: 500 !important;
    border-radius: var(--r-sm) !important;
    border: 1.5px solid var(--border) !important;
    background: var(--card) !important;
    color: var(--text2) !important;
    transition: all .18s ease !important;
    box-shadow: var(--shadow) !important;
}
.stButton > button:hover {
    border-color: var(--sage) !important;
    color: var(--sage) !important;
    background: var(--sage-l) !important;
    transform: translateY(-1px) !important;
    box-shadow: var(--shadow-md) !important;
}
.stButton > button[kind="primary"] {
    background: var(--sage) !important;
    color: #fff !important;
    border-color: var(--sage) !important;
    box-shadow: 0 2px 8px rgba(92,122,106,.35) !important;
}
.stButton > button[kind="primary"]:hover {
    background: var(--sage-h) !important;
    border-color: var(--sage-h) !important;
    transform: translateY(-1px) !important;
}

/* ── Chat messages ─────────────────────────────────────────────── */
[data-testid="stChatMessage"] {
    background: var(--card) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--r) !important;
    padding: 1rem 1.4rem !important;
    margin-bottom: .75rem !important;
    box-shadow: var(--shadow) !important;
    animation: slideUp .25s ease !important;
}
/* User message gets warm tint */
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
    background: var(--amber-l) !important;
    border-color: #EDD9BC !important;
}

/* ── Chat input ─────────────────────────────────────────────────── */
[data-testid="stChatInput"] > div {
    border-radius: var(--r) !important;
    border: 1.5px solid var(--border2) !important;
    background: var(--card) !important;
    box-shadow: var(--shadow-md) !important;
    transition: box-shadow .2s, border-color .2s !important;
}
[data-testid="stChatInput"] > div:focus-within {
    border-color: var(--sky) !important;
    box-shadow: 0 0 0 4px rgba(59,126,200,.10), var(--shadow-md) !important;
}
[data-testid="stChatInput"] textarea {
    font-family: var(--font-body) !important;
}

/* ── Expanders ─────────────────────────────────────────────────── */
[data-testid="stExpander"] {
    border: 1px solid var(--border) !important;
    border-radius: var(--r) !important;
    background: var(--card) !important;
    box-shadow: var(--shadow) !important;
}
[data-testid="stExpander"] summary {
    font-family: var(--font-body) !important;
    font-weight: 500 !important;
    font-size: .85rem !important;
    color: var(--text2) !important;
}

/* ── Tabs ────────────────────────────────────────────────────────── */
[data-testid="stTabs"] [role="tablist"] {
    gap: .35rem !important;
    border-bottom: 2px solid var(--border) !important;
    padding-bottom: 0 !important;
}
[data-testid="stTabs"] [role="tab"] {
    font-family: var(--font-body) !important;
    font-weight: 500 !important;
    font-size: .85rem !important;
    color: var(--muted) !important;
    border-radius: var(--r-sm) var(--r-sm) 0 0 !important;
    padding: .5rem 1rem !important;
    border: none !important;
    border-bottom: 2px solid transparent !important;
    margin-bottom: -2px !important;
    transition: color .15s, border-color .15s !important;
}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {
    color: var(--sage) !important;
    border-bottom-color: var(--sage) !important;
    background: transparent !important;
}
[data-testid="stTabs"] [role="tab"]:hover {
    color: var(--text) !important;
    background: var(--bg2) !important;
}

/* ── Metric cards ────────────────────────────────────────────────── */
[data-testid="stMetric"] {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--r);
    padding: 1rem 1.25rem;
    box-shadow: var(--shadow);
}
[data-testid="stMetricLabel"] { font-size: .78rem !important; color: var(--muted) !important; font-weight: 500 !important; }
[data-testid="stMetricValue"] { font-family: var(--font-display) !important; font-size: 1.8rem !important; color: var(--text) !important; }

/* ── Alerts ─────────────────────────────────────────────────────── */
.stAlert { border-radius: var(--r) !important; font-family: var(--font-body) !important; }

/* ── Progress bar ────────────────────────────────────────────────── */
.stProgress > div > div > div { background: var(--sage) !important; }

/* ── Selectbox ───────────────────────────────────────────────────── */
[data-testid="stSelectbox"] > div > div {
    background: var(--card) !important;
    border: 1.5px solid var(--border) !important;
    border-radius: var(--r-sm) !important;
}

/* ── File uploader ───────────────────────────────────────────────── */
[data-testid="stFileUploader"] {
    border-radius: var(--r) !important;
    border: 1.5px dashed var(--border2) !important;
    background: var(--bg2) !important;
    transition: border-color .2s, background .2s !important;
}
[data-testid="stFileUploader"]:hover {
    border-color: var(--sage) !important;
    background: var(--sage-l) !important;
}

/* ── Toggle ──────────────────────────────────────────────────────── */
[data-testid="stToggle"] [data-checked="true"] > div {
    background: var(--sage) !important;
}

/* ── Divider ─────────────────────────────────────────────────────── */
hr { border-color: var(--border) !important; margin: 1rem 0 !important; }

/* ── Header ─────────────────────────────────────────────────────── */
.doca-header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    padding: 1.5rem 0 1.25rem;
    border-bottom: 1px solid var(--border);
    margin-bottom: 1.75rem;
    animation: fadeDown .4s ease;
}
.doca-header-left { display: flex; flex-direction: column; gap: .4rem; }
.doca-header-title {
    display: flex;
    align-items: center;
    gap: .85rem;
}
.doca-header-title h1 {
    font-family: var(--font-display) !important;
    font-size: 1.65rem !important;
    font-weight: 700 !important;
    color: var(--text) !important;
    margin: 0 !important;
    letter-spacing: -.01em;
}
.doca-header-sub {
    font-size: .82rem;
    color: var(--muted);
    letter-spacing: .01em;
}
.doca-header-right { display: flex; flex-direction: column; align-items: flex-end; gap: .4rem; }
.pill {
    display: inline-flex;
    align-items: center;
    gap: .3rem;
    border-radius: 99px;
    font-size: .7rem;
    font-weight: 600;
    padding: .2rem .7rem;
    letter-spacing: .04em;
    white-space: nowrap;
}
.pill-green  { background: var(--sage-l);  color: var(--sage);  border: 1px solid #C2D9CB; }
.pill-blue   { background: var(--sky-l);   color: var(--sky);   border: 1px solid #BAD6F5; }
.pill-amber  { background: var(--amber-l); color: var(--amber); border: 1px solid #EDCF9A; }
.pill-dot { width: 6px; height: 6px; border-radius: 50%; background: currentColor; animation: pulse 2s infinite; }

/* ── Model badge (sidebar) ───────────────────────────────────────── */
.model-badge {
    display: flex;
    align-items: center;
    gap: .5rem;
    background: var(--sky-l);
    border: 1px solid #BAD6F5;
    border-radius: var(--r-sm);
    padding: .5rem .75rem;
    margin-bottom: .75rem;
}
.model-badge .model-icon { font-size: 1rem; }
.model-badge .model-info { display: flex; flex-direction: column; }
.model-badge .model-label { font-size: .65rem; color: var(--sky); font-weight: 600; letter-spacing: .06em; text-transform: uppercase; }
.model-badge .model-name  { font-size: .82rem; color: var(--text); font-weight: 500; font-family: 'Courier New', monospace; }

/* ── Empty state ─────────────────────────────────────────────────── */
.empty-state {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    min-height: 46vh;
    text-align: center;
    gap: 1.1rem;
    animation: fadeUp .5s ease;
}
.empty-icon {
    width: 72px; height: 72px;
    background: linear-gradient(135deg, var(--sage-l), var(--sky-l));
    border-radius: 20px;
    display: flex; align-items: center; justify-content: center;
    font-size: 2rem;
    box-shadow: 0 4px 20px rgba(92,122,106,.2);
}
.empty-state h2 {
    font-family: var(--font-display) !important;
    font-size: 1.5rem !important;
    font-weight: 700 !important;
    color: var(--text) !important;
    margin: 0 !important;
}
.empty-state p {
    font-size: .92rem;
    color: var(--muted);
    max-width: 380px;
    line-height: 1.65;
}
.empty-steps {
    display: flex;
    flex-direction: column;
    gap: .5rem;
    margin-top: .5rem;
}
.empty-step {
    display: flex;
    align-items: center;
    gap: .6rem;
    font-size: .83rem;
    color: var(--text2);
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--r-sm);
    padding: .4rem .8rem;
}
.step-num {
    width: 20px; height: 20px;
    background: var(--sage);
    color: #fff;
    border-radius: 50%;
    font-size: .65rem;
    font-weight: 700;
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0;
}

/* ── Source card ─────────────────────────────────────────────────── */
.source-card {
    background: var(--bg2);
    border: 1px solid var(--border);
    border-left: 3px solid var(--sage);
    border-radius: 0 var(--r-sm) var(--r-sm) 0;
    padding: .6rem .9rem;
    margin-bottom: .5rem;
    font-size: .82rem;
}
.source-card .source-doc  { font-weight: 600; color: var(--text); }
.source-card .source-chunk{ font-family: 'Courier New', monospace; font-size: .73rem; color: var(--muted); }
.source-card .source-score{ color: var(--sage); font-weight: 600; }
.source-card .source-snip { color: var(--text2); margin-top: .3rem; line-height: 1.5; font-style: italic; }

/* ── Feedback row ────────────────────────────────────────────────── */
.fb-row { display: flex; gap: .4rem; margin-top: .3rem; }

/* ── Login card ──────────────────────────────────────────────────── */
.login-card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 20px;
    padding: 2.5rem 2rem;
    box-shadow: var(--shadow-lg);
    animation: fadeUp .4s ease;
}
.login-title {
    font-family: var(--font-display) !important;
    font-size: 1.4rem !important;
    font-weight: 700 !important;
    margin-bottom: 1.5rem !important;
    color: var(--text) !important;
}

/* ── Animations ──────────────────────────────────────────────────── */
@keyframes fadeUp   { from { opacity:0; transform:translateY(16px); } to { opacity:1; transform:translateY(0); } }
@keyframes fadeDown { from { opacity:0; transform:translateY(-10px); } to { opacity:1; transform:translateY(0); } }
@keyframes slideUp  { from { opacity:0; transform:translateY(8px);  } to { opacity:1; transform:translateY(0); } }
@keyframes pulse    { 0%,100%{opacity:1;} 50%{opacity:.4;} }
</style>""", unsafe_allow_html=True)


def render_header(user: Optional[Dict] = None, model: str = "llama3.1:8b"):
    user_pill = ""
    role_pill = ""
    if user:
        role_color = {"admin": "pill-amber", "team": "pill-blue", "guest": "pill-green"}.get(user.get("role",""), "pill-blue")
        user_pill = '<span class="pill pill-blue">👤 ' + user["display_name"] + '</span>'
        role_pill = '<span class="pill ' + role_color + '">' + user.get("role","").upper() + ' · ' + user.get("team","") + '</span>'

    model_short = model.split(":")[0] if ":" in model else model
    st.markdown(
        '<div class="doca-header">'
        '  <div class="doca-header-left">'
        '    <div class="doca-header-title">'
        '      <h1>DocAssistant</h1>'
        '      <span class="pill pill-green"><span class="pill-dot"></span>100% Local · KVKK Safe</span>'
        '      <span class="pill pill-blue">🧠 ' + model_short + '</span>'
        '    </div>'
        '    <span class="doca-header-sub">Private RAG · Your data never leaves your machine</span>'
        '  </div>'
        '  <div class="doca-header-right">' + user_pill + role_pill + '</div>'
        '</div>',
        unsafe_allow_html=True,
    )


def render_model_selector(current_model: str) -> str:
    """Renders model selector in sidebar, returns selected model name."""
    models = get_available_models()
    if current_model not in models:
        models = [current_model] + models

    st.markdown('<div class="model-badge"><span class="model-icon">🧠</span><div class="model-info"><span class="model-label">Active Model</span><span class="model-name">' + current_model + '</span></div></div>', unsafe_allow_html=True)

    selected = st.selectbox(
        "Switch Model",
        options=models,
        index=models.index(current_model) if current_model in models else 0,
        help="Models pulled via Ollama. Run `ollama pull <model>` to add more.",
        label_visibility="collapsed",
    )
    return selected


def render_source_cards(sources: list, show_scores: bool):
    for src in sources:
        score_bar = "█" * int(src["score"] * 10) + "░" * (10 - int(src["score"] * 10))
        score_str = score_bar + " " + str(round(src["score"], 2)) if show_scores else ""
        st.markdown(
            '<div class="source-card">'
            '  <div><span class="source-doc">📄 ' + src["doc"] + '</span>'
            '  <span class="source-chunk"> · ' + src["chunk_id"] + '</span>'
            + ('  <span class="source-score">  ' + score_str + '</span>' if show_scores else '') +
            '  </div>'
            '  <div class="source-snip">' + src["snippet"] + '</div>'
            '</div>',
            unsafe_allow_html=True,
        )


def render_feedback_buttons(msg_idx: int, answer: str, user: Dict, log_fn: Callable):
    col1, col2, _ = st.columns([1, 1, 6])
    question = ""
    history = st.session_state.get("chat_history", [])
    for i in range(len(history) - 1, -1, -1):
        if history[i]["role"] == "user":
            question = history[i]["content"]
            break
    with col1:
        if st.button("👍", key="fb_up_" + str(msg_idx), help="Helpful"):
            log_fn(user, question, answer[:200], "positive")
            st.toast("Thanks for the feedback!", icon="✅")
    with col2:
        if st.button("👎", key="fb_dn_" + str(msg_idx), help="Not helpful"):
            st.session_state["show_corr_" + str(msg_idx)] = True

    if st.session_state.get("show_corr_" + str(msg_idx)):
        correction = st.text_area(
            "What's the correct answer? (Saved as fine-tune data)",
            key="corr_txt_" + str(msg_idx),
            placeholder="Describe what the correct answer should be...",
        )
        if st.button("Save Correction", key="corr_save_" + str(msg_idx), type="primary"):
            log_fn(user, question, answer[:200], "negative", correction)
            st.session_state["show_corr_" + str(msg_idx)] = False
            st.toast("Correction saved for fine-tuning.", icon="📝")
            st.rerun()
