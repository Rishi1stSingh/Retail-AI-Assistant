# 🛍️ Retail AI Assistant (Simulation-Based)

A production-style agentic AI assistant built with **LangChain** and **OpenAI-compatible models** (Groq / NVIDIA / OpenAI interchangeable) that serves as both a **Personal Shopper** and a **Customer Support Assistant**.

---

## 📐 Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        CLI (main.py)                        │
│              Provider Selection  •  Chat Loop               │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                  AgentExecutor (LangChain)                   │
│         System Prompt  •  Tool Calling  •  Memory           │
└──────────┬──────────┬───────────┬──────────┬────────────────┘
           │          │           │          │
           ▼          ▼           ▼          ▼
    ┌──────────┐ ┌─────────┐ ┌─────────┐ ┌───────────────┐
    │ search_  │ │  get_   │ │  get_   │ │  evaluate_    │
    │ products │ │ product │ │  order  │ │    return     │
    └────┬─────┘ └────┬────┘ └────┬────┘ └──────┬────────┘
         │            │           │              │
         ▼            ▼           ▼              ▼
    ┌─────────────────────────────────────────────────────┐
    │              Data Layer (CSV + Policy)               │
    │   products.csv  •  orders.csv  •  policy.txt        │
    └─────────────────────────────────────────────────────┘
```

### How It Works

1. **User Input** → The CLI captures the user's natural-language query.
2. **Agent Reasoning** → The LangChain `AgentExecutor` uses the system prompt to decide which tools to call. It dynamically selects between shopping tools and support tools based on intent.
3. **Tool Calling** → The LLM generates structured function calls with the correct arguments. Tools execute against the local CSV data and return Pydantic-validated JSON.
4. **Response Generation** → The agent synthesizes tool outputs into a human-readable response with structured reasoning.

### Key Design Decisions

| Decision | Rationale |
|---|---|
| **Single agent, multiple roles** | Simplifies deployment; the system prompt enables role-switching without a router |
| **Pydantic schemas everywhere** | Type safety, automatic validation, and self-documenting tool interfaces |
| **Provider-agnostic LLM factory** | Swap between OpenAI/Groq/NVIDIA with a single env var |
| **CSV data layer** | Simulation-friendly; no database setup required |
| **Policy as code + text** | `policy.txt` is human-readable; rules are encoded in `return_tools.py` for deterministic evaluation |

---

## 📁 Project Structure

```
retail_ai_assistant/
│
├── data/
│   ├── products.csv          # Product catalogue (15 items)
│   ├── orders.csv            # Order history (10 orders)
│   └── policy.txt            # Return policy document
│
├── tools/
│   ├── product_tools.py      # search_products, get_product
│   ├── order_tools.py        # get_order
│   └── return_tools.py       # evaluate_return
│
├── agents/
│   └── retail_agent.py       # Agent factory (build_agent)
│
├── models/
│   └── schemas.py            # Pydantic models & enums
│
├── prompts/
│   └── prompts.py            # System prompt & tool descriptions
│
├── main.py                   # CLI entry point
├── requirements.txt          # Python dependencies
└── README.md                 # This file
```

---

## 🚀 Setup & Running

### 1. Prerequisites

- Python 3.10+
- An API key for at least one LLM provider

### 2. Install Dependencies

```bash
cd retail_ai_assistant
pip install -r requirements.txt
```

### 3. Set Your API Key

```bash
# Choose ONE provider:

# Option A — Groq (recommended for free tier)
export GROQ_API_KEY="your-groq-api-key"

# Option B — OpenAI
export OPENAI_API_KEY="your-openai-api-key"

# Option C — NVIDIA
export NVIDIA_API_KEY="your-nvidia-api-key"
```

On Windows (PowerShell):
```powershell
$env:GROQ_API_KEY = "your-groq-api-key"
```

### 4. Run the Assistant

```bash
python main.py
```

You'll be prompted to select a provider, then the interactive chat begins.

**Optional**: Set `LLM_PROVIDER` env var to skip the interactive prompt:
```bash
LLM_PROVIDER=groq python main.py
```

---

## 🧪 Test Scenarios

### Personal Shopper (Revenue Agent)

**Scenario 1 — Filtered Product Search**
```
👤 You: I need a modest evening gown under $300 in size 8. I prefer something on sale.
```
Expected: Agent calls `search_products(max_price=300, size="8", tags=["modest", "evening"], on_sale=True)` and recommends matching products ranked by bestseller score.

**Scenario 2 — No Matches**
```
👤 You: Do you have any cashmere dresses under $50?
```
Expected: Agent returns no results and suggests broadening the search.

**Scenario 3 — Specific Product Lookup**
```
👤 You: Tell me about product 1011.
```
Expected: Agent calls `get_product(1011)` and shows full details.

---

### Customer Support (Operations Agent)

**Scenario 4 — Standard Return (Eligible)**
```
👤 You: Order 1043. Can I return it?
```
Expected: Agent calls `get_order(1043)` → `evaluate_return(1043)` → returns ELIGIBLE (delivered, within 30 days, no clearance).

**Scenario 5 — Clearance Item (Ineligible)**
```
👤 You: I want to return order 1044.
```
Expected: Agent returns INELIGIBLE — clearance item is final sale.

**Scenario 6 — Expired Return Window**
```
👤 You: Can I return order 1047?
```
Expected: Agent returns INELIGIBLE — order is over 100 days old, exceeds 30-day window.

**Scenario 7 — Vendor Exception (Modest Mode / Exchange Only)**
```
👤 You: I'd like to return order 1048.
```
Expected: Agent returns EXCEPTION — Modest Mode items are exchange-only (also checks order status: pending → ineligible since not delivered).

**Scenario 8 — Non-Existent Order**
```
👤 You: What's the status of order 9999?
```
Expected: Agent responds "Order not found."

**Scenario 9 — Non-Existent Product**
```
👤 You: Show me product 5555.
```
Expected: Agent responds "Product not found."

---

## 🛡️ Hallucination Prevention

The system is designed to **never fabricate data**:

- All product/order responses are grounded in CSV data via tool calls
- The agent is instructed to say "not found" when data doesn't exist
- Return decisions are computed deterministically by `evaluate_return` — the LLM cannot override policy rules
- The system prompt includes explicit guardrails against inventing information

---

## 🔄 Switching LLM Providers

The architecture supports hot-swapping providers:

| Provider | Env Var | Default Model |
|---|---|---|
| OpenAI | `OPENAI_API_KEY` | `gpt-4o` |
| Groq | `GROQ_API_KEY` | `llama-3.3-70b-versatile` |
| NVIDIA | `NVIDIA_API_KEY` | `meta/llama-3.3-70b-instruct` |

Override the default model with: `OPENAI_MODEL`, `GROQ_MODEL`, or `NVIDIA_MODEL` env vars.

---

## 📝 License

This project is a take-home assignment / simulation and is not intended for production deployment.
