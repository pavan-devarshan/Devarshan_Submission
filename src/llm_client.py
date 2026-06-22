"""
LLM Client Module
Wraps Google Gemini API for adaptive response generation.
"""

import os
from typing import List, Dict

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


class LLMClient:
    """Google Gemini LLM client with persona-adaptive prompting."""

    def __init__(self, api_key: str = None, model: str = "gemini-1.5-flash"):
        if not GEMINI_AVAILABLE:
            raise ImportError("google-generativeai not installed. Run: pip install google-generativeai")

        key = api_key or os.getenv("GEMINI_API_KEY")
        if not key:
            raise ValueError("GEMINI_API_KEY not set. Add it to your .env file.")

        genai.configure(api_key=key)
        self.model = genai.GenerativeModel(model)
        self.model_name = model

    def generate_response(
        self,
        user_message: str,
        persona: str,
        persona_instructions: str,
        context: str,
        conversation_history: List[Dict] = None
    ) -> str:
        """
        Generate a persona-adaptive response grounded in retrieved context.

        Args:
            user_message: Current user query
            persona: Detected persona name
            persona_instructions: Tone/style instructions for this persona
            context: Retrieved knowledge base content
            conversation_history: Previous conversation turns

        Returns:
            Generated response string
        """
        # Build system prompt
        system_prompt = f"""You are an intelligent customer support agent for a SaaS platform.

PERSONA DETECTED: {persona}

RESPONSE STYLE INSTRUCTIONS:
{persona_instructions}

CRITICAL RULES:
1. Answer ONLY using the information provided in the KNOWLEDGE BASE CONTEXT below.
2. Do NOT invent, assume, or hallucinate any information not present in the context.
3. If the context does not contain enough information to answer, say so honestly.
4. Adapt your tone strictly to the detected persona style instructions above.
5. Always be helpful, accurate, and professional.

KNOWLEDGE BASE CONTEXT:
{context}
"""

        # Build conversation history for multi-turn context
        history_text = ""
        if conversation_history:
            history_parts = []
            for turn in conversation_history[-4:]:  # Last 4 turns
                role = "User" if turn["role"] == "user" else "Assistant"
                history_parts.append(f"{role}: {turn['content']}")
            if history_parts:
                history_text = "\n\nCONVERSATION HISTORY:\n" + "\n".join(history_parts)

        full_prompt = f"{system_prompt}{history_text}\n\nUSER MESSAGE:\n{user_message}\n\nRESPONSE:"

        try:
            response = self.model.generate_content(
                full_prompt,
                generation_config=genai.GenerationConfig(
                    temperature=0.3,       # Low temp for factual accuracy
                    max_output_tokens=1024,
                    top_p=0.9,
                )
            )
            return response.text.strip()
        except Exception as e:
            return f"I apologize, I encountered an error generating a response: {str(e)}. Please try again or contact support directly."

    def generate_issue_summary(self, conversation_history: List[Dict]) -> str:
        """Generate a brief issue summary from conversation history."""
        if not conversation_history:
            return "No conversation history available."

        history_text = "\n".join([
            f"{m['role'].capitalize()}: {m['content']}"
            for m in conversation_history[-6:]
        ])

        prompt = f"""Summarize the main customer issue from this support conversation in 1-2 sentences.
Be specific about what the problem is and what was already tried.

CONVERSATION:
{history_text}

SUMMARY:"""

        try:
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception:
            return conversation_history[-1]["content"][:200] if conversation_history else "Unknown issue"
