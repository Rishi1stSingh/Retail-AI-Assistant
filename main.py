"""
Retail AI Assistant — CLI entry point.

Provides an interactive chat loop with provider selection (OpenAI / Groq / NVIDIA).
"""

from __future__ import annotations

import os
import sys

# Ensure the project root is on the Python path so relative imports work
sys.path.insert(0, os.path.dirname(__file__))

from agents.retail_agent import build_agent



# ---------------------------------------------------------------------------
# LLM factory
# ---------------------------------------------------------------------------

def _create_llm(provider: str):
    """Create a LangChain chat model based on the chosen provider.

    Supported providers:
        - openai   → uses OPENAI_API_KEY
        - groq     → uses GROQ_API_KEY
        - nvidia   → uses NVIDIA_API_KEY
    """
    provider = provider.strip().lower()

    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=os.getenv("OPENAI_MODEL", "gpt-4o"),
            temperature=0,
        )

    elif provider == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(
            model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            temperature=0,
        )

    elif provider == "nvidia":
        from langchain_nvidia_ai_endpoints import ChatNVIDIA
        return ChatNVIDIA(
            model=os.getenv("NVIDIA_MODEL", "meta/llama-3.3-70b-instruct"),
            temperature=0,
        )

    else:
        print(f"❌ Unknown provider: '{provider}'. Choose from: openai, groq, nvidia")
        sys.exit(1)


# ---------------------------------------------------------------------------
# CLI loop
# ---------------------------------------------------------------------------

BANNER = r"""
╔══════════════════════════════════════════════════════════════╗
║              🛍️  RETAIL AI ASSISTANT  🛍️                    ║
║                                                              ║
║   Personal Shopper  •  Customer Support  •  Return Policy    ║
║                                                              ║
║   Type your question and press Enter.                        ║
║   Type 'quit' or 'exit' to leave.                            ║
╚══════════════════════════════════════════════════════════════╝
"""


def main() -> None:
    """Run the interactive CLI chat loop."""

    # --- Provider selection ---
    provider = os.getenv("LLM_PROVIDER", "").strip().lower()
    if not provider:
        print("\n🔧  Select LLM Provider:")
        print("   1) openai")
        print("   2) groq")
        print("   3) nvidia")
        choice = input("\nEnter provider name or number [default: groq]: ").strip()
        mapping = {"1": "openai", "2": "groq", "3": "nvidia"}
        provider = mapping.get(choice, choice) or "groq"

    print(f"\n⚡ Initializing with provider: {provider}")
    llm = _create_llm(provider)
    agent = build_agent(llm)

    print(BANNER)

    # Maintain conversation history as a list of message dicts
    messages: list[dict] = []

    while True:
        try:
            user_input = input("\n👤 You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\n👋 Goodbye!")
            break

        if not user_input:
            continue

        if user_input.lower() in {"quit", "exit", "q"}:
            print("\n👋 Goodbye!")
            break

        try:
            # Append the user message to history
            messages.append({"role": "user", "content": user_input})

            # Invoke the agent with the full message history
            result = agent.invoke({"messages": messages})

            # Extract the final AI response from the returned messages
            output_messages = result.get("messages", [])

            # Find the last AI text message (skip tool calls / tool results)
            assistant_reply = ""
            for msg in reversed(output_messages):
                # Handle both object-style and dict-style messages
                if hasattr(msg, "type"):
                    msg_type = msg.type
                    msg_content = msg.content
                elif isinstance(msg, dict):
                    msg_type = msg.get("role", msg.get("type", ""))
                    msg_content = msg.get("content", "")
                else:
                    continue

                if msg_type in ("ai", "assistant") and msg_content:
                    assistant_reply = msg_content
                    break

            if not assistant_reply:
                assistant_reply = "I wasn't able to generate a response. Please try again."

            print(f"\n🤖 Assistant:\n{assistant_reply}")

            # Update messages with the full conversation from the agent
            # so future turns have proper context (including tool interactions)
            def _msg_attr(m, attr, default=""):
                """Safely extract an attribute from a LangChain message or dict."""
                if hasattr(m, attr):
                    return getattr(m, attr, default)
                if isinstance(m, dict):
                    return m.get(attr, default)
                return default

            messages = [
                {"role": _msg_attr(m, "type", "user") or _msg_attr(m, "role", "user"),
                 "content": _msg_attr(m, "content", "")}
                for m in output_messages
                if (_msg_attr(m, "type") or _msg_attr(m, "role")) in ("human", "user", "ai", "assistant")
                and _msg_attr(m, "content")
            ]

        except Exception as e:
            print(f"\n❌ Error: {e}")
            print("   Please try rephrasing your question.")


if __name__ == "__main__":
    main()
