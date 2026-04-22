
import json
import os
import re as _re
from typing import Optional

# ─── Load Knowledge Base ──────────────────────────────────────────────────────

KB_PATH = os.path.join(os.path.dirname(__file__), "knowledge_base.json")

def load_knowledge_base() -> dict:
    with open(KB_PATH, "r") as f:
        return json.load(f)

KB = load_knowledge_base()

# ─── Flatten KB into Searchable Chunks ───────────────────────────────────────

def build_chunks() -> list[dict]:
    """Convert knowledge base into searchable text chunks with metadata."""
    chunks = []
    
    # Company info
    chunks.append({
        "id": "company_info",
        "keywords": ["autostream", "what is", "about", "company", "product", "video editing", "tool"],
        "content": f"AutoStream: {KB['company']['description']} Tagline: {KB['company']['tagline']}"
    })
    
    # Pricing plans
    for plan in KB["pricing"]["plans"]:
        features_str = ", ".join(plan["features"])
        chunks.append({
            "id": f"plan_{plan['name'].lower().replace(' ', '_')}",
            "keywords": ["price", "pricing", "cost", "plan", "basic", "pro", "how much",
                         plan["name"].lower(), "$"],
            "content": (
                f"{plan['name']}: {plan['price']} billed {plan['billing']}. "
                f"Features: {features_str}. "
                f"Best for: {plan['best_for']}."
            )
        })
    
    # Both plans comparison
    plans = KB["pricing"]["plans"]
    chunks.append({
        "id": "pricing_comparison",
        "keywords": ["compare", "difference", "vs", "versus", "plans", "which plan", "basic vs pro",
                     "upgrade", "cheaper", "expensive"],
        "content": (
            f"AutoStream has two plans: "
            f"(1) {plans[0]['name']} at {plans[0]['price']} — {', '.join(plans[0]['features'][:3])}. "
            f"(2) {plans[1]['name']} at {plans[1]['price']} — {', '.join(plans[1]['features'][:4])}. "
            f"The Pro plan includes unlimited videos, 4K, AI captions, and 24/7 support."
        )
    })
    
    # Refund policy
    chunks.append({
        "id": "refund_policy",
        "keywords": ["refund", "money back", "return", "policy", "cancel", "7 day", "7-day"],
        "content": KB["policies"]["refund_policy"]
    })
    
    # Support
    chunks.append({
        "id": "support_info",
        "keywords": ["support", "help", "contact", "24/7", "customer service", "chat", "phone"],
        "content": (
            f"Support options: Basic plan — {KB['policies']['support']['basic_plan']}. "
            f"Pro plan — {KB['policies']['support']['pro_plan']}."
        )
    })
    
    # Cancellation
    chunks.append({
        "id": "cancellation",
        "keywords": ["cancel", "cancellation", "stop", "end subscription", "quit"],
        "content": KB["policies"]["cancellation"]
    })
    
    # Free trial
    chunks.append({
        "id": "free_trial",
        "keywords": ["free trial", "trial", "try", "free", "test", "demo", "no credit card"],
        "content": KB["policies"]["free_trial"]
    })
    
    # AI captions
    chunks.append({
        "id": "ai_captions",
        "keywords": ["caption", "captions", "subtitle", "subtitles", "ai caption", "auto caption",
                     "language", "transcription"],
        "content": KB["features"]["ai_captions"]
    })
    
    # Integrations
    chunks.append({
        "id": "integrations",
        "keywords": ["youtube", "instagram", "tiktok", "linkedin", "platform", "upload",
                     "integration", "connect", "publish"],
        "content": KB["features"]["integrations"]
    })
    
    # FAQ chunks
    for i, faq in enumerate(KB["faq"]):
        words = faq["question"].lower().split()
        chunks.append({
            "id": f"faq_{i}",
            "keywords": words,
            "content": f"Q: {faq['question']} A: {faq['answer']}"
        })
    
    return chunks

CHUNKS = build_chunks()

# ─── Retrieval Function ───────────────────────────────────────────────────────

def _tokenize(text: str) -> set:
    """Extract meaningful words from text."""
    return set(_re.findall(r'\b\w{3,}\b', text.lower()))


def retrieve_knowledge(query: str, top_k: int = 3) -> str:
    """
    Retrieve the most relevant knowledge chunks for a given query.
    Uses keyword overlap scoring — lightweight, no embeddings needed.
    """
    query_lower = query.lower()
    query_words = _tokenize(query_lower)
    
    scored = []
    for chunk in CHUNKS:
        score = 0
        for keyword in chunk["keywords"]:
            if keyword in query_lower:
                # Longer keyword matches score higher
                score += len(keyword.split())
        # Also score by word overlap with content
        content_words = set(chunk["content"].lower().split())
        overlap = len(query_words & content_words)
        score += overlap * 0.3
        
        if score > 0:
            scored.append((score, chunk))
    
    # Sort by score descending
    scored.sort(key=lambda x: x[0], reverse=True)
    
    if not scored:
        # Return general pricing + policy info as fallback
        fallback_ids = ["pricing_comparison", "refund_policy", "free_trial"]
        return "\n\n".join(
            c["content"] for c in CHUNKS if c["id"] in fallback_ids
        )
    
    top_chunks = [c for _, c in scored[:top_k]]
    return "\n\n".join(c["content"] for c in top_chunks)
