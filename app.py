#!/usr/bin/env python3
"""
Streamlit Web UI for the Persona-Adaptive Customer Support Agent
Run: streamlit run app.py
"""

import sys
import os
from pathlib import Path
import json

sys.path.insert(0, str(Path(__file__).parent / "src"))

import streamlit as st
from agent import SupportAgent

# ── Page config ────────────────────────────────────────────────
st.set_page_config(
    page_title="Support Agent | AdSparkx AI",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

PERSONA_COLORS = {
    "Technical Expert": "#06b6d4",
    "Frustrated User": "#ef4444",
    "Business Executive": "#f59e0b"
}

PERSONA_ICONS = {
    "Technical Expert": "💻",
    "Frustrated User": "😤",
    "Business Executive": "💼"
}

# ── CSS ────────────────────────────────────────────────────────
st.markdown("""
<style>
.main { background: #0f172a; }
.stApp { background: #0f172a; color: #e2e8f0; }
.chat-msg-user {
    background: #1e293b;
    border-left: 3px solid #3b82f6;
    padding: 12px 16px;
    border-radius: 8px;
    margin: 8px 0;
}
.chat-msg-agent {
    background: #1e293b;
    border-left: 3px solid #10b981;
    padding: 12px 16px;
    border-radius: 8px;
    margin: 8px 0;
}
.persona-badge {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 0.8rem;
    font-weight: 700;
    margin-bottom: 8px;
}
.escalation-box {
    background: #450a0a;
    border: 2px solid #ef4444;
    border-radius: 8px;
    padding: 16px;
    margin: 8px 0;
}
.source-chip {
    display: inline-block;
    background: #1e3a5f;
    color: #93c5fd;
    padding: 2px 8px;
    border-radius: 12px;
    font-size: 0.75rem;
    margin: 2px;
}
</style>
""", unsafe_allow_html=True)


# ── Session state ───────────────────────────────────────────────
def get_agent():
    if "agent" not in st.session_state:
        agent = SupportAgent()
        agent.initialize()
        st.session_state.agent = agent
    return st.session_state.agent

if "messages" not in st.session_state:
    st.session_state.messages = []
if "turn_results" not in st.session_state:
    st.session_state.turn_results = []


# ── Sidebar ─────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🤖 Support Agent")
    st.markdown("**Persona-Adaptive AI** powered by Gemini + RAG")
    st.divider()

    st.markdown("### About Personas")
    st.markdown("""
**💻 Technical Expert**  
Detailed, technical responses with root cause analysis.

**😤 Frustrated User**  
Empathetic, simple language, action-oriented.

**💼 Business Executive**  
Concise, impact-focused, no jargon.
    """)
    st.divider()

    st.markdown("### Try these queries")
    example_queries = [
        "I'm getting 401 Unauthorized on all my API calls",
        "I've tried resetting my password 5 times and NOTHING WORKS!!!",
        "What's the business impact of the current outage and when will it be fixed?",
        "How do I configure SSO with Azure AD?",
        "I need a refund for my last charge immediately",
        "Can you explain the JWT token refresh flow?",
        "How long will this downtime affect our operations?"
    ]
    for q in example_queries:
        if st.button(q, key=f"ex_{q[:20]}", use_container_width=True):
            st.session_state.pending_query = q

    st.divider()
    if st.button("🔄 Reset Session", use_container_width=True, type="secondary"):
        agent = get_agent()
        agent.reset_session()
        st.session_state.messages = []
        st.session_state.turn_results = []
        st.rerun()

    if st.button("🔃 Reload Knowledge Base", use_container_width=True):
        agent = get_agent()
        agent.rag.ingest(force_reload=True)
        st.success("Knowledge base reloaded!")


# ── Main UI ─────────────────────────────────────────────────────
st.markdown("# 🤖 Persona-Adaptive Customer Support Agent")
st.markdown("*Powered by Google Gemini · ChromaDB RAG · Adaptive Persona Detection*")
st.divider()

# Display chat history
for i, (msg, result) in enumerate(zip(st.session_state.messages, st.session_state.turn_results)):
    # User message
    st.markdown(f'<div class="chat-msg-user">👤 <strong>You:</strong> {msg}</div>', unsafe_allow_html=True)

    # Persona badge
    persona = result["persona"]
    color = PERSONA_COLORS.get(persona, "#64748b")
    icon = PERSONA_ICONS.get(persona, "🤖")
    st.markdown(
        f'<span class="persona-badge" style="background:{color}22; color:{color}; border:1px solid {color};">'
        f'{icon} {persona} · {result["persona_confidence"]:.0%} confidence</span>',
        unsafe_allow_html=True
    )

    # Sources
    if result["sources"]:
        sources_html = " ".join([
            f'<span class="source-chip">📄 {s["source"]}</span>'
            for s in result["sources"][:3]
        ])
        st.markdown(f"**Sources:** {sources_html}", unsafe_allow_html=True)

    # Response
    if result["escalated"]:
        st.markdown(
            f'<div class="escalation-box">🚨 <strong>ESCALATED TO HUMAN SUPPORT</strong><br><br>'
            f'{result["response"]}</div>',
            unsafe_allow_html=True
        )
        if result["handoff_summary"]:
            with st.expander("📋 View Human Handoff Summary (JSON)"):
                st.code(result["handoff_summary"], language="json")
    else:
        st.markdown(f'<div class="chat-msg-agent">🤖 <strong>Agent:</strong><br><br>{result["response"]}</div>', unsafe_allow_html=True)

    # Metrics expander
    with st.expander(f"📊 Turn {i+1} Details", expanded=False):
        col1, col2, col3 = st.columns(3)
        col1.metric("Persona", persona)
        col2.metric("Persona Confidence", f"{result['persona_confidence']:.0%}")
        col3.metric("Retrieval Confidence", f"{result['retrieval_confidence']:.0%}")

        if result["sources"]:
            st.markdown("**Retrieved Chunks:**")
            for s in result["sources"]:
                st.markdown(f"- `{s['source']}` → *{s['section']}* (relevance: {s['score']:.0%})")

        st.markdown("**Persona Scores:**")
        scores = result.get("persona_scores", {})
        for p, score in scores.items():
            icon_p = PERSONA_ICONS.get(p, "")
            st.progress(float(score), text=f"{icon_p} {p}: {score:.3f}")

    st.divider()


# ── Input ────────────────────────────────────────────────────────
pending = st.session_state.pop("pending_query", None)

user_input = st.chat_input("Type your support question here...")

if pending:
    user_input = pending

if user_input:
    agent = get_agent()

    if agent.is_escalated:
        st.warning("This session has been escalated. Please reset to start a new conversation.")
    else:
        with st.spinner("🔍 Detecting persona · Retrieving documents · Generating response..."):
            result = agent.process_message(user_input)

        st.session_state.messages.append(user_input)
        st.session_state.turn_results.append(result)
        st.rerun()
