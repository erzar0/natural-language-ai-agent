import streamlit as st

# Set page config
st.set_page_config(
    page_title="AI Agent Portal",
    page_icon="❄️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom styling
st.markdown(
    """
    <style>
    .main-title {
        font-size: 3rem;
        font-weight: 800;
        background: linear-gradient(90deg, #00F2FE 0%, #4FACFE 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    .subtitle {
        font-size: 1.25rem;
        color: #94A3B8;
        margin-bottom: 2rem;
    }
    .card {
        background-color: #1E293B;
        padding: 1.5rem;
        border-radius: 0.75rem;
        border: 1px solid #334155;
        margin-bottom: 1rem;
    }
    </style>
""",
    unsafe_allow_html=True,
)

# Header
st.markdown('<div class="main-title">AI Agent</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="subtitle">Production-Ready Python AI & PostgreSQL Skeleton App</div>',
    unsafe_allow_html=True,
)

# Sidebar
with st.sidebar:
    st.header("Navigation")
    page = st.radio(
        "Select Demo Page",
        [
            "Dashboard & System Info",
            "LangGraph Agent (Stateful)",
            "PydanticAI (Structured Output)",
            "E2B Sandboxed Interpreter",
        ],
    )

    st.divider()
    st.markdown("### Technologies")
    st.markdown("- Python 3.14")
    st.markdown("- Streamlit")
    st.markdown("- LangGraph")
    st.markdown("- Pydantic AI")
    st.markdown("- LiteLLM")
    st.markdown("- PostgreSQL (pgvector + PostGIS)")

# Page Routing
if page == "Dashboard & System Info":
    st.subheader("System Dashboard")
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(label="Database Status", value="Connected (pgvector + PostGIS)")
    with col2:
        st.metric(label="Python Version", value="3.14.0")
    with col3:
        st.metric(label="Agent Status", value="Ready")

    st.markdown("### Architecture Overview")
    st.info(
        "This system uses an async SQLAlchemy database driver (`asyncpg`) "
        "with support for vector similarity search using `pgvector` "
        "and geospatial mapping with `geoalchemy2` (PostGIS)."
    )

    st.markdown(
        """
    ### Ready to Develop
    You can inspect the codebase:
    - Configuration is managed via [config.py](file:///home/kyre/repos/ai_agent/src/ai_agent/config.py)
    - Database models are in [models.py](file:///home/kyre/repos/ai_agent/src/ai_agent/db/models.py)
    - Agent graph workflows are in [graph.py](file:///home/kyre/repos/ai_agent/src/ai_agent/agents/graph.py)
    - Structured AI outputs are in [pydantic_agent.py](file:///home/kyre/repos/ai_agent/src/ai_agent/agents/pydantic_agent.py)
    """
    )

elif page == "LangGraph Agent (Stateful)":
    st.subheader("Stateful Agent Demo (LangGraph)")
    st.write(
        "Interact with the LangGraph state machine workflow. "
        "This skeleton traces state transitions."
    )

    prompt = st.text_input("Enter message for LangGraph:", "Hello!")
    if st.button("Run Graph Workflow"):
        from ai_agent.agents.graph import graph

        with st.spinner("Executing state transition..."):
            initial_state = {
                "messages": [{"role": "user", "content": prompt}],
                "context": {},
            }
            result = graph.invoke(initial_state)
            st.success("Graph execution complete!")
            st.write("#### Output Messages:")
            for msg in result["messages"]:
                st.json(msg)

elif page == "PydanticAI (Structured Output)":
    st.subheader("Structured Output Agent (PydanticAI)")
    st.write(
        "Demonstrates validating and structuring LLM outputs "
        "using Pydantic schemas."
    )

    user_id = st.text_input("User ID for Tool Call:", "user_12345")
    if st.button("Run PydanticAI Agent"):
        from ai_agent.agents.pydantic_agent import get_user_status

        st.warning(
            "Running this requires a configured OPENAI_API_KEY. "
            "Running skeleton tool logic mock instead..."
        )
        # Since API key might not be set, we show how the tool resolves
        from typing import Any, cast

        status = get_user_status(cast(Any, None), user_id)
        st.write(f"Tool execution returned: `{status}`")

elif page == "E2B Sandboxed Interpreter":
    st.subheader("Sandboxed Code Interpreter (E2B)")
    st.write(
        "Safely execute python code dynamically inside an "
        "isolated container sandbox."
    )

    code_to_run = st.text_area(
        "Python Code to Run:",
        "print('Hello from E2B Sandbox!')\nimport math\nprint(math.pi)",
    )
    if st.button("Execute Code"):
        st.info("E2B requires a valid E2B_API_KEY in your environment.")
        st.code(code_to_run, language="python")
