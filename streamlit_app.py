"""Streamlit UI: request form -> (pause: clarifying questions) -> market brief.
Run: streamlit run streamlit_app.py"""
import json
import uuid

import streamlit as st
from langgraph.types import Command

import app.store as store_mod
from app.graph import build_graph

QUESTION_KEYS = ("role_type", "seniority", "remote")        # same order as the questions in clarify.py

st.set_page_config(page_title="Talent Market Scout", layout="wide")

@st.cache_resource
def get_agent():
    store = store_mod.get_store()
    return build_graph(store), store                          # one graph (and MemorySaver) for all reruns

graph, store = get_agent()
ss = st.session_state
ss.setdefault("phase", "form")          # form -> clarify -> done (or error)
ss.setdefault("thread", uuid.uuid4().hex)
ss.setdefault("questions", [])
ss.setdefault("result", None)
ss.setdefault("error", None)
ss.setdefault("user_id", "guest-" + uuid.uuid4().hex[:6])   # fresh ID per visitor, so saved preferences are not shared

def advance(payload):
    """Run or resume the graph on this session's thread, then move to the right phase."""
    try:
        with st.spinner("Searching postings and analysing the market (this can take a few minutes)..."):
            out = graph.invoke(payload, {"configurable": {"thread_id": ss.thread}})
    except Exception as e:                                    # show the real reason, never a blank page
        ss.phase, ss.error = "error", f"{type(e).__name__}: {e}"
        return
    if out.get("__interrupt__"):
        ss.phase, ss.questions = "clarify", out["__interrupt__"][0].value["questions"]
    else:
        ss.phase, ss.result = "done", {"brief": out["brief"], "markdown": out["brief_markdown"]}

def reset():
    ss.phase, ss.thread, ss.result, ss.error = "form", uuid.uuid4().hex, None, None

st.title("Talent Market Scout")
st.caption("Hiring request in, evidence-backed market brief out. Every number is computed in Python from real postings.")

with st.sidebar:
    st.subheader("Session")
    ss.user_id = st.text_input("User ID (for saved preferences)", value=ss.user_id, key="user_id_input", help="Same ID = same saved preferences. Type a name to reuse it later.")
    item = store.get(("user_prefs", ss.user_id), "profile")
    st.write("Saved preferences:", item.value if item else "none yet")
    st.write("Memory backend:", store_mod.BACKEND)
    st.write("Thread:", ss.thread[:8])
    if st.button("New request", key="reset"):
        reset()
        st.rerun()

if ss.phase == "form":
    with st.form("request"):
        c1, c2 = st.columns(2)
        role = c1.text_input("Role", key="role", placeholder="Data Analyst")
        location = c2.text_input("Location", key="location", placeholder="Bangalore")
        c3, c4, c5 = st.columns(3)
        seniority = c3.selectbox("Seniority (optional)", ["", "junior", "mid", "senior"], key="seniority")
        remote = c4.selectbox("Work mode (optional)", ["", "remote", "hybrid", "on-site"], key="remote")
        currency = c5.text_input("Currency (optional)", key="currency", placeholder="INR")
        go = st.form_submit_button("Build market brief", key="start")
    if go:
        if not role.strip() or not location.strip():
            st.warning("Role and location are both needed.")
        else:
            req = {"role": role.strip(), "location": location.strip(), "seniority": seniority,
                   "remote": remote, "currency": currency.strip().upper()}
            advance({"user_id": ss.user_id, "request": {k: v for k, v in req.items() if v}})
            st.rerun()

elif ss.phase == "clarify":
    st.info("The agent paused: your request is ambiguous. Answer what you can (blank answers are allowed).")
    with st.form("clarify"):
        answers = {k: st.text_input(q, key=f"ans_{k}") for q, k in zip(ss.questions, QUESTION_KEYS)}
        resume = st.form_submit_button("Resume", key="resume")
    if resume:
        given = {k: v.strip() for k, v in answers.items() if v.strip()}
        advance(Command(resume=given or {"skipped": True}))      # never resume with {}: LangGraph reads it as an id map
        st.rerun()

elif ss.phase == "error":
    st.error(ss.error)
    st.button("Try again", key="retry", on_click=reset)

else:
    b = ss.result["brief"]
    o, band = b["hiring_outlook"], b["recommendations"]["salary_band"]
    m1, m2, m3 = st.columns(3)
    m1.metric("Hiring outlook", o["rating"])
    m2.metric("Postings analysed", b["run_notes"]["postings_analysed"])
    m3.metric(f"Median salary ({band['currency']}, annual)",
              f"{band['median']:,.0f}" if band["status"] == "ok" else "insufficient data")
    tab_brief, tab_json, tab_evidence = st.tabs(["Brief", "JSON", "Evidence"])
    with tab_brief:
        head, sep, tail = ss.result["markdown"].partition("**Processing log**")   # keep the technical log out of the way
        st.markdown(head)
        if sep:
            with st.expander("Processing log (technical details)"):
                st.markdown(tail)
        st.download_button("Download Markdown", ss.result["markdown"], "brief.md", key="dl_md")
    with tab_json:
        st.json(b, expanded=False)
        st.download_button("Download JSON", json.dumps(b, indent=2, ensure_ascii=False), "brief.json", key="dl_json")
    with tab_evidence:
        st.caption("Every posting behind the numbers (IDs match insights[].posting_ids in the JSON).")
        st.dataframe([{"id": k, **v} for k, v in b["evidence"].items()])
