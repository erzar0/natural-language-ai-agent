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

# Authentication Barrier
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    st.html(f"""
        <link href="https://fonts.googleapis.com" rel="preconnect">
        <link href="https://fonts.gstatic.com" rel="preconnect" crossorigin>
        <link href="{_FONT_URL}" rel="stylesheet">
        <style>
        html, body, [data-testid="stAppViewContainer"] {{
            background-color: #0b0f19 !important;
            background-image: radial-gradient(at 0% 0%, rgba(96, 165, 250, 0.04) 0px, transparent 50%),
                              radial-gradient(at 100% 100%, rgba(167, 139, 250, 0.04) 0px, transparent 50%) !important;
            font-family: 'Outfit', sans-serif !important;
        }}
        div[data-testid="stForm"] {{
            max-width: 440px !important;
            margin: 140px auto 0 !important;
            padding: 2.5rem !important;
            background: rgba(15, 23, 42, 0.55) !important;
            border: 1px solid rgba(255, 255, 255, 0.08) !important;
            border-radius: 20px !important;
            box-shadow: 0 12px 40px rgba(0,0,0,0.4) !important;
            backdrop-filter: blur(20px) !important;
        }}
        .login-title {{
            font-size: 2.2rem;
            font-weight: 800;
            background: linear-gradient(135deg, #60A5FA 0%, #C084FC 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.5rem;
            text-align: center;
            filter: drop-shadow(0 2px 8px rgba(96, 165, 250, 0.15));
        }}
        .login-desc {{
            font-size: 0.95rem;
            color: #94A3B8;
            margin-bottom: 1.8rem;
            text-align: center;
            line-height: 1.4;
        }}
        /* Customize Streamlit text input */
        div[data-testid="stTextInput"] input {{
            background-color: rgba(15, 23, 42, 0.7) !important;
            border: 1px solid rgba(96, 165, 250, 0.2) !important;
            border-radius: 12px !important;
            color: white !important;
            padding: 0.6rem 1rem !important;
        }}
        div[data-testid="stTextInput"] input:focus {{
            border-color: rgba(167, 139, 250, 0.45) !important;
            box-shadow: 0 0 10px rgba(167, 139, 250, 0.1) !important;
        }}
        /* Style form submit button */
        div[data-testid="stFormSubmitButton"] button {{
            background: linear-gradient(135deg, #60a5fa 0%, #8b5cf6 100%) !important;
            border: none !important;
            color: white !important;
            border-radius: 12px !important;
            padding: 0.65rem 1.2rem !important;
            font-size: 0.95rem !important;
            font-weight: 600 !important;
            transition: all 0.3s ease !important;
            box-shadow: 0 4px 15px rgba(96, 165, 250, 0.2) !important;
            cursor: pointer !important;
        }}
        div[data-testid="stFormSubmitButton"] button:hover {{
            transform: translateY(-2px) !important;
            box-shadow: 0 6px 20px rgba(96, 165, 250, 0.35) !important;
            filter: brightness(1.1) !important;
        }}
        </style>
    """)

    _, col, _ = st.columns([1, 4, 1])
    # Wrap input and submit inside a form to allow enter key submission
    with col, st.form("login_form", border=False):
        st.markdown(
            """
            <div class="login-title">🏛️ Census AI</div>
            <div class="login-desc">Please enter the access code to unlock the database querying interface.</div>
            """,
            unsafe_allow_html=True,
        )
        password = st.text_input(
            "Access Code",
            type="password",
            placeholder="Enter password...",
            label_visibility="collapsed",
        )
        submit = st.form_submit_button(
            "Unlock Database Access", use_container_width=True
        )
        if submit:
            if password == "LCs0xZ3c":
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("Incorrect password. Please try again.")
    st.stop()

st.html(f"""

    <link href="https://fonts.googleapis.com" rel="preconnect">
    <link href="https://fonts.gstatic.com" rel="preconnect" crossorigin>
    <link href="{_FONT_URL}" rel="stylesheet">
    <style>
    /* Global Background and Typography */
    html, body, [data-testid="stAppViewContainer"] {{
        background-color: #0b0f19 !important;
        background-image: radial-gradient(at 0% 0%, rgba(96, 165, 250, 0.04) 0px, transparent 50%),
                          radial-gradient(at 100% 100%, rgba(167, 139, 250, 0.04) 0px, transparent 50%) !important;
        font-family: 'Outfit', sans-serif !important;
    }}
    
    [data-testid="stHeader"] {{
        background: transparent !important;
    }}

    /* Center and constrain the main content column */
    [data-testid="stMainBlockContainer"], .block-container {{
        max-width: 880px !important;
        margin-left: auto !important;
        margin-right: auto !important;
        padding-top: 3rem !important;
        padding-bottom: 7rem !important;
    }}

    p, span, h1, h2, h3, div {{
        font-family: 'Outfit', sans-serif !important;
    }}

    /* Restore the Material icon font (the broad rule above forces Outfit onto
       every span, which makes icon glyphs render as their ligature text). */
    [data-testid="stIconMaterial"],
    span.material-symbols-rounded,
    span.material-symbols-outlined,
    span.material-icons {{
        font-family: 'Material Symbols Rounded', 'Material Symbols Outlined',
                     'Material Icons' !important;
    }}

    code, pre, [class*="stCode"] {{
        font-family: 'JetBrains Mono', monospace !important;
    }}

    /* Main Header Area */
    .main-title {{
        font-size: 2.6rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        background: linear-gradient(135deg, #60A5FA 0%, #C084FC 50%, #F472B6 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-top: 1rem;
        margin-bottom: 0.25rem;
        filter: drop-shadow(0 2px 8px rgba(96, 165, 250, 0.15));
    }}
    .subtitle {{
        font-size: 1.05rem;
        color: #94A3B8;
        text-align: center;
        margin-bottom: 2rem;
        max-width: 800px;
        margin-left: auto;
        margin-right: auto;
        line-height: 1.5;
    }}

    /* Chat Messages styling */
    [data-testid="stChatMessage"] {{
        background-color: rgba(255, 255, 255, 0.015) !important;
        border: 1px solid rgba(255, 255, 255, 0.04) !important;
        border-radius: 16px !important;
        padding: 1.25rem !important;
        margin-bottom: 1.25rem !important;
        backdrop-filter: blur(12px);
        transition: transform 0.2s ease, border-color 0.2s ease;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
    }}
    [data-testid="stChatMessage"]:hover {{
        border-color: rgba(96, 165, 250, 0.15) !important;
    }}
    [data-testid="chatAvatarIcon-user"] {{
        background: linear-gradient(135deg, #3B82F6 0%, #1D4ED8 100%) !important;
    }}
    [data-testid="chatAvatarIcon-assistant"] {{
        background: linear-gradient(135deg, #8B5CF6 0%, #6D28D9 100%) !important;
    }}

    /* Execution steps timeline */
    .step-row {{
        display: flex;
        align-items: center;
        gap: 0.8rem;
        padding: 0.55rem 0.85rem;
        border-radius: 10px;
        background: rgba(255, 255, 255, 0.01);
        border: 1px solid rgba(255, 255, 255, 0.02);
        margin-bottom: 0.5rem;
        font-size: 0.9rem;
    }}
    .step-row:hover {{
        background: rgba(255, 255, 255, 0.02);
        border-color: rgba(255, 255, 255, 0.04);
    }}
    .step-icon {{
        font-size: 1.15rem;
        display: flex;
        align-items: center;
        justify-content: center;
    }}
    .step-label {{
        font-weight: 700;
        color: #94A3B8;
        font-size: 0.78rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        min-width: 96px;
    }}
    .step-text {{
        flex: 1;
        color: #E2E8F0;
    }}
    .step-time {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        color: #64748B;
        background: rgba(255, 255, 255, 0.04);
        padding: 0.15rem 0.45rem;
        border-radius: 5px;
    }}

    /* Timing / Status Badges */
    .timing-badge {{
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        background: linear-gradient(135deg, rgba(96, 165, 250, 0.08) 0%, rgba(167, 139, 250, 0.08) 100%);
        border: 1px solid rgba(96, 165, 250, 0.25);
        border-radius: 20px;
        padding: 0.25rem 0.75rem;
        font-size: 0.8rem;
        color: #E2E8F0;
        font-weight: 500;
        margin-top: 0.5rem;
        margin-bottom: 0.75rem;
        box-shadow: 0 2px 10px rgba(96, 165, 250, 0.05);
    }}

    /* Custom Suggestion Button styling */
    div.stButton button {{
        background: linear-gradient(135deg, rgba(255, 255, 255, 0.02) 0%, rgba(255, 255, 255, 0.01) 100%) !important;
        border: 1px solid rgba(255, 255, 255, 0.05) !important;
        color: #E2E8F0 !important;
        border-radius: 12px !important;
        padding: 0.75rem 1.25rem !important;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
        font-weight: 500 !important;
        text-align: left !important;
        line-height: 1.4 !important;
    }}
    div.stButton button:hover {{
        border-color: rgba(167, 139, 250, 0.4) !important;
        background: linear-gradient(135deg, rgba(96, 165, 250, 0.05) 0%, rgba(167, 139, 250, 0.03) 100%) !important;
        transform: translateY(-2px);
        box-shadow: 0 4px 20px rgba(96, 165, 250, 0.1) !important;
        color: #FFFFFF !important;
    }}
    .suggestion-header {{
        font-size: 1rem;
        font-weight: 600;
        color: #C084FC;
        margin-top: 1rem;
        margin-bottom: 1rem;
        text-align: center;
    }}

    /* Expanders & details styling */
    .stExpander, div[data-testid="stExpander"] details {{
        background-color: rgba(15, 23, 42, 0.45) !important;
        border: 1px solid rgba(255, 255, 255, 0.05) !important;
        border-radius: 14px !important;
        margin-bottom: 0.8rem !important;
        overflow: hidden;
    }}

    /* Chat Input Bar */
    [data-testid="stBottomBlockContainer"],
    [data-testid="stChatInput"] {{
        max-width: 780px;
        margin-left: auto !important;
        margin-right: auto !important;
    }}
    div[data-testid="stChatInput"] {{
        border: 1px solid rgba(96, 165, 250, 0.15) !important;
        background-color: rgba(15, 23, 42, 0.85) !important;
        box-shadow: 0 6px 24px rgba(0, 0, 0, 0.3) !important;
        backdrop-filter: blur(18px);
        border-radius: 16px !important;
    }}
    div[data-testid="stChatInput"]:focus-within {{
        border-color: rgba(167, 139, 250, 0.45) !important;
        box-shadow: 0 6px 30px rgba(167, 139, 250, 0.18) !important;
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

_AVATARS = {"user": "🧑", "assistant": "🏛️"}


def _submit(prompt: str) -> None:
    """Persist a user turn and rerun so the answer is generated on a clean pass."""
    st.session_state.messages.append({"role": "user", "content": prompt})
    st.rerun()


# Replay chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"], avatar=_AVATARS.get(msg["role"])):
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

# Suggestion cards
if not st.session_state.messages:
    st.markdown(
        '<div class="suggestion-header">💡 Try asking one of these sample questions:</div>',
        unsafe_allow_html=True,
    )
    col1, col2 = st.columns(2)
    with col1:
        if st.button(
            "👥 What is the total population of Colbert County, Alabama in 2019?",
            use_container_width=True,
        ):
            _submit("What is the total population of Colbert County, Alabama in 2019?")
        if st.button(
            "📈 What percentage of households use public transit in Travis County in 2019?",
            use_container_width=True,
        ):
            _submit(
                "What percentage of households use public transit in "
                "Travis County, Texas in 2019?"
            )
    with col2:
        if st.button(
            "💰 What is the median household income in Travis County, Texas in 2019?",
            use_container_width=True,
        ):
            _submit(
                "What is the median household income in Travis County, Texas in 2019?"
            )
        if st.button(
            "🏘️ What is the median housing value in Autauga County, Alabama in 2019?",
            use_container_width=True,
        ):
            _submit(
                "What is the median housing value in Autauga County, Alabama in 2019?"
            )

if user_input := st.chat_input("Ask about US Census data…"):
    _submit(user_input)

# Generate a reply whenever the latest turn is an unanswered user message.
# Decoupling capture (above) from generation makes the flow rerun-safe and
# self-healing: an interrupted generation simply regenerates on the next pass.
if st.session_state.messages and st.session_state.messages[-1]["role"] == "user":
    with st.chat_message("assistant", avatar=_AVATARS["assistant"]):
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
