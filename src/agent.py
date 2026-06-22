"""
Core Support Agent
Orchestrates: Persona Detection -> RAG Retrieval -> Response Generation -> Escalation
"""

import os
import sys
from pathlib import Path
from typing import Dict, Tuple, Optional
from dotenv import load_dotenv

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from persona_detector import detect_persona, get_persona_tone_instructions
from rag_pipeline import RAGPipeline
from llm_client import LLMClient
from escalation import check_escalation, generate_handoff_summary, format_handoff_json


class SupportAgent:
    """
    Persona-Adaptive Customer Support Agent.
    Full pipeline: detection -> retrieval -> generation -> escalation.
    """

    def __init__(self):
        load_dotenv()
        self.data_dir = os.getenv("DATA_DIR", "./data")
        self.chroma_dir = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
        self.top_k = int(os.getenv("TOP_K_RESULTS", "5"))

        self.rag = RAGPipeline(
            persist_dir=self.chroma_dir,
            data_dir=self.data_dir,
            top_k=self.top_k
        )
        self.llm = LLMClient()

        # Session state
        self.conversation_history = []
        self.turn_count = 0
        self.all_sources_used = set()
        self.is_escalated = False

    def initialize(self, force_reload: bool = False):
        """Ingest knowledge base documents."""
        print("\n Initializing Knowledge Base...")
        count = self.rag.ingest(force_reload=force_reload)
        print(f" Knowledge base ready: {count} chunks indexed.\n")

    def process_message(self, user_message: str) -> Dict:
        """
        Process a single user message through the full pipeline.

        Returns a dict with: persona, confidence, sources, response,
                             escalated, handoff_summary
        """
        self.turn_count += 1

        # Step 1: Detect persona
        persona, confidence, all_scores = detect_persona(
            user_message, self.conversation_history
        )
        persona_instructions = get_persona_tone_instructions(persona)

        # Step 2: Retrieve relevant chunks
        chunks, retrieval_confidence = self.rag.retrieve(user_message, top_k=self.top_k)
        context = self.rag.format_context(chunks)

        # Track sources used
        for chunk in chunks:
            self.all_sources_used.add(chunk.source)

        # Step 3: Check escalation BEFORE generating response
        should_escalate, escalation_reason = check_escalation(
            message=user_message,
            persona=persona,
            confidence=retrieval_confidence,
            conversation_history=self.conversation_history,
            retrieved_sources=list(self.all_sources_used),
            turn_count=self.turn_count
        )

        handoff_json = None
        response_text = ""

        if should_escalate and not self.is_escalated:
            self.is_escalated = True
            # Generate handoff summary
            summary = generate_handoff_summary(
                persona=persona,
                message=user_message,
                conversation_history=self.conversation_history,
                retrieved_chunks=chunks,
                confidence=retrieval_confidence,
                escalation_reason=escalation_reason
            )
            handoff_json = format_handoff_json(summary)
            response_text = (
                f"I understand your concern and I want to make sure you get the best help possible. "
                f"I'm escalating your case to a human support specialist who will be better equipped "
                f"to assist you. You'll receive a follow-up within our SLA timeframe.\n\n"
                f"Reason for escalation: {escalation_reason}"
            )
        else:
            # Step 4: Generate adaptive response
            response_text = self.llm.generate_response(
                user_message=user_message,
                persona=persona,
                persona_instructions=persona_instructions,
                context=context,
                conversation_history=self.conversation_history
            )

        # Update conversation history
        self.conversation_history.append({"role": "user", "content": user_message})
        self.conversation_history.append({"role": "assistant", "content": response_text})

        return {
            "persona": persona,
            "persona_confidence": confidence,
            "persona_scores": all_scores,
            "retrieval_confidence": retrieval_confidence,
            "sources": [{"source": c.source, "section": c.section, "score": c.score} for c in chunks],
            "response": response_text,
            "escalated": should_escalate,
            "escalation_reason": escalation_reason if should_escalate else None,
            "handoff_summary": handoff_json
        }

    def reset_session(self):
        """Reset conversation for a new session."""
        self.conversation_history = []
        self.turn_count = 0
        self.all_sources_used = set()
        self.is_escalated = False
