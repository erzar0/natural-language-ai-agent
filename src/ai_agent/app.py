import logging
import time

import streamlit as st
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage

from ai_agent.agents.graph import AgentState, stream_graph
from ai_agent.services.column_index import warm_up
from ai_agent.services.snowflake import SnowflakeService

logger = logging.getLogger(__name__)

st.set_page_config(
    page_title="Census AI",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

_FONT_URL = (
    "https://fonts.googleapis.com/css2?"
    "family=Outfit:wght@300;400;500;600;700"
    "&family=JetBrains+Mono:wght@400;500"
    "&display=swap"
)

st.html(f"""
    <link href="https://fonts.googleapis.com" rel="preconnect">
    <link href="https://fonts.gstatic.com" rel="preconnect" crossorigin>
    <link href="{_FONT_URL}" rel="stylesheet">
    <style>
    html, body, [class*="css"] {{ font-family: 'Outfit', sans-serif; }}
    code, pre, [class*="stCode"] {{ font-family: 'JetBrains Mono', monospace !important; }}

    .main-title {{
        font-size: 2.2rem;
        font-weight: 700;
        background: linear-gradient(135deg, #60A5FA 0%, #A78BFA 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }}
    .subtitle {{
        font-size: 0.95rem;
        color: #64748B;
        margin-bottom: 1.5rem;
    }}

    .step-row {{
        display: flex;
        align-items: flex-start;
        gap: 0.65rem;
        padding: 0.45rem 0;
        border-bottom: 1px solid rgba(255,255,255,0.04);
        font-size: 0.88rem;
        color: #CBD5E1;
    }}
    .step-row:last-child {{ border-bottom: none; }}
    .step-icon {{ font-size: 1rem; flex-shrink: 0; margin-top: 0.05rem; }}
    .step-label {{ color: #94A3B8; font-size: 0.78rem; min-width: 76px; }}
    .step-text {{ flex: 1; }}
    .step-time {{
        color: #475569;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        white-space: nowrap;
    }}

    .timing-badge {{
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        background: rgba(96, 165, 250, 0.08);
        border: 1px solid rgba(96, 165, 250, 0.2);
        border-radius: 20px;
        padding: 0.2rem 0.65rem;
        font-size: 0.78rem;
        color: #93C5FD;
        margin-top: 0.75rem;
        margin-bottom: 0.5rem;
    }}

    .sql-label {{
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: #818CF8;
        margin: 0.25rem 0 0.35rem;
    }}

    .answer-card {{
        background: rgba(96, 165, 250, 0.04);
        border: 1px solid rgba(96, 165, 250, 0.12);
        border-radius: 12px;
        padding: 1rem 1.25rem;
        margin-top: 0.5rem;
    }}
    .answer-card p:last-child {{ margin-bottom: 0; }}

    /* Tighten the SQL code block so it reads as a compact attachment */
    div[data-testid="stExpander"] details {{
        border-radius: 10px;
        border-color: rgba(129, 140, 248, 0.25);
    }}

    /* Center the chat input and give it a comfortable max width */
    [data-testid="stBottomBlockContainer"],
    [data-testid="stChatInput"] {{
        max-width: 760px;
        margin-left: auto !important;
        margin-right: auto !important;
    }}
    [data-testid="stChatInput"] {{
        border-radius: 14px;
    }}
    </style>
""")


@st.cache_resource
def _warm_up_index() -> None:
    warm_up()


_warm_up_index()


@st.cache_resource
def get_snowflake_service() -> SnowflakeService:
    """Establish and cache a single shared Snowflake connection."""
    service = SnowflakeService()
    service.connect()
    return service


st.markdown(
    '<div class="main-title">🏛️ Census AI</div>',
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="subtitle">Ask natural language questions about US population, '
    "demographics, income, and housing — answered live from Snowflake Census data.</div>",
    unsafe_allow_html=True,
)

if "messages" not in st.session_state:
    st.session_state.messages = []

# Replay chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "assistant":
            if msg.get("thinking"):
                with st.expander("🧠 Thinking process", expanded=False):
                    st.markdown(msg["thinking"], unsafe_allow_html=True)
            if msg.get("elapsed"):
                st.markdown(
                    f'<div class="timing-badge">⏱ {msg["elapsed"]:.2f}s</div>',
                    unsafe_allow_html=True,
                )
            if msg.get("sql"):
                with st.expander("🔍 Generated SQL", expanded=False):
                    st.code(msg["sql"], language="sql")
            st.markdown(msg["content"])
        else:
            st.markdown(msg["content"])

# Chat input
if user_prompt := st.chat_input("Ask about US Census data…"):
    with st.chat_message("user"):
        st.markdown(user_prompt)
    st.session_state.messages.append({"role": "user", "content": user_prompt})

    with st.chat_message("assistant"):
        t_start = time.perf_counter()

        steps_html_parts: list[str] = []

        def _step(icon: str, label: str, text: str, elapsed: float) -> None:
            steps_html_parts.append(
                f'<div class="step-row">'
                f'<span class="step-icon">{icon}</span>'
                f'<span class="step-label">{label}</span>'
                f'<span class="step-text">{text}</span>'
                f'<span class="step-time">+{elapsed:.1f}s</span>'
                f"</div>"
            )

        thinking_placeholder = st.empty()

        def _render_thinking(extra_html: str = "") -> None:
            inner = "".join(steps_html_parts) + extra_html
            thinking_placeholder.markdown(
                f'<details open><summary style="cursor:pointer;color:#94A3B8;'
                f'font-size:0.85rem;">🧠 Thinking process</summary>'
                f'<div style="padding:0.5rem 0">{inner}</div></details>',
                unsafe_allow_html=True,
            )

        try:
            service = get_snowflake_service()

            _step("🛡️", "Guardrail", "Checking the question is in scope…", 0.0)
            _render_thinking()

            # Pass the full conversation (incl. this turn) so follow-ups have context.
            history: list[AnyMessage] = [
                HumanMessage(content=m["content"])
                if m["role"] == "user"
                else AIMessage(content=m["content"])
                for m in st.session_state.messages
            ]
            initial_state = AgentState(messages=history, snowflake=service)

            plan = None
            result = None
            verification = None
            guardrail = None

            for node_name, node_output in stream_graph(initial_state):
                elapsed_so_far = time.perf_counter() - t_start

                if node_name == "guardrail":
                    guardrail = node_output.get("guardrail")
                    if guardrail and guardrail.allowed:
                        _step("✅", "In scope", "Question accepted.", elapsed_so_far)
                    elif guardrail:
                        _step(
                            "🚫",
                            "Blocked",
                            f"{guardrail.category}: out of scope.",
                            elapsed_so_far,
                        )
                    _render_thinking()

                elif node_name == "planner":
                    plan = node_output.get("plan")
                    if plan:
                        _step(
                            "📋",
                            "Plan ready",
                            f"Tables: {', '.join(plan.target_tables)}",
                            elapsed_so_far,
                        )
                    else:
                        _step(
                            "⚠️", "No plan", "Planner returned no plan.", elapsed_so_far
                        )
                    _render_thinking()

                elif node_name == "query":
                    result = node_output.get("result")
                    retry = node_output.get("retry_count", 1)
                    tables = plan.target_tables if plan else []
                    label = "Snowflake" if retry == 1 else f"Retry {retry - 1}"
                    icon = "❄️" if (result and result.success) else "⚠️"
                    detail = (
                        f"Executed SQL against {', '.join(tables)}"
                        if tables
                        else "Executed SQL"
                    )
                    _step(icon, label, detail, elapsed_so_far)
                    _render_thinking()

                elif node_name == "verifier":
                    verification = node_output.get("verification")
                    if verification and verification.verified:
                        _step("✅", "Verified", verification.reason, elapsed_so_far)
                    elif verification:
                        _step("🔁", "Rejected", verification.reason, elapsed_so_far)
                    _render_thinking()

            elapsed = time.perf_counter() - t_start
            _render_thinking()

            # Collapse thinking and show final answer
            thinking_html = "".join(steps_html_parts)
            thinking_placeholder.empty()

            with st.expander("🧠 Thinking process", expanded=False):
                st.markdown(
                    f'<div style="padding:0.25rem 0">{thinking_html}</div>',
                    unsafe_allow_html=True,
                )

            st.markdown(
                f'<div class="timing-badge">⏱ {elapsed:.2f}s total</div>',
                unsafe_allow_html=True,
            )

            if guardrail and not guardrail.allowed:
                st.markdown(guardrail.refusal)
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": guardrail.refusal,
                        "elapsed": elapsed,
                    }
                )
            elif result and result.success:
                sql = result.generated_sql
                if sql:
                    with st.expander("🔍 Generated SQL", expanded=False):
                        st.code(sql, language="sql")

                st.markdown(result.explanation)
                if verification and not verification.verified:
                    st.warning(
                        f"⚠️ This answer may not fully address your question: "
                        f"{verification.reason}"
                    )

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": result.explanation,
                        "thinking": (
                            f'<div style="padding:0.25rem 0">{thinking_html}</div>'
                        ),
                        "elapsed": elapsed,
                        "sql": result.generated_sql,
                    }
                )
            else:
                explanation = (
                    result.explanation if result else "Failed to resolve query."
                )
                st.error(explanation)
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": f"Error: {explanation}",
                        "elapsed": elapsed,
                    }
                )

        except Exception:
            elapsed = time.perf_counter() - t_start
            logger.exception("Unhandled error while answering question")
            _step("❌", "Error", "Something went wrong.", elapsed)
            _render_thinking()
            error_msg = (
                "Sorry — something went wrong while answering that. Please try "
                "again, or rephrase your question."
            )
            st.error(error_msg)
            st.session_state.messages.append(
                {"role": "assistant", "content": error_msg}
            )
