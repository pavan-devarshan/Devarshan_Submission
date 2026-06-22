"""
Persona Detection Module
Classifies users into: Technical Expert, Frustrated User, Business Executive
Uses keyword scoring + pattern matching with configurable weights.
"""

import re
from typing import Tuple, Dict

PERSONA_SIGNALS: Dict[str, dict] = {
    "Technical Expert": {
        "keywords": [
            "api", "endpoint", "error code", "stack trace", "log", "debug",
            "authentication", "oauth", "jwt", "token", "config", "configuration",
            "ssl", "tls", "dns", "http", "https", "rest", "graphql", "sdk",
            "latency", "throughput", "query", "database", "cache", "webhook",
            "payload", "json", "xml", "parse", "integrate", "implementation",
            "rate limit", "timeout", "exception", "syntax", "port", "firewall",
            "certificate", "version", "deprecat", "migration", "401", "403",
            "500", "429", "502", "503", "null", "undefined", "bash", "curl",
            "python", "javascript", "node", "docker", "kubernetes", "terraform"
        ],
        "patterns": [
            r"\b[45]\d{2}\b",        # HTTP error codes
            r"[A-Z_]{4,}",           # CONSTANTS like API_KEY, JWT_TOKEN
            r"\/api\/v?\d*\/",       # API paths
            r"\berror\s*[:\-]\s*\w+",
            r"\bGET\b|\bPOST\b|\bPUT\b|\bDELETE\b|\bPATCH\b",
        ],
        "weight": 1.0
    },
    "Frustrated User": {
        "keywords": [
            "frustrated", "angry", "useless", "terrible", "worst", "hate",
            "cannot", "can't", "won't", "doesn't work", "broken", "failing",
            "tried everything", "nothing works", "ridiculous", "unacceptable",
            "wasted", "hours", "days", "still not", "again", "keeps",
            "always", "never", "impossible", "awful", "horrible", "sick of",
            "disappointed", "upset", "fed up", "done with", "please help",
            "urgent", "asap", "immediately", "emergency", "give up",
            "not working", "keeps failing", "same issue", "no response"
        ],
        "patterns": [
            r"!{2,}",           # Multiple exclamation marks !!!
            r"\?{2,}",          # Multiple question marks ???
            r"[A-Z]{5,}",       # SHOUTING IN CAPS
            r"\.{3,}",          # Trailing ellipsis (frustration)
        ],
        "weight": 1.0
    },
    "Business Executive": {
        "keywords": [
            "business", "impact", "revenue", "roi", "cost", "budget",
            "operations", "productivity", "efficiency", "strategy", "growth",
            "stakeholder", "team", "deadline", "resolution", "timeline",
            "when will", "how long", "status update", "escalate", "manager",
            "enterprise", "contract", "sla", "compliance", "audit",
            "bottom line", "key metrics", "performance", "kpi", "quarterly",
            "board", "executive", "cto", "ceo", "decision", "investment",
            "downtime", "availability", "critical", "priority", "briefing"
        ],
        "patterns": [
            r"\bwhen\b.{0,30}\b(fix|resolv|restor)\w*\b",
            r"\bhow long\b",
            r"\bbusiness\s+(impact|continuity|value)\b",
            r"\bETA\b|\bEOD\b|\bASAP\b",
        ],
        "weight": 1.0
    }
}


def detect_persona(message: str, conversation_history: list = None) -> Tuple[str, float, Dict]:
    """
    Detect user persona from message + optional conversation history.

    Args:
        message: Current user message
        conversation_history: Previous messages for context

    Returns:
        (persona, confidence, scores_dict)
    """
    # Combine current message with recent history for better detection
    text_to_analyze = message
    if conversation_history:
        recent = " ".join([m.get("content", "") for m in conversation_history[-3:]])
        text_to_analyze = recent + " " + message

    msg_lower = text_to_analyze.lower()
    scores: Dict[str, float] = {}

    for persona, signals in PERSONA_SIGNALS.items():
        keyword_hits = sum(1 for kw in signals["keywords"] if kw in msg_lower)
        keyword_score = min(keyword_hits / 3.0, 1.0)

        pattern_hits = sum(1 for p in signals["patterns"] if re.search(p, text_to_analyze))
        pattern_score = min(pattern_hits / 2.0, 1.0)

        raw = (keyword_score * 0.7) + (pattern_score * 0.3)
        scores[persona] = round(raw * signals["weight"], 4)

    detected = max(scores, key=scores.get)
    confidence = scores[detected]

    # Heuristic fallbacks when all scores are zero
    if confidence == 0.0:
        words = message.split()
        if any(w in message.lower() for w in ["when", "impact", "operations", "status"]):
            detected, confidence = "Business Executive", 0.25
        elif len(words) <= 8 and "?" in message:
            detected, confidence = "Business Executive", 0.25
        else:
            detected, confidence = "Frustrated User", 0.25

    return detected, confidence, scores


def get_persona_tone_instructions(persona: str) -> str:
    """Return LLM prompt instructions for each persona's tone."""
    instructions = {
        "Technical Expert": (
            "The user is a Technical Expert. Respond with:\n"
            "- Detailed technical explanations and root cause analysis\n"
            "- Step-by-step troubleshooting commands or configurations\n"
            "- Reference specific error codes, API endpoints, and logs\n"
            "- Use technical terminology accurately\n"
            "- Include code snippets or config examples where relevant"
        ),
        "Frustrated User": (
            "The user is Frustrated. Respond with:\n"
            "- Empathy and acknowledgment of their frustration first\n"
            "- Simple, clear language without jargon\n"
            "- Reassuring tone that the issue will be resolved\n"
            "- Numbered step-by-step actions they can take immediately\n"
            "- Keep it concise and action-oriented"
        ),
        "Business Executive": (
            "The user is a Business Executive. Respond with:\n"
            "- A concise executive summary (2-3 sentences max for the opening)\n"
            "- Business impact and resolution timeline upfront\n"
            "- Minimal technical jargon\n"
            "- Clear next steps and ownership\n"
            "- Focus on outcomes, not process details"
        )
    }
    return instructions.get(persona, "Respond helpfully and professionally.")
