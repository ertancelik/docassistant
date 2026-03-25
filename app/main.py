import streamlit as st
import json
import time
import datetime
from pathlib import Path

st.set_page_config(
    page_title="DocAssistant",
    page_icon="🔒",
    layout="wide",
    initial_sidebar_state="expanded",
)

from document_processor import DocumentProcessor
from rag_engine import RAGEngine, DEFAULT_MODEL
from ui_components import (
    apply_custom_css, render_header, render_model_selector,
    render_source_cards, render_feedback_buttons
)
from auth import authenticate, get_accessible_teams, can_upload, can_manage_users, list_users, add_user, delete_user
from firewall import check_prompt
from logger import log_login, log_upload, log_query, log_feedback, log_error, get_feedback_report, get_query_stats

BASE_DIR   = Path(__file__).parent.parent
DB_DIR     = BASE_DIR / "db_storage"
UPLOAD_DIR = BASE_DIR / "uploaded_docs"
LOG_DIR    = BASE_DIR / "logs"
CONFIG_DIR = BASE_DIR / "config"

for d in [DB_DIR, UPLOAD_DIR, LOG_DIR, CONFIG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

for k, v in {
    "authenticated": False,
    "current_user":  None,
    "chat_history":  [],
    "indexed_docs":  [],
    "rag_ready":     False,
    "doc_summary":   "",
    "suggested_questions": [],
    "active_model":  DEFAULT_MODEL,
}.items():
    if k not in st.session_state:
        st.session_state[k] = v

apply_custom_css()

# ════════════════════════════════════════════════════════════════════════════════
# LOGIN
# ════════════════════════════════════════════════════════════════════════════════
if not st.session_state.authenticated:
    render_header()
    _, col, _ = st.columns([1, 1.1, 1])
    with col:
        st.markdown('<div class="login-card">', unsafe_allow_html=True)
        st.markdown('<p class="login-title">🔒 Sign In</p>', unsafe_allow_html=True)
        username = st.text_input("Username", placeholder="your_username")
        password = st.text_input("Password", type="password", placeholder="••••••••")
        if st.button("Sign In", use_container_width=True, type="primary"):
            user = authenticate(username, password)
            if user:
                st.session_state.authenticated = True
                st.session_state.current_user  = user
                log_login(username, True)
                st.rerun()
            else:
                log_login(username, False)
                st.error("Invalid username or password.")
        st.markdown("---")
        st.caption("Default accounts: **admin**/admin123 · **hukuk**/hukuk123 · **ik**/ik123 · **teknik**/teknik123")
        st.markdown('</div>', unsafe_allow_html=True)
    st.stop()

# ════════════════════════════════════════════════════════════════════════════════
# MAIN APP
# ════════════════════════════════════════════════════════════════════════════════
user = st.session_state.current_user
accessible_teams = get_accessible_teams(user)

@st.cache_resource(show_spinner=False)
def get_processor():
    return DocumentProcessor(upload_dir=str(UPLOAD_DIR))

@st.cache_resource(show_spinner=False)
def get_rag():
    return RAGEngine(db_dir=str(DB_DIR))

processor = get_processor()
rag       = get_rag()

render_header(user=user, model=st.session_state.active_model)

tabs_labels = ["💬 Chat", "📊 Analytics"]
if can_manage_users(user):
    tabs_labels.append("👥 Users")

tab_objs = st.tabs(tabs_labels)

# ════════════════════════════════════════════════════════════════════════════════
# TAB 1 — CHAT
# ════════════════════════════════════════════════════════════════════════════════
with tab_objs[0]:
    sb, main = st.columns([1, 3])

    with sb:
        st.markdown("### Documents")

        # Team selector
        selected_team = st.selectbox("Team / Folder", accessible_teams)

        # Model selector
        st.markdown("---")
        st.markdown("### Model")
        selected_model = render_model_selector(st.session_state.active_model)
        if selected_model != st.session_state.active_model:
            st.session_state.active_model = selected_model
            st.rerun()

        # Upload
        st.markdown("---")
        if can_upload(user):
            uploaded_files = st.file_uploader(
                "Upload Files",
                type=["pdf", "docx", "txt", "md"],
                accept_multiple_files=True,
            )
            if uploaded_files and st.button("Process & Index", use_container_width=True, type="primary"):
                prog = st.progress(0, text="Reading files...")
                all_chunks = []
                team_dir = UPLOAD_DIR / selected_team
                team_dir.mkdir(parents=True, exist_ok=True)

                for i, f in enumerate(uploaded_files):
                    path = team_dir / f.name
                    path.write_bytes(f.read())
                    prog.progress((i+1) / (len(uploaded_files)*3), text="Reading: " + f.name)
                    chunks = processor.process_file(str(path), team=selected_team)
                    all_chunks.extend(chunks)
                    label = selected_team + "/" + f.name
                    if label not in st.session_state.indexed_docs:
                        st.session_state.indexed_docs.append(label)

                prog.progress(0.66, text="Building vectors...")
                rag.add_documents(all_chunks)

                prog.progress(0.85, text="Generating summary...")
                sample = " ".join([c["text"] for c in all_chunks[:6]])
                summary, questions = rag.generate_summary_and_questions(sample, model=st.session_state.active_model)
                st.session_state.doc_summary = summary
                st.session_state.suggested_questions = questions
                st.session_state.rag_ready = True

                for f in uploaded_files:
                    log_upload(user, f.name, len(all_chunks), selected_team)

                prog.progress(1.0, text="Done!")
                time.sleep(0.4)
                prog.empty()
                st.success(str(len(uploaded_files)) + " file(s) indexed successfully.")
        else:
            st.info("Guest accounts cannot upload documents.")

        st.markdown("---")
        st.markdown("**Indexed Documents**")
        filtered = [d for d in st.session_state.indexed_docs if d.startswith(selected_team + "/")]
        if filtered:
            for doc in filtered:
                st.caption("📄 " + doc.split("/")[-1])
        else:
            st.caption("No documents in this folder.")

        st.markdown("---")
        top_k        = st.slider("Context chunks (Top-K)", 2, 8, 4)
        show_sources = st.toggle("Show Sources", value=True)
        show_scores  = st.toggle("Show Similarity Scores", value=True)

        st.markdown("---")
        if st.button("Clear Chat", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun()
        if st.button("Sign Out", use_container_width=True):
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.rerun()

    with main:
        # Summary & suggested questions
        if st.session_state.doc_summary:
            with st.expander("📋 Document Summary & Suggested Questions", expanded=True):
                c1, c2 = st.columns([2, 1])
                with c1:
                    st.info(st.session_state.doc_summary)
                with c2:
                    st.markdown("**Try asking:**")
                    for q in st.session_state.suggested_questions:
                        if st.button(q, use_container_width=True, key="sq_" + q[:15]):
                            st.session_state.chat_history.append({"role": "user", "content": q})
                            with st.spinner("Searching documents..."):
                                t0 = time.time()
                                result = rag.query(q, top_k=top_k, accessible_teams=accessible_teams, model=st.session_state.active_model)
                                ms = int((time.time()-t0)*1000)
                            st.session_state.chat_history.append({"role":"assistant","content":result["answer"],"sources":result["sources"]})
                            log_query(user, q, result["answer"], result["sources"], ms)
                            st.rerun()

        # Chat history
        for idx, msg in enumerate(st.session_state.chat_history):
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg["role"] == "assistant" and show_sources and msg.get("sources"):
                    with st.expander("Sources · " + str(len(msg["sources"])) + " chunks"):
                        render_source_cards(msg["sources"], show_scores)
                if msg["role"] == "assistant":
                    render_feedback_buttons(idx, msg["content"], user, log_feedback)

        # Input
        hint = "Ask something about your documents..." if st.session_state.rag_ready else "Upload a document first →"
        if prompt := st.chat_input(hint, disabled=not st.session_state.rag_ready):
            is_safe, reason = check_prompt(prompt, user)
            if not is_safe:
                st.error(reason)
            else:
                st.session_state.chat_history.append({"role": "user", "content": prompt})
                with st.chat_message("user"):
                    st.markdown(prompt)
                with st.chat_message("assistant"):
                    with st.spinner("Searching documents and generating answer..."):
                        t0 = time.time()
                        result = rag.query(prompt, top_k=top_k, accessible_teams=accessible_teams, model=st.session_state.active_model)
                        ms = int((time.time()-t0)*1000)
                    st.markdown(result["answer"])
                    if show_sources and result["sources"]:
                        with st.expander("Sources · " + str(len(result["sources"])) + " chunks"):
                            render_source_cards(result["sources"], show_scores)
                    render_feedback_buttons(len(st.session_state.chat_history), result["answer"], user, log_feedback)
                st.session_state.chat_history.append({"role":"assistant","content":result["answer"],"sources":result["sources"]})
                log_query(user, prompt, result["answer"], result["sources"], ms)

        if not st.session_state.rag_ready:
            st.markdown("""
<div class="empty-state">
    <div class="empty-icon">🔒</div>
    <h2>Your Data Stays Here</h2>
    <p>Upload a document on the left to get started. Nothing ever leaves your machine.</p>
    <div class="empty-steps">
        <div class="empty-step"><span class="step-num">1</span>Select a team folder</div>
        <div class="empty-step"><span class="step-num">2</span>Upload PDF, DOCX or TXT</div>
        <div class="empty-step"><span class="step-num">3</span>Click "Process & Index"</div>
        <div class="empty-step"><span class="step-num">4</span>Start asking questions</div>
    </div>
</div>""", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════════════════
# TAB 2 — ANALYTICS
# ════════════════════════════════════════════════════════════════════════════════
with tab_objs[1]:
    st.markdown("### System Analytics")
    fb = get_feedback_report()
    qs = get_query_stats()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Queries",       qs["total"])
    c2.metric("Satisfaction Rate",   str(fb["rate"]) + "%")
    c3.metric("Avg. Response Time",  str(qs["avg_duration_ms"]) + " ms")
    c4.metric("Avg. Match Score",    str(qs["avg_score"]))

    st.markdown("---")
    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown("#### Feedback Summary")
        st.markdown("👍 **Positive:** " + str(fb["positive"]) + "  ·  👎 **Negative:** " + str(fb["negative"]))
        if fb["by_team"]:
            st.markdown("**By Team:**")
            for team, counts in fb["by_team"].items():
                st.caption(team + " → 👍 " + str(counts.get("positive",0)) + " / 👎 " + str(counts.get("negative",0)))
        if fb["corrections"]:
            st.markdown("**Saved Corrections (Fine-tune Dataset):**")
            for c in fb["corrections"]:
                with st.expander("Q: " + c["q"][:60]):
                    st.caption("Correction: " + c["correction"])

    with col_b:
        st.markdown("#### Query Statistics")
        if qs["by_team"]:
            for team, count in qs["by_team"].items():
                st.caption(team + ": " + str(count) + " queries")
        if qs["recent"]:
            st.markdown("**Recent Queries:**")
            for q in qs["recent"]:
                st.caption(str(q.get("timestamp",""))[:16] + " · " + str(q.get("user","")) + " · " + str(q.get("question",""))[:60])

# ════════════════════════════════════════════════════════════════════════════════
# TAB 3 — USER MANAGEMENT (admin only)
# ════════════════════════════════════════════════════════════════════════════════
if can_manage_users(user) and len(tab_objs) > 2:
    with tab_objs[2]:
        st.markdown("### User Management")

        for u in list_users():
            cols = st.columns([2, 2, 2, 1])
            cols[0].write("**" + u["username"] + "**")
            cols[1].write(u["display_name"])
            cols[2].write("`" + u["role"] + "` / " + u["team"])
            if u["username"] != "admin":
                if cols[3].button("Remove", key="del_" + u["username"]):
                    delete_user(u["username"])
                    st.success(u["username"] + " removed.")
                    st.rerun()

        st.markdown("---")
        st.markdown("**Add New User**")
        c1, c2 = st.columns(2)
        nu = c1.text_input("Username")
        nd = c2.text_input("Display Name")
        np = c1.text_input("Password", type="password")
        nr = c2.selectbox("Role", ["team", "guest", "admin"])
        nt = c1.text_input("Team (e.g. legal, hr, tech)")

        if st.button("Add User", type="primary"):
            if nu and np and nt:
                ok = add_user(nu, np, nr, nt, nd or nu)
                st.success(nu + " added.") if ok else st.error("Username already exists.")
                if ok:
                    st.rerun()
            else:
                st.warning("Please fill all required fields.")
