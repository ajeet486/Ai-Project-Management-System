import streamlit as st
import requests
import uuid

# Configuration
API_BASE_URL = "http://127.0.0.1:8000/api/v1"

st.set_page_config(
    page_title="Secure Agentic AI Project Manager",
    page_icon="🛡️",
    layout="wide"
)

st.title("🛡️ Secure Agentic Project Management Assistant")
st.caption("Powered by Groq Llama-3.3-70B • LangGraph State Machine • Model Context Protocol (MCP)")

# Initialize session states
if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = str(uuid.uuid4())[:8]

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Hello! I am your Secure Project Assistant. I can search emails (Gmail), read documentation (Notion), track blockers and tickets (Jira), and execute authorized updates with strict security guardrails."
        }
    ]

# Sidebar Controls
with st.sidebar:
    st.header("⚙️ Security & Profile")
    user_role = st.selectbox(
        "User RBAC Role:",
        ["project_member", "viewer", "project_lead", "admin"],
        index=0,
        help="RBAC controls tool permissions. 'viewer' has read-only access. 'project_lead' can approve sensitive writes."
    )
    
    st.divider()
    st.subheader("🔗 Active MCP Connectors")
    st.markdown("✅ **Gmail MCP**: Search, read, draft, send (with approval)")
    st.markdown("✅ **Notion MCP**: Search docs, specs, create pages")
    st.markdown("✅ **Jira MCP**: Search issues, check blockers, status updates")
    
    st.divider()
    if st.button("Clear Chat Session"):
        st.session_state.messages = []
        st.session_state.conversation_id = str(uuid.uuid4())[:8]
        st.rerun()

# Display chat messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "citations" in msg and msg["citations"]:
            with st.expander("🔍 View Raw Evidence Metadata"):
                st.json(msg["citations"])

# Chat Input
if prompt := st.chat_input("Ask about sprints, blockers, Jira tickets, or Gmail discussions..."):
    # Append user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Call FastAPI backend
    payload = {
        "query": prompt,
        "conversation_id": st.session_state.conversation_id,
        "user_role": user_role,
        "confirm_sensitive_actions": False
    }

    with st.chat_message("assistant"):
        with st.spinner("Analyzing query, dispatching MCP tools & validating security guardrails..."):
            try:
                response = requests.post(f"{API_BASE_URL}/chat", json=payload, timeout=60)
                if response.status_code == 200:
                    data = response.json()
                    bot_text = data.get("response", "")
                    citations = data.get("citations", [])
                    needs_confirmation = data.get("needs_confirmation", False)
                    warnings = data.get("warnings", [])

                    st.markdown(bot_text)
                    if warnings:
                        st.info(f"Guardrail notices: {', '.join(warnings)}")

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": bot_text,
                        "citations": citations
                    })

                    # If human approval is required for sensitive write action
                    if needs_confirmation:
                        st.warning("⚠️ Sensitive operation pending approval.")
                        col1, col2 = st.columns(2)
                        with col1:
                            if st.button("✅ Confirm & Execute Action", key="confirm_btn"):
                                confirm_payload = {
                                    "query": prompt,
                                    "conversation_id": st.session_state.conversation_id,
                                    "user_role": user_role,
                                    "confirm_sensitive_actions": True
                                }
                                conf_resp = requests.post(f"{API_BASE_URL}/chat", json=confirm_payload, timeout=60)
                                if conf_resp.status_code == 200:
                                    st.success("Action authorized and executed.")
                                    st.markdown(conf_resp.json().get("response", ""))
                        with col2:
                            st.button("❌ Deny Action", key="deny_btn")

                else:
                    st.error(f"Error {response.status_code}: {response.text}")
            except Exception as e:
                st.error(f"Could not connect to FastAPI server at {API_BASE_URL}. Ensure it is running on port 8000. Details: {e}")
