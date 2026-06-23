"""
Retail Agent — unified agentic assistant.

Creates a LangChain agent that dynamically selects tools based on the
user's query (personal shopping OR customer support).
"""

from __future__ import annotations

from langchain.agents import create_agent

from prompts.prompts import SYSTEM_PROMPT
from tools.product_tools import search_products, get_product
from tools.order_tools import get_order
from tools.return_tools import evaluate_return


# ---------------------------------------------------------------------------
# Tool registry
# ---------------------------------------------------------------------------

ALL_TOOLS = [
    search_products,
    get_product,
    get_order,
    evaluate_return,
]


# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(llm):
    """Build and return the Retail AI Assistant agent.

    Args:
        llm: A LangChain-compatible chat model instance (e.g. ChatOpenAI,
             ChatGroq, ChatNVIDIA) or a model string identifier
             (e.g. "openai:gpt-4o").

    Returns:
        A compiled LangGraph agent ready to handle user messages.
    """
    agent = create_agent(
        model=llm,
        tools=ALL_TOOLS,
        system_prompt=SYSTEM_PROMPT,
    )

    return agent
