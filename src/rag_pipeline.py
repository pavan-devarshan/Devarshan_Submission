"""
RAG Pipeline Module
Handles document loading, chunking, embedding, and retrieval using
ChromaDB + Sentence Transformers (no OpenAI key required).
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Tuple
from dataclasses import dataclass

# Lazy imports — installed via requirements.txt
try:
    import chromadb
    from chromadb.utils import embedding_functions
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False

try:
    from pypdf import PdfReader
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False


@dataclass
class RetrievedChunk:
    content: str
    source: str
    section: str
    score: float  # distance score (lower = more relevant)


def load_documents(data_dir: str) -> List[Dict]:
    """Load all documents from the data directory."""
    docs = []
    data_path = Path(data_dir)

    for file_path in sorted(data_path.iterdir()):
        if file_path.suffix.lower() == ".md":
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            docs.append({
                "source": file_path.name,
                "content": content,
                "type": "markdown"
            })

        elif file_path.suffix.lower() == ".txt":
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            docs.append({
                "source": file_path.name,
                "content": content,
                "type": "text"
            })

        elif file_path.suffix.lower() == ".pdf" and PDF_AVAILABLE:
            reader = PdfReader(str(file_path))
            content_parts = []
            for i, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                if text.strip():
                    content_parts.append(f"[Page {i+1}]\n{text}")
            docs.append({
                "source": file_path.name,
                "content": "\n\n".join(content_parts),
                "type": "pdf"
            })

    return docs


def chunk_document(doc: Dict, chunk_size: int = 500, overlap: int = 100) -> List[Dict]:
    """
    Split document into overlapping chunks.
    Tries to split on section headers first, then falls back to character chunking.
    """
    content = doc["content"]
    source = doc["source"]
    chunks = []

    # Try section-based splitting for markdown
    if doc["type"] == "markdown":
        sections = []
        current_section = ""
        current_header = "Introduction"

        for line in content.split("\n"):
            if line.startswith("#"):
                if current_section.strip():
                    sections.append((current_header, current_section.strip()))
                current_header = line.lstrip("#").strip()
                current_section = line + "\n"
            else:
                current_section += line + "\n"

        if current_section.strip():
            sections.append((current_header, current_section.strip()))

        for header, section_text in sections:
            # If section is too large, sub-chunk it
            if len(section_text) > chunk_size * 2:
                words = section_text.split()
                for i in range(0, len(words), chunk_size // 5):
                    sub = " ".join(words[i:i + chunk_size // 5])
                    if sub.strip():
                        chunks.append({
                            "content": sub,
                            "source": source,
                            "section": header
                        })
            else:
                chunks.append({
                    "content": section_text,
                    "source": source,
                    "section": header
                })
    else:
        # Character-based chunking with overlap
        text = content
        step = chunk_size - overlap
        for i in range(0, len(text), step):
            chunk_text = text[i:i + chunk_size]
            if chunk_text.strip():
                chunks.append({
                    "content": chunk_text,
                    "source": source,
                    "section": f"chunk_{i // step + 1}"
                })

    return chunks


class RAGPipeline:
    """
    Full RAG pipeline: ingest documents -> embed -> store -> retrieve.
    Uses ChromaDB for vector storage and sentence-transformers for embeddings.
    """

    def __init__(self, persist_dir: str = "./chroma_db", data_dir: str = "./data",
                 top_k: int = 5):
        self.persist_dir = persist_dir
        self.data_dir = data_dir
        self.top_k = top_k
        self.collection = None
        self._setup_chroma()

    def _setup_chroma(self):
        """Initialize ChromaDB with sentence-transformer embeddings."""
        if not CHROMA_AVAILABLE:
            raise ImportError("chromadb not installed. Run: pip install chromadb sentence-transformers")

        client = chromadb.PersistentClient(path=self.persist_dir)
        ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
        self.collection = client.get_or_create_collection(
            name="support_kb",
            embedding_function=ef,
            metadata={"hnsw:space": "cosine"}
        )

    def ingest(self, force_reload: bool = False) -> int:
        """Load, chunk, and index all documents. Returns number of chunks added."""
        existing_count = self.collection.count()
        if existing_count > 0 and not force_reload:
            print(f"  Knowledge base already loaded ({existing_count} chunks). Skipping ingestion.")
            return existing_count

        if force_reload and existing_count > 0:
            # Clear existing data
            self.collection.delete(where={"source": {"$ne": ""}})

        print(f"  Loading documents from {self.data_dir}...")
        docs = load_documents(self.data_dir)
        print(f"  Loaded {len(docs)} documents.")

        all_chunks = []
        for doc in docs:
            chunks = chunk_document(doc)
            all_chunks.extend(chunks)

        print(f"  Generated {len(all_chunks)} chunks. Embedding and indexing...")

        # Batch insert
        batch_size = 50
        for i in range(0, len(all_chunks), batch_size):
            batch = all_chunks[i:i + batch_size]
            self.collection.add(
                documents=[c["content"] for c in batch],
                metadatas=[{"source": c["source"], "section": c["section"]} for c in batch],
                ids=[f"chunk_{i+j}" for j, _ in enumerate(batch)]
            )

        total = self.collection.count()
        print(f"  Indexed {total} chunks into ChromaDB.")
        return total

    def retrieve(self, query: str, top_k: int = None) -> Tuple[List[RetrievedChunk], float]:
        """
        Retrieve top-k relevant chunks for a query.

        Returns:
            (chunks, confidence_score)
            confidence_score: 1.0 = perfect match, 0.0 = no match
        """
        k = top_k or self.top_k
        results = self.collection.query(
            query_texts=[query],
            n_results=min(k, self.collection.count())
        )

        chunks = []
        if results["documents"] and results["documents"][0]:
            for doc, meta, dist in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0]
            ):
                # Convert cosine distance to similarity score
                similarity = 1.0 - dist
                chunks.append(RetrievedChunk(
                    content=doc,
                    source=meta.get("source", "unknown"),
                    section=meta.get("section", "unknown"),
                    score=round(similarity, 4)
                ))

        # Confidence = average similarity of top results
        if chunks:
            confidence = sum(c.score for c in chunks) / len(chunks)
        else:
            confidence = 0.0

        return chunks, round(confidence, 4)

    def format_context(self, chunks: List[RetrievedChunk]) -> str:
        """Format retrieved chunks into a context string for the LLM."""
        if not chunks:
            return "No relevant documentation found."

        parts = []
        for i, chunk in enumerate(chunks, 1):
            parts.append(
                f"[Source {i}: {chunk.source} | Section: {chunk.section}]\n{chunk.content}"
            )
        return "\n\n---\n\n".join(parts)
