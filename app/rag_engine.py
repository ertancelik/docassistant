"""
rag_engine.py - ChromaDB + Ollama RAG with team-based filtering and dynamic model selection.
"""
from __future__ import annotations
import re
import json
from pathlib import Path
from typing import List, Dict, Tuple

OLLAMA_BASE_URL = "http://localhost:11434"
DEFAULT_MODEL   = "llama3.1:8b"
EMBED_MODEL     = "all-MiniLM-L6-v2"

class RAGEngine:
    def __init__(self, db_dir: str):
        self.db_dir      = db_dir
        self._chroma     = None
        self._collection = None
        self._embedder   = None

    def _ensure_ready(self):
        if self._chroma is not None:
            return
        import chromadb
        from chromadb.config import Settings
        from sentence_transformers import SentenceTransformer
        self._chroma = chromadb.PersistentClient(
            path=self.db_dir,
            settings=Settings(anonymized_telemetry=False),
        )
        self._collection = self._chroma.get_or_create_collection(
            name="docassistant",
            metadata={"hnsw:space": "cosine"},
        )
        self._embedder = SentenceTransformer(EMBED_MODEL)

    def add_documents(self, chunks: List[Dict]):
        self._ensure_ready()
        if not chunks:
            return
        texts  = [c["text"]  for c in chunks]
        ids    = [c["id"]    for c in chunks]
        metas  = [{"doc": c["doc"], "chunk_id": c["chunk_id"], "team": c.get("team","shared")} for c in chunks]
        embs   = self._embedder.encode(texts, show_progress_bar=False).tolist()
        self._collection.upsert(ids=ids, embeddings=embs, documents=texts, metadatas=metas)

    def query(self, question: str, top_k: int = 4, accessible_teams: List[str] = None, model: str = DEFAULT_MODEL) -> Dict:
        self._ensure_ready()
        q_vec = self._embedder.encode([question]).tolist()

        where = None
        if accessible_teams:
            where = {"team": {"$in": accessible_teams}}

        count = self._collection.count()
        if count == 0:
            return {"answer": "No documents have been indexed yet. Please upload a document first.", "sources": []}

        kwargs = dict(
            query_embeddings=q_vec,
            n_results=min(top_k, count),
            include=["documents", "metadatas", "distances"],
        )
        if where:
            kwargs["where"] = where

        results = self._collection.query(**kwargs)
        docs   = results["documents"][0]
        metas  = results["metadatas"][0]
        dists  = results["distances"][0]

        sources = [
            {
                "doc":      m["doc"],
                "chunk_id": m["chunk_id"],
                "team":     m.get("team", ""),
                "score":    round(1 - d, 3),
                "snippet":  text[:200] + ("..." if len(text) > 200 else ""),
            }
            for text, m, d in zip(docs, metas, dists)
        ]

        context = "\n\n---\n\n".join(
            "[" + src["doc"] + " | " + src["chunk_id"] + " | Score: " + str(src["score"]) + "]\n" + doc
            for doc, src in zip(docs, sources)
        )
        answer = self._call_ollama(question, context, model=model)
        return {"answer": answer, "sources": sources}

    def generate_summary_and_questions(self, sample_text: str, model: str = DEFAULT_MODEL) -> Tuple[str, List[str]]:
        prompt = (
            "The following text is from a document.\n\n"
            "TEXT:\n" + sample_text[:3000] + "\n\n"
            "Task:\n"
            "1. Write a 2-3 sentence summary of this document in English.\n"
            "2. Suggest 3 insightful questions a user might ask about this document.\n\n"
            "Return ONLY valid JSON, nothing else:\n"
            '{"summary":"...","questions":["q1","q2","q3"]}'
        )
        raw = self._call_ollama_raw(prompt, max_tokens=600, model=model)
        try:
            clean = re.sub(r"```json|```", "", raw).strip()
            data  = json.loads(clean)
            return data.get("summary", ""), data.get("questions", [])
        except Exception:
            return raw[:300], []

    def _call_ollama(self, question: str, context: str, model: str = DEFAULT_MODEL) -> str:
        system = (
            "You are a document analysis assistant. "
            "Answer ONLY based on the provided context. "
            "If the answer is not in the context, say: 'This information was not found in the document.' "
            "At the end of your answer, briefly mention which source you used."
        )
        user = "CONTEXT:\n" + context + "\n\nQUESTION: " + question + "\n\nThink step by step, then give a clear and concise answer."
        return self._call_ollama_raw(user, system=system, model=model)

    @staticmethod
    def _call_ollama_raw(prompt: str, system: str = "", max_tokens: int = 1024, model: str = DEFAULT_MODEL) -> str:
        import urllib.request
        payload = json.dumps({
            "model":   model,
            "prompt":  prompt,
            "system":  system,
            "stream":  False,
            "options": {"num_predict": max_tokens, "temperature": 0.2},
        }).encode()
        req = urllib.request.Request(
            OLLAMA_BASE_URL + "/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                return json.loads(resp.read()).get("response", "").strip()
        except Exception as e:
            return "Ollama connection error: " + str(e) + " — Make sure Ollama is running: `ollama serve`"
