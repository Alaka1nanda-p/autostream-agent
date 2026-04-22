"""
AutoStream Agent Tools
Contains mock backend API functions triggered by the agent.
"""

import json
import datetime
from typing import Optional

# ─── Mock Lead Capture ────────────────────────────────────────────────────────

def mock_lead_capture(name: str, email: str, platform: str) -> dict:
    """
    Mock API function to capture a qualified lead.
    In production, this would POST to a CRM (HubSpot, Salesforce, etc.)
    
    Args:
        name: Full name of the lead
        email: Email address of the lead  
        platform: Primary content creation platform
    
    Returns:
        dict with lead capture result
    """
    timestamp = datetime.datetime.now().isoformat()
    
    lead_data = {
        "status": "success",
        "lead_id": f"LEAD-{abs(hash(email)) % 100000:05d}",
        "timestamp": timestamp,
        "data": {
            "name": name,
            "email": email,
            "platform": platform,
            "source": "autostream_chatbot",
            "plan_interest": "Pro",
            "trial_eligible": True
        }
    }
    
    # ✅ Required print statement from assignment spec
    print(f"\n{'='*50}")
    print(f"✅ Lead captured successfully: {name}, {email}, {platform}")
    print(f"   Lead ID: {lead_data['lead_id']}")
    print(f"   Timestamp: {timestamp}")
    print(f"{'='*50}\n")
    
    # Simulate saving to a local leads log file
    _save_lead_to_log(lead_data)
    
    return lead_data


def _save_lead_to_log(lead_data: dict):
    """Save lead to a local JSON log file (simulates DB write)."""
    log_path = "leads_captured.json"
    
    try:
        with open(log_path, "r") as f:
            leads = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        leads = []
    
    leads.append(lead_data)
    
    with open(log_path, "w") as f:
        json.dump(leads, f, indent=2)
