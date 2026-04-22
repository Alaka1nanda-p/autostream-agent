

import os
import sys
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

load_dotenv()

# Validate API key
if not os.getenv("GROQ_API_KEY"):
    print("❌ Error: GROQ_API_KEY not found in environment.")
    print("   Create a .env file with: GROQ_API_KEY=your_key_here")
    sys.exit(1)

from agent import build_graph, create_initial_state

# ─── ANSI Colors ──────────────────────────────────────────────────────────────

CYAN   = "\033[96m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
GRAY   = "\033[90m"
RESET  = "\033[0m"
BOLD   = "\033[1m"

def print_banner():
    print(f"""
{CYAN}{BOLD}
╔═══════════════════════════════════════════════╗
║   🎬  AutoStream AI Sales Agent  🎬          ║
║   Powered by LangGraph + Groq (Llama 3.1)     ║
╚═══════════════════════════════════════════════╝
{RESET}
{GRAY}Type your message and press Enter to chat.
Type 'quit' or 'exit' to end the session.
Type 'reset' to start a new conversation.{RESET}
""")

def format_ai_response(text: str) -> str:
    """Format AI response with markdown-like rendering for terminal."""
    lines = []
    for line in text.split('\n'):
        # Bold text between **
        import re
        line = re.sub(r'\*\*(.+?)\*\*', f'{BOLD}\\1{RESET}', line)
        lines.append(line)
    return '\n'.join(lines)

def print_intent_badge(intent: str):
    badges = {
        "greeting": f"{GRAY}[greeting]{RESET}",
        "product_inquiry": f"{YELLOW}[product inquiry]{RESET}",
        "high_intent": f"{GREEN}[🔥 high intent]{RESET}",
    }
    badge = badges.get(intent, f"{GRAY}[{intent}]{RESET}")
    print(f"  {GRAY}Intent detected:{RESET} {badge}")

def main():
    print_banner()
    
    graph = build_graph()
    state = create_initial_state()
    
    print(f"{GREEN}{BOLD}Aria:{RESET} Hi there! 👋 I'm Aria, your AutoStream assistant. "
          f"I can help you with pricing, features, or getting started. What's on your mind?\n")
    
    while True:
        try:
            user_input = input(f"{CYAN}{BOLD}You:{RESET} ").strip()
        except (EOFError, KeyboardInterrupt):
            print(f"\n\n{GRAY}Session ended. Thanks for chatting!{RESET}")
            break
        
        if not user_input:
            continue
        
        if user_input.lower() in ("quit", "exit", "bye", "goodbye"):
            print(f"\n{GREEN}{BOLD}Aria:{RESET} Thanks for your interest in AutoStream! "
                  f"Feel free to come back anytime. 🎬\n")
            break
        
        if user_input.lower() == "reset":
            state = create_initial_state()
            print(f"\n{GRAY}--- Conversation reset ---{RESET}\n")
            print(f"{GREEN}{BOLD}Aria:{RESET} Hi again! How can I help you today?\n")
            continue
        
        # Add user message to state
        state["messages"] = list(state.get("messages", [])) + [HumanMessage(content=user_input)]
        
        # Run the graph
        try:
            state = graph.invoke(state)
        except Exception as e:
            print(f"\n{YELLOW}⚠️  Agent error: {e}{RESET}\n")
            continue
        
        # Show intent (debug info)
        if state.get("intent"):
            print_intent_badge(state["intent"])
        
        # Get and display last AI message
        ai_messages = [m for m in state["messages"] if hasattr(m, 'content') and not isinstance(m, HumanMessage)]
        if ai_messages:
            last_response = ai_messages[-1].content
            print(f"\n{GREEN}{BOLD}Aria:{RESET} {format_ai_response(last_response)}\n")


if __name__ == "__main__":
    main()
