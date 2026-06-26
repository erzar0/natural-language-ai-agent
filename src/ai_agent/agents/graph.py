from typing import Annotated, Any

from langchain_core.messages import AnyMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field


class AgentState(BaseModel):
    messages: Annotated[list[AnyMessage], add_messages] = Field(
        default_factory=list
    )
    context: dict = Field(default_factory=dict)


def call_model(_state: Any) -> dict[str, Any]:
    """Agent node that generates a response."""
    # This is a skeleton node. In a real app, you would run the LLM here.
    return {
        "messages": [
            {
                "role": "assistant",
                "content": "Hello! I am a skeleton LangGraph agent.",
            }
        ]
    }


def should_continue(_state: Any) -> str:
    """Conditional router node."""
    # Simple router that terminates immediately in the skeleton
    return "end"


# Build the state graph
workflow = StateGraph(AgentState)

# Add nodes
workflow.add_node("agent", call_model)  # pyrefly: ignore

# Define edges
workflow.add_edge(START, "agent")
workflow.add_edge("agent", END)

# Compile graph
graph = workflow.compile()
