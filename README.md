# 🎬 AutoStream Conversational AI Agent

A production-grade conversational AI sales agent for **AutoStream** — an automated video editing SaaS for content creators. Built with **LangGraph**, **Groq (Llama 3.1)**, and a custom RAG pipeline.

---

## 🚀 How to Run Locally

### 1. Prerequisites
- Python 3.9+
- A free [Groq API key](https://console.groq.com/)

### 2. Clone & Install

```bash
git clone https://github.com/yourusername/autostream-agent.git
cd autostream-agent

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure API Key

Create a `.env` file in the project root:

```bash
GROQ_API_KEY=your_groq_api_key_here
```

### 4. Run the Agent

```bash
python main.py
```

### 5. Example Session

```
You: Hi, tell me about your pricing
Aria: AutoStream has two plans — Basic at $29/month (10 videos, 720p) 
      and Pro at $79/month (unlimited videos, 4K + AI captions)...

You: That sounds great, I want to try the Pro plan for my YouTube channel
Aria: Awesome! I'd love to get you set up. First, what's your name?

You: Alex Johnson
Aria: Nice to meet you, Alex! What's the best email address to reach you at?

You: alex@gmail.com
Aria: Which platform do you primarily create content for?

You: YouTube
✅ Lead captured successfully: Alex Johnson, alex@gmail.com, YouTube
```

---

## 🏗️ Architecture Explanation

### Why LangGraph?

LangGraph was chosen over vanilla LangChain or AutoGen because it provides **explicit, inspectable state management** via a typed `StateGraph`. Each conversation turn passes through a well-defined state object (`AgentState`) that tracks intent, lead collection progress, and collected fields — making the flow auditable and debuggable. Unlike AutoGen's multi-agent model (better suited for task decomposition), LangGraph's single-graph approach maps cleanly onto a linear sales conversation with conditional branching.

### How State is Managed

The `AgentState` TypedDict holds:
- **`messages`**: Full conversation history using LangGraph's `add_messages` reducer, enabling multi-turn memory across 5–6+ turns without manual history management.
- **`intent`**: Detected intent of the latest message (`greeting`, `product_inquiry`, `high_intent`).
- **`lead_*` fields**: Incrementally collected name, email, and platform values.
- **`collecting_lead` / `awaiting_field`**: Finite-state flags controlling the lead collection flow, ensuring the mock API is only called after all three values are confirmed.

The graph has two nodes — `detect_intent` → `agent` — executed sequentially each turn. State is persisted in memory across turns via LangGraph's native state passing.

### RAG Pipeline

A lightweight keyword-scoring retriever queries a local `knowledge_base.json` file. No external vector database is needed — chunks are pre-built from the KB at startup and scored by keyword overlap with the user query. Top-3 chunks are injected into the LLM system prompt as grounding context.

---

## 📱 WhatsApp Deployment via Webhooks

To deploy this agent on WhatsApp, you would use the **WhatsApp Business Cloud API** (Meta) with a webhook integration:

### Architecture

```
User (WhatsApp) → Meta Cloud API → Webhook (FastAPI) → AutoStream Agent → Response
```

### Step-by-Step

1. **Set up Meta Developer App**: Register at [developers.facebook.com](https://developers.facebook.com), create a WhatsApp Business app, and get a phone number ID + access token.

2. **Create Webhook Endpoint** (FastAPI example):

```python
from fastapi import FastAPI, Request
import httpx

app = FastAPI()
sessions = {}  # In-memory session store (use Redis in production)

@app.post("/webhook")
async def whatsapp_webhook(req: Request):
    body = await req.json()
    
    # Extract message & sender ID
    message = body["entry"][0]["changes"][0]["value"]["messages"][0]
    sender_id = message["from"]
    user_text = message["text"]["body"]
    
    # Load or create session state
    state = sessions.get(sender_id, create_initial_state())
    state["messages"].append(HumanMessage(content=user_text))
    
    # Run agent
    state = graph.invoke(state)
    sessions[sender_id] = state  # Persist state per user
    
    # Extract and send reply
    reply = [m for m in state["messages"] if isinstance(m, AIMessage)][-1].content
    await send_whatsapp_message(sender_id, reply)
    return {"status": "ok"}
```

3. **Send reply back** using Meta's Messages API:
```python
async def send_whatsapp_message(to: str, text: str):
    async with httpx.AsyncClient() as client:
        await client.post(
            f"https://graph.facebook.com/v18.0/{PHONE_NUMBER_ID}/messages",
            headers={"Authorization": f"Bearer {ACCESS_TOKEN}"},
            json={"messaging_product": "whatsapp", "to": to, 
                  "type": "text", "text": {"body": text}}
        )
```

4. **Register Webhook** in Meta Developer Portal, pointing to your public HTTPS URL (use [ngrok](https://ngrok.com) for local testing).

5. **Session persistence**: Replace the in-memory `sessions` dict with **Redis** for production to survive server restarts.

### Key Considerations
- Verify webhook with `GET /webhook` (Meta sends a challenge token on setup)
- Handle 24-hour messaging window (use template messages for re-engagement)
- Rate limiting: implement per-sender throttling to avoid API abuse

---

## 🎬 Demo Video

[Watch the demo here](https://drive.google.com/file/d/1iBiFNFu1S1mTza2VtwbcIArfyjSCeV21/view?usp=drive_link)

---

## 📁 Project Structure

```
autostream-agent/
├── main.py              # CLI entry point
├── agent.py             # LangGraph agent (state, nodes, graph)
├── rag.py               # RAG pipeline (knowledge retrieval)
├── tools.py             # mock_lead_capture() and other tools
├── knowledge_base.json  # Local knowledge base (pricing, policies, FAQs)
├── requirements.txt     # Python dependencies
├── .env.example         # API key template (actual .env not committed)
├── .gitignore
└── README.md
```

---

## 🧠 Intent Classification

| Intent | Examples |
|--------|---------|
| `greeting` | "Hi", "Hello", "Hey there" |
| `product_inquiry` | "What's the pricing?", "Do you offer refunds?", "What's in Pro plan?" |
| `high_intent` | "I want to try Pro", "Sign me up", "I'm ready to get started" |

---

## ⚙️ Tech Stack

| Component | Technology |
|-----------|------------|
| Language | Python 3.9+ |
| Agent Framework | LangGraph |
| LLM | Groq — Llama 3.1 8B Instant |
| RAG | Custom keyword-scoring retriever |
| Knowledge Base | Local JSON file |
| State Management | LangGraph `StateGraph` with TypedDict |

> **Note on LLM choice:** ---

> **Note on LLM Choice:** While the specification lists GPT-4o-mini, Gemini 1.5 Flash, 
> and Claude 3 Haiku, these services currently require a paid balance or have regional 
> restrictions that prevented immediate deployment. I have implemented the agent using 
> Groq (Llama 3.1 8B) as a high-performance, equivalent alternative.
>
> Crucially, the system is built to be **LLM-agnostic**: The LangGraph state machine, 
> RAG retrieval logic, and tool-calling schemas are decoupled from the model provider. 
> Switching to any of the originally listed models simply requires updating the LLM 
> instantiation in `agent.py`, demonstrating the modularity and production-readiness 
> of the architecture.

---

## 📜 License

MIT License — free to use and modify.
