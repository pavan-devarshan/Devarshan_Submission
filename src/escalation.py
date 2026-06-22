"""
Escalation Logic Module
Determines when to escalate to human support and generates handoff summaries.
"""

import json
from typing import List, Dict, Tuple
from dataclasses import dataclass, asdict

# Configurable escalation thresholds
ESCALATION_CONFIG = {
    "min_confidence_threshold": 0.30,   # Escalate if retrieval confidence < this
    "max_turns_without_resolution": 5,  # Escalate after N unresolved turns
    "dissatisfaction_keywords": [
        "still not", "still broken", "not fixed", "didn't help", "useless",
        "not resolved", "same issue", "escalate", "manager", "supervisor",
        "legal", "lawyer", "refund", "cancel", "compensation", "lawsuit"
    ],
    "sensitive_topics": [
        "billing", "payment", "charge", "refund", "legal", "gdpr", "lawsuit",
        "account deletion", "data breach", "security incident", "fraud",
        "unauthorized", "stolen", "hacked", "breach"
    ]
}


@dataclass
class EscalationSummary:
    persona: str
    issue: str
    conversation_history: List[Dict]
    documents_used: List[str]
    attempted_steps: List[str]
    recommendation: str
    escalation_reason: str
    confidence_score: float


def check_escalation(
    message: str,
    persona: str,
    confidence: float,
    conversation_history: List[Dict],
    retrieved_sources: List[str],
    turn_count: int
) -> Tuple[bool, str]:
    """
    Check whether escalation is needed.

    Returns:
        (should_escalate, reason)
    """
    msg_lower = message.lower()

    # Rule 1: Low retrieval confidence
    if confidence < ESCALATION_CONFIG["min_confidence_threshold"]:
        return True, f"Low retrieval confidence ({confidence:.2f}) — no relevant documentation found"

    # Rule 2: User explicitly requests escalation or mentions sensitive topics
    for keyword in ESCALATION_CONFIG["sensitive_topics"]:
        if keyword in msg_lower:
            return True, f"Sensitive topic detected: '{keyword}' — requires human review"

    # Rule 3: User expresses continued dissatisfaction
    dissatisfied_hits = sum(
        1 for kw in ESCALATION_CONFIG["dissatisfaction_keywords"] if kw in msg_lower
    )
    if dissatisfied_hits >= 2:
        return True, "User expressing repeated dissatisfaction — human empathy required"

    # Rule 4: Too many turns without resolution
    if turn_count >= ESCALATION_CONFIG["max_turns_without_resolution"]:
        user_turns = [m for m in conversation_history if m.get("role") == "user"]
        if len(user_turns) >= ESCALATION_CONFIG["max_turns_without_resolution"]:
            return True, f"Issue unresolved after {turn_count} interactions"

    return False, ""


def generate_handoff_summary(
    persona: str,
    message: str,
    conversation_history: List[Dict],
    retrieved_chunks,
    confidence: float,
    escalation_reason: str
) -> EscalationSummary:
    """Generate a structured human handoff summary."""

    # Extract sources used
    sources_used = list({chunk.source for chunk in retrieved_chunks}) if retrieved_chunks else []

    # Infer attempted steps from conversation
    attempted_steps = []
    for turn in conversation_history:
        if turn.get("role") == "assistant":
            content = turn.get("content", "")
            # Extract numbered steps from previous responses
            lines = content.split("\n")
            for line in lines:
                line = line.strip()
                if line and (line[0].isdigit() or line.startswith("-")):
                    step = line.lstrip("0123456789.-) ").strip()
                    if len(step) > 10 and step not in attempted_steps:
                        attempted_steps.append(step[:80])
                        if len(attempted_steps) >= 5:
                            break

    if not attempted_steps:
        attempted_steps = ["Initial troubleshooting guidance provided"]

    # Build recommendation based on persona and reason
    recommendations = {
        "Technical Expert": "Assign to Level 2 technical support. Provide full logs, configuration details, and API trace.",
        "Frustrated User": "Assign to senior support agent. Prioritize empathy and quick resolution. Consider account credit.",
        "Business Executive": "Escalate to Account Manager. Provide SLA status update and executive briefing within 1 hour."
    }
    recommendation = recommendations.get(persona, "Assign to available support agent for manual review.")

    # Summarize the issue
    issue_summary = message if len(message) <= 200 else message[:200] + "..."

    return EscalationSummary(
        persona=persona,
        issue=issue_summary,
        conversation_history=[
            {"role": m["role"], "content": m["content"][:300]}
            for m in conversation_history[-6:]  # Last 6 turns
        ],
        documents_used=sources_used,
        attempted_steps=attempted_steps[:5],
        recommendation=recommendation,
        escalation_reason=escalation_reason,
        confidence_score=confidence
    )


def format_handoff_json(summary: EscalationSummary) -> str:
    """Format handoff summary as pretty-printed JSON."""
    data = {
        "persona": summary.persona,
        "issue": summary.issue,
        "escalation_reason": summary.escalation_reason,
        "confidence_score": summary.confidence_score,
        "documents_used": summary.documents_used,
        "attempted_steps": summary.attempted_steps,
        "recommendation": summary.recommendation,
        "conversation_history": summary.conversation_history
    }
    return json.dumps(data, indent=2)
