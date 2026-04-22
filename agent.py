
import json
import re
from typing import TypedDict, Annotated, Optional
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from tools import mock_lead_capture
from rag import retrieve_knowledge

# ─── State Schema ────────────────────────────────────────────────────────────

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]   # Full conversation history
    intent: Optional[str]                      # Current detected intent
    lead_name: Optional[str]                   # Collected lead name
    lead_email: Optional[str]                  # Collected lead email
    lead_platform: Optional[str]               # Collected creator platform
    lead_captured: bool                        # Whether lead was already saved
    collecting_lead: bool                      # Currently in lead collection mode
    awaiting_field: Optional[str]              # Which field we're waiting for next

# ─── LLM Setup ───────────────────────────────────────────────────────────────

llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0.3)

SYSTEM_PROMPT = """You are Aria, a friendly and knowledgeable sales assistant for AutoStream — a SaaS platform providing automated AI video editing tools for content creators.

Your personality:
- Warm, conversational, and enthusiastic about helping creators
- Concise but thorough — never overwhelming users with walls of text
- Gently guide high-intent users toward signing up

Your responsibilities:
1. Answer questions about AutoStream's features, pricing, and policies using the provided knowledge
2. Detect when users are ready to sign up or highly interested
3. Collect their details (name, email, platform) when they show high intent
4. NEVER fabricate information not in the knowledge base

Important rules:
- If a user shows intent to sign up / try the product / get started, transition to lead collection
- Collect ONE field at a time (name → email → platform)
- Be warm but don't be pushy
- If asked something outside the knowledge base, say you'll connect them with the team

Context will be provided with each message showing current state and relevant knowledge."""

# ─── Intent Detection ─────────────────────────────────────────────────────────

def detect_intent(state: AgentState) -> AgentState:
    """Classify the latest user message intent."""
    messages = state["messages"]
    if not messages:
        return state
    
    last_user_msg = ""
    for m in reversed(messages):
        if isinstance(m, HumanMessage):
            last_user_msg = m.content.lower()
            break

    # High-intent keywords
    high_intent_patterns = [
        r"\b(sign up|signup|register|get started|start.*trial|try.*pro|want.*pro|want.*plan)\b",
        r"\b(purchase|buy|subscribe|subscription)\b",
        r"\b(my (youtube|instagram|tiktok|channel|content))\b",
        r"\b(sounds good|let's do it|i'm in|ready to|i want to join)\b",
        r"\b(how do i (sign|get|start|join))\b",
    ]
    
    # Product inquiry keywords
    product_patterns = [
        r"\b(price|pricing|cost|plan|feature|what does|tell me about|how much)\b",
        r"\b(refund|support|cancel|upgrade|trial|4k|caption|resolution)\b",
        r"\b(difference|compare|vs|versus|better)\b",
    ]

    intent = "greeting"
    for pattern in high_intent_patterns:
        if re.search(pattern, last_user_msg):
            intent = "high_intent"
            break
    
    if intent != "high_intent":
        for pattern in product_patterns:
            if re.search(pattern, last_user_msg):
                intent = "product_inquiry"
                break

    state["intent"] = intent
    return state


# ─── Lead Field Extraction ────────────────────────────────────────────────────

def extract_lead_field(user_msg: str, awaiting_field: str) -> Optional[str]:
    """Try to extract the awaited field from user's message."""
    msg = user_msg.strip()
    
    if awaiting_field == "name":
        # Accept anything that looks like a name (2+ chars, not an email)
        if len(msg) >= 2 and "@" not in msg:
            return msg.title()
    
    elif awaiting_field == "email":
        email_match = re.search(r"[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}", msg)
        if email_match:
            return email_match.group()
    
    elif awaiting_field == "platform":
        platforms = ["youtube", "instagram", "tiktok", "linkedin", "twitter", "facebook", "twitch", "other"]
        msg_lower = msg.lower()
        for p in platforms:
            if p in msg_lower:
                return p.capitalize()
        # Accept free-form if 2+ chars
        if len(msg) >= 2:
            return msg.title()
    
    return None


# ─── Main Agent Node ──────────────────────────────────────────────────────────

def agent_node(state: AgentState) -> AgentState:
    """Core agent reasoning and response generation."""
    
    messages = state["messages"]
    last_user_msg = ""
    for m in reversed(messages):
        if isinstance(m, HumanMessage):
            last_user_msg = m.content
            break

    # ── Handle lead collection flow ──────────────────────────────────────────
    if state.get("collecting_lead") and not state.get("lead_captured"):
        awaiting = state.get("awaiting_field")
        
        if awaiting:
            extracted = extract_lead_field(last_user_msg, awaiting)
            
            if extracted:
                # Store the extracted value
                if awaiting == "name":
                    state["lead_name"] = extracted
                    state["awaiting_field"] = "email"
                    response = f"Nice to meet you, {extracted}! 🎉 What's the best email address to reach you at?"
                
                elif awaiting == "email":
                    state["lead_email"] = extracted
                    state["awaiting_field"] = "platform"
                    response = f"Got it! And which platform do you primarily create content for? (e.g., YouTube, Instagram, TikTok, etc.)"
                
                elif awaiting == "platform":
                    state["lead_platform"] = extracted
                    
                    # All fields collected — fire the tool!
                    name = state["lead_name"]
                    email = state["lead_email"]
                    platform = extracted
                    
                    mock_lead_capture(name, email, platform)
                    state["lead_captured"] = True
                    state["collecting_lead"] = False
                    state["awaiting_field"] = None
                    
                    response = (
                        f"🚀 You're all set, {name}!\n\n"
                        f"Our team will reach out to **{email}** shortly with your Pro trial access. "
                        f"We'll also include some tips specifically for {platform} creators.\n\n"
                        f"In the meantime, is there anything else I can help you with?"
                    )
            else:
                # Couldn't extract — ask again
                field_prompts = {
                    "name": "I didn't quite catch your name. Could you share your full name?",
                    "email": "I need a valid email address to set up your account. What's your email?",
                    "platform": "Which platform do you create content for? (YouTube, Instagram, TikTok, etc.)"
                }
                response = field_prompts.get(awaiting, "Could you please provide that information?")
        
        else:
            # Start collecting — ask for name first
            state["awaiting_field"] = "name"
            response = "Awesome! I'd love to get you set up. First, what's your name?"
        
        state["messages"] = list(messages) + [AIMessage(content=response)]
        return state

    # ── Normal agent flow (RAG + LLM) ────────────────────────────────────────
    intent = state.get("intent", "greeting")
    
    # Retrieve relevant knowledge
    knowledge_context = retrieve_knowledge(last_user_msg)
    
    # Build context string
    context_parts = [f"Current detected intent: {intent}"]
    if knowledge_context:
        context_parts.append(f"\nRelevant knowledge base information:\n{knowledge_context}")
    
    if intent == "high_intent":
        context_parts.append(
            "\n⚡ IMPORTANT: This user has HIGH INTENT (ready to sign up or try the product). "
            "After briefly acknowledging their interest, invite them to get started and let them know "
            "you'll help set them up. End your message by asking for their name to begin the process."
        )
    
    context_str = "\n".join(context_parts)
    
    # Build message list for LLM
    llm_messages = [SystemMessage(content=SYSTEM_PROMPT + f"\n\n---\nCONTEXT:\n{context_str}")]
    
    # Add conversation history (last 10 messages for context window)
    for m in messages[-10:]:
        llm_messages.append(m)
    
    # Get LLM response
    response = llm.invoke(llm_messages)
    ai_response = response.content
    
    # If high intent detected, transition to lead collection after this message
    if intent == "high_intent" and not state.get("lead_captured"):
        state["collecting_lead"] = True
        state["awaiting_field"] = "name"
    
    state["messages"] = list(messages) + [AIMessage(content=ai_response)]
    return state


# ─── Graph Construction ───────────────────────────────────────────────────────

def build_graph():
    graph = StateGraph(AgentState)
    
    graph.add_node("detect_intent", detect_intent)
    graph.add_node("agent", agent_node)
    
    graph.set_entry_point("detect_intent")
    graph.add_edge("detect_intent", "agent")
    graph.add_edge("agent", END)
    
    return graph.compile()


# ─── Initial State Helper ─────────────────────────────────────────────────────

def create_initial_state() -> AgentState:
    return {
        "messages": [],
        "intent": None,
        "lead_name": None,
        "lead_email": None,
        "lead_platform": None,
        "lead_captured": False,
        "collecting_lead": False,
        "awaiting_field": None,
    }
