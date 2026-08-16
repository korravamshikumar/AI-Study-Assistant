"""
AI Study Assistant
-------------------
A Streamlit app that gives students instant explanations, answers, and
PDF summaries powered by the Google Gemini API, with persistent chat
history stored in SQLite.

Run with:
    streamlit run app.py
"""

import streamlit as st

import db
from config import MODEL_NAME
from gemini_helper import ask_gemini, summarize_text
from pdf_utils import extract_text_from_pdf

st.set_page_config(
    page_title="AI Study Assistant",
    page_icon="📚",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------
db.init_db()

LAST_SESSION_FILE = "last_session.txt"


def _load_last_session_id():
    """Read the last-active session id from disk, if any."""
    try:
        with open(LAST_SESSION_FILE, "r") as f:
            content = f.read().strip()
            return int(content) if content else None
    except (FileNotFoundError, ValueError):
        return None


def _save_last_session_id(session_id):
    """Persist the active session id so it survives page refreshes and
    Streamlit reruns (e.g. the dev server auto-reloading), instead of the
    conversation silently starting over as a brand new chat."""
    try:
        with open(LAST_SESSION_FILE, "w") as f:
            f.write(str(session_id) if session_id is not None else "")
    except OSError:
        pass


def set_active_session(session_id):
    """Single source of truth for switching the active chat session."""
    st.session_state.session_id = session_id
    _save_last_session_id(session_id)


if "session_id" not in st.session_state:
    # Resume the conversation the user was last in, rather than defaulting
    # to None (which previously could cause a new chat to be created every
    # time the app rerun/refreshed).
    remembered_id = _load_last_session_id()
    valid_ids = {s["id"] for s in db.list_sessions()}
    st.session_state.session_id = remembered_id if remembered_id in valid_ids else None
if "pending_summary" not in st.session_state:
    st.session_state.pending_summary = None

# ---------------------------------------------------------------------------
# Sidebar: API key status, chat history
# ---------------------------------------------------------------------------
with st.sidebar:
    st.title("📚 AI Study Assistant")
    st.caption("Instant explanations, summaries & Q&A powered by Gemini")

    api_key = st.text_input(
        "Google Gemini API key",
        type="password",
        help="Get a free key at https://aistudio.google.com/apikey. "
        "It's only used for this session and never saved to disk.",
        value=st.session_state.get("api_key", ""),
        placeholder="Paste your Gemini API key here",
    )
    st.session_state.api_key = api_key
    api_key_missing = not api_key

    model_name = MODEL_NAME

    st.divider()
    st.subheader("💬 Chat history")

    if st.button("➕ New chat", use_container_width=True):
        new_id = db.create_session("New chat")
        set_active_session(new_id)
        st.rerun()

    sessions = db.list_sessions()
    if sessions:
        st.caption("Tap a chat below to keep talking in it — asking a new "
                    "question does NOT start a new chat on its own.")
        for s in sessions:
            cols = st.columns([5, 1])
            label = s["title"] if s["title"] else "Untitled chat"
            is_active = s["id"] == st.session_state.session_id
            if cols[0].button(
                ("👉 " if is_active else "") + label,
                key=f"session_{s['id']}",
                use_container_width=True,
            ):
                set_active_session(s["id"])
                st.rerun()
            if cols[1].button("🗑️", key=f"del_{s['id']}"):
                db.delete_session(s["id"])
                if st.session_state.session_id == s["id"]:
                    set_active_session(None)
                st.rerun()
    else:
        st.caption("No conversations yet. Start a new chat or ask a question below.")

    st.divider()
    st.caption(
        "Tip: upload a PDF in the 'PDF Summarizer' tab to turn lecture "
        "notes or textbook chapters into a quick summary, revision notes, "
        "or a self-test quiz."
    )

# Make sure there's always an active session once the user starts chatting
if st.session_state.session_id is None and sessions:
    set_active_session(sessions[0]["id"])

# ---------------------------------------------------------------------------
# Main area
# ---------------------------------------------------------------------------
tab_chat, tab_pdf = st.tabs(["💬 Chat", "📄 PDF Summarizer"])

# ----- Chat tab -------------------------------------------------------------
with tab_chat:
    if api_key_missing:
        st.info("Enter your Gemini API key in the sidebar to get started.")
    else:
        if st.session_state.session_id is None:
            set_active_session(db.create_session("New chat"))

        history = db.get_messages(st.session_state.session_id)
        current_session = next(
            (s for s in db.list_sessions() if s["id"] == st.session_state.session_id),
            None,
        )
        if current_session:
            st.caption(f"Continuing: **{current_session['title']}**")

        for msg in history:
            with st.chat_message("user" if msg["role"] == "user" else "assistant"):
                st.markdown(msg["content"])

        question = st.chat_input("Ask a question, request an explanation, or paste text to study...")
        if question:
            db.add_message(st.session_state.session_id, "user", question)

            # Auto-title new chats from the first message
            current = next(
                (s for s in db.list_sessions() if s["id"] == st.session_state.session_id),
                None,
            )
            if current and current["title"] == "New chat":
                short_title = question.strip()[:40] + ("..." if len(question) > 40 else "")
                db.rename_session(st.session_state.session_id, short_title)

            with st.chat_message("user"):
                st.markdown(question)

            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    try:
                        answer = ask_gemini(api_key, model_name, history, question)
                    except Exception as e:
                        answer = f"⚠️ Something went wrong calling the Gemini API: {e}"
                st.markdown(answer)

            db.add_message(st.session_state.session_id, "assistant", answer)
            st.rerun()

# ----- PDF Summarizer tab ---------------------------------------------------
with tab_pdf:
    st.subheader("Summarize a PDF")
    st.caption(
        "Upload lecture slides, textbook chapters, or notes and get an "
        "AI-generated summary, structured revision notes, or a self-test quiz."
    )

    if api_key_missing:
        st.info("Enter your Gemini API key in the sidebar to get started.")
    else:
        uploaded_file = st.file_uploader("Upload a PDF", type=["pdf"])
        output_mode = st.radio(
            "What do you want?",
            options=["summary", "notes", "quiz"],
            format_func=lambda x: {
                "summary": "📝 Quick summary",
                "notes": "🗂️ Structured revision notes",
                "quiz": "❓ Self-test quiz",
            }[x],
            horizontal=True,
        )

        if uploaded_file and st.button("Generate", type="primary"):
            with st.spinner("Reading PDF..."):
                text = extract_text_from_pdf(uploaded_file.read())

            if not text.strip():
                st.error(
                    "Couldn't extract any text from this PDF. It may be a "
                    "scanned/image-only document that needs OCR first."
                )
            else:
                with st.spinner("Asking Gemini to summarize..."):
                    try:
                        result = summarize_text(api_key, model_name, text, mode=output_mode)
                    except Exception as e:
                        result = f"⚠️ Something went wrong calling the Gemini API: {e}"
                st.session_state.pending_summary = (uploaded_file.name, output_mode, result)

        if st.session_state.pending_summary:
            fname, mode, result = st.session_state.pending_summary
            st.divider()
            st.markdown(f"### Result for `{fname}`")
            st.markdown(result)

            if st.button("💾 Save this to chat history"):
                if st.session_state.session_id is None:
                    set_active_session(db.create_session(f"PDF: {fname}"))
                db.add_message(
                    st.session_state.session_id,
                    "user",
                    f"[Uploaded PDF: {fname}] Please generate a {mode}.",
                )
                db.add_message(st.session_state.session_id, "assistant", result)
                st.success("Saved to chat history! Switch to the Chat tab to continue the conversation.")
                st.session_state.pending_summary = None