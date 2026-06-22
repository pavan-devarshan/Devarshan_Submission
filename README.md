# Persona-Adaptive Customer Support Agent

An intelligent AI customer support agent that detects user personas, retrieves relevant knowledge base content via RAG, generates adaptive responses, and escalates to human support when necessary.

Built for the **AdSparkx AI — AI Engineering Intern** assessment.

---

## Project Overview

This system automatically identifies the type of customer (Technical Expert, Frustrated User, or Business Executive), retrieves relevant documentation from a vector knowledge base, generates responses in the appropriate tone and style, and escalates conversations to human agents when required — providing a structured handoff summary.

---

## Tech Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| Language | Python | 3.11+ |
| LLM | Google Gemini 1.5 Flash | via google-generativeai 0.7+ |
| Agent Framework | LangChain (utilities) | 0.2+ |
| Embeddings | Sentence Transformers (all-MiniLM-L6-v2) | 3.0+ |
| Vector Database | ChromaDB | 0.5+ |
| Document Processing | pypdf, python-docx | 4.0+, 1.1+ |
| Web UI | Streamlit | 1.35+ |
| CLI | Rich | 13.7+ |
| Config | python-dotenv | 1.0+ |

---

## Architecture

```
User Query
    │
    ▼
┌─────────────────────┐
│   Persona Detector  │  ── keyword scoring + regex patterns
│  (persona_detector) │  ── outputs: persona, confidence score
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│    RAG Pipeline     │  ── load docs (MD, PDF, TXT)
│   (rag_pipeline)    │  ── chunk + embed (sentence-transformers)
│                     │  ── store in ChromaDB
│                     │  ── retrieve top-k chunks
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│   LLM Client        │  ── Gemini 1.5 Flash
│   (llm_client)      │  ── persona-adapted system prompt
│                     │  ── grounded in retrieved context only
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│  Escalation Check   │  ── confidence threshold
│   (escalation)      │  ── sensitive topic detection
│                     │  ── dissatisfaction signals
│                     │  ── max turn limit
└────────┬────────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
Response   Human Handoff
Generated  Summary (JSON)
```

---

## Persona Detection Strategy

**Method:** Keyword scoring + regex pattern matching (no external classifier needed — fast and transparent).

**How it works:**
1. The user message (plus recent conversation history) is analyzed against three signal dictionaries.
2. Each persona has a list of **keywords** (weighted 70%) and **regex patterns** (weighted 30%).
3. Scores are normalized to [0, 1] and the highest-scoring persona wins.
4. If all scores are zero, heuristic fallbacks apply (message length, question marks, etc.).

**Persona signals:**
- **Technical Expert:** API, JWT, OAuth, HTTP codes (401/403/500), config, logs, debug, SQL, curl, etc.
- **Frustrated User:** "nothing works", ALL CAPS, multiple `!!!`, emotional language, "fed up", "terrible"
- **Business Executive:** SLA, ROI, operations, "when will", "how long", business impact, KPI, deadline

---

## RAG Pipeline Design

**Chunking strategy:**
- Markdown files: split on section headers (`#`, `##`) for semantically coherent chunks
- PDF/TXT files: character-based chunking (500 chars, 100 char overlap)
- Large sections sub-chunked to avoid exceeding embedding window

**Embedding model:** `all-MiniLM-L6-v2` (Sentence Transformers) — fast, no API key required, good semantic quality

**Vector database:** ChromaDB with cosine similarity, persisted to `./chroma_db/`

**Retrieval:** Top-5 chunks by cosine similarity. Confidence = average similarity score of retrieved chunks.

**Metadata per chunk:** source filename + section name

---

## Escalation Logic

Escalation triggers (all configurable in `src/escalation.py`):

| Trigger | Threshold |
|---------|-----------|
| Low retrieval confidence | < 0.30 |
| Sensitive topics | billing, legal, fraud, GDPR, data breach |
| User dissatisfaction signals | ≥ 2 keywords like "still broken", "didn't help" |
| Max unresolved turns | ≥ 5 turns |

When escalated, a structured JSON handoff summary is generated including persona, issue summary, conversation history, documents used, attempted steps, and recommended next steps.

---

## Setup Instructions

### 1. Clone the repository
```bash
git clone <your-repo-url>
cd adsparkx-support-agent
```

### 2. Create virtual environment
```bash
python -m venv venv
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Set up environment variables
```bash
cp .env.example .env
# Edit .env and add your Gemini API key
```

### 5. Run the application

**Streamlit Web UI (recommended):**
```bash
streamlit run app.py
```

**Command-Line Interface:**
```bash
python cli.py
```

---

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GEMINI_API_KEY` | ✅ Yes | — | Get from https://aistudio.google.com/app/apikey |
| `CHROMA_PERSIST_DIR` | No | `./chroma_db` | ChromaDB storage path |
| `DATA_DIR` | No | `./data` | Knowledge base documents directory |
| `TOP_K_RESULTS` | No | `5` | Number of chunks to retrieve per query |
| `ESCALATION_CONFIDENCE_THRESHOLD` | No | `0.30` | Min confidence before escalation |
| `MAX_TURNS_BEFORE_ESCALATION` | No | `5` | Max conversation turns before escalation |

---

## Example Queries

| Query | Expected Persona | Reason |
|-------|-----------------|--------|
| `"I'm getting 401 Unauthorized on all API calls after token refresh"` | Technical Expert | API, error code, token |
| `"I've tried EVERYTHING and my password reset still doesn't work!!!"` | Frustrated User | CAPS, `!!!`, "still doesn't work" |
| `"What is the business impact of this outage and when will operations resume?"` | Business Executive | "business impact", "operations", "when will" |
| `"Can you show me how to configure the JWT token refresh endpoint?"` | Technical Expert | JWT, endpoint, configure |
| `"I need a refund for my charge this month"` | → Escalation | Billing/sensitive topic |
| `"How do I set up SSO with Azure AD?"` | Technical Expert | SSO, Azure AD, configure |
| `"Our entire team can't access the platform and it's costing us revenue"` | Business Executive | team, revenue, operations |

---

## Knowledge Base Documents

Located in `/data/`:

| File | Content |
|------|---------|
| 01_password_reset.md | Password reset methods and troubleshooting |
| 02_api_authentication.md | JWT, OAuth, API error codes |
| 03_billing_payments.md | Plans, refunds, failed payments |
| 04_connectivity_troubleshooting.md | Network issues, SSL, DNS |
| 05_data_export.md | Export formats, GDPR, backups |
| 06_onboarding.md | Getting started, roles, integrations |
| 07_sla_support.md | SLA tiers, response times, credits |
| 08_security.md | Encryption, MFA, compliance |
| 09_account_management.md | Profile, team, cancellation |
| 10_performance_optimization.md | Speed, API optimization, caching |
| 11_product_faq.pdf | Top 10 FAQs (PDF format) |
| 12_integrations_guide.md | Slack, Jira, GitHub, Zapier, webhooks |
| 13_error_codes.md | Full HTTP and app error code reference |

---

## Known Limitations

1. **Persona detection is rule-based:** Works well for clear signals but may misclassify ambiguous short messages. Future improvement: fine-tuned text classifier.
2. **Embeddings loaded on first run:** Initial ingestion takes ~30-60 seconds to embed all chunks. Subsequent runs use the persisted ChromaDB.
3. **Single-session memory only:** Conversation history is in-memory; not persisted between app restarts.
4. **English only:** The system is optimized for English language queries.
5. **Gemini API dependency:** Requires an active internet connection and valid API key.

---

## Project Structure

```
adsparkx-support-agent/
├── app.py                  # Streamlit web UI
├── cli.py                  # Command-line interface
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
├── .gitignore
├── README.md
├── data/                   # Knowledge base documents
│   ├── 01_password_reset.md
│   ├── 02_api_authentication.md
│   ├── ...
│   ├── 11_product_faq.pdf  # Required PDF document
│   └── 13_error_codes.md
└── src/                    # Core modules
    ├── agent.py            # Main orchestrator
    ├── persona_detector.py # Persona classification
    ├── rag_pipeline.py     # Document loading, chunking, retrieval
    ├── llm_client.py       # Gemini API wrapper
    └── escalation.py       # Escalation logic + handoff summary
```
