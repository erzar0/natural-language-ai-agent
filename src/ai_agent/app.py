from pathlib import Path

import streamlit as st
from langchain_core.messages import HumanMessage

from ai_agent.agents.graph import AgentState, run_graph
from ai_agent.services.snowflake import SnowflakeService

# Set page configurations
st.set_page_config(
    page_title="SafeGraph Open Census AI Assistant",
    page_icon="❄️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Premium UI styling
st.markdown(
    """
    <style>
    .main-title {
        font-size: 2.8rem;
        font-weight: 800;
        background: linear-gradient(135deg, #00F2FE 0%, #4FACFE 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }
    .subtitle {
        font-size: 1.1rem;
        color: #94A3B8;
        margin-bottom: 1.8rem;
    }
    .glass-card {
        background: rgba(30, 41, 59, 0.4);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1.5rem;
    }
    .plan-badge {
        background: rgba(79, 172, 254, 0.12);
        border-left: 3px solid #4FACFE;
        border-radius: 6px;
        padding: 0.75rem 1rem;
        margin-bottom: 1rem;
        font-size: 0.9rem;
        color: #CBD5E1;
    }
    </style>
""",
    unsafe_allow_html=True,
)

# Sidebar
with st.sidebar:
    st.markdown("## ❄️ Snowflake Census Assistant")
    page = st.radio(
        "Navigation", ["❄️ Census Agent Chat", "📊 Database Schema & Index"]
    )
    st.divider()
    st.markdown("### Powered By")
    st.markdown("- **Python 3.14.0**")
    st.markdown("- **PydanticAI v2**")
    st.markdown("- **Snowflake Cloud Warehouse**")
    st.markdown("- **Google Gemma 31b**")

# Page Routing
if page == "❄️ Census Agent Chat":
    st.markdown(
        '<div class="main-title">Census AI Chat Assistant</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="subtitle">Ask natural language questions about '
        "US population, demographics, poverty, and commuting patterns.</div>",
        unsafe_allow_html=True,
    )

    # Initialize chat history
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "planner_history" not in st.session_state:
        st.session_state.planner_history = []
    if "query_history" not in st.session_state:
        st.session_state.query_history = []

    # Display chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("plan"):
                with st.expander("🗺️ View Query Plan"):
                    st.markdown(
                        f'<div class="plan-badge">{msg["plan"]}</div>',
                        unsafe_allow_html=True,
                    )
            if msg.get("sql"):
                with st.expander("🔍 View Generated SQL Query"):
                    st.code(msg["sql"], language="sql")

    # User Input
    input_placeholder = (
        "Ask about US Census data (e.g. poverty rate "
        "in Colbert County, AL in 2019)..."
    )
    if user_prompt := st.chat_input(input_placeholder):
        # Display user message
        with st.chat_message("user"):
            st.markdown(user_prompt)
        st.session_state.messages.append(
            {"role": "user", "content": user_prompt}
        )

        # Generate response — LangGraph planner → query pipeline
        with st.chat_message("assistant"):
            try:
                with SnowflakeService() as service:
                    initial_state = AgentState(
                        messages=[HumanMessage(content=user_prompt)],
                        snowflake=service,
                    )

                    with st.spinner("🗺️ Planning & executing query..."):
                        final_state = run_graph(initial_state)

                    query_plan = final_state.plan
                    agent_data = final_state.result

                    if query_plan:
                        plan_summary = (
                            f"**Tables:** {', '.join(query_plan.target_tables)}  \n"
                            f"**Columns:** {', '.join(query_plan.relevant_columns)}  \n"
                            f"**Geographic filter:**"
                            f" {query_plan.geographic_filter or '—'}  \n"
                            f"**Year:** {query_plan.year}  \n"
                            f"**Aggregation:** {query_plan.aggregation_hint or '—'}"
                        )
                        with st.expander("🗺️ Query Plan", expanded=False):
                            st.markdown(plan_summary)
                    else:
                        plan_summary = None

                    if agent_data and agent_data.success:
                        st.markdown(agent_data.explanation)
                        if agent_data.generated_sql:
                            with st.expander("🔍 View Generated SQL Query"):
                                st.code(agent_data.generated_sql, language="sql")

                        st.session_state.messages.append(
                            {
                                "role": "assistant",
                                "content": agent_data.explanation,
                                "plan": plan_summary,
                                "sql": agent_data.generated_sql,
                            }
                        )
                    else:
                        explanation = (
                            agent_data.explanation
                            if agent_data
                            else "Failed to resolve query."
                        )
                        st.error(explanation)
                        st.session_state.messages.append(
                            {"role": "assistant", "content": f"Error: {explanation}"}
                        )
            except Exception as e:
                error_msg = f"Unable to complete request. Error: {e}"
                st.error(error_msg)
                st.session_state.messages.append(
                    {"role": "assistant", "content": error_msg}
                )

elif page == "📊 Database Schema & Index":
    st.markdown(
        '<div class="main-title">Census Database Index</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="subtitle">Discovered Snowflake schemas, table '
        "justifications, and naming rules.</div>",
        unsafe_allow_html=True,
    )

    tab1, tab2 = st.tabs(
        ["📚 Naming Rules & Codes", "📂 Tables & Justifications"]
    )

    with tab1:
        st.markdown("### Naming Convention Reference")
        naming_path = Path("docs/naming_convention.md")
        if naming_path.exists():
            with naming_path.open(encoding="utf-8") as f:
                st.markdown(f.read())
        else:
            st.info("naming_convention.md file not found.")

    with tab2:
        st.markdown("### Tables & Justifications Reference")
        just_path = Path("docs/tables_justification.md")
        if just_path.exists():
            with just_path.open(encoding="utf-8") as f:
                st.markdown(f.read())
        else:
            st.info("tables_justification.md file not found.")
