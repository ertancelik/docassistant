"""
document_processor.py - Dosya okuma + semantic chunking.
team parametresi ile dokumana ekip etiketi eklenir (RBAC filtreleme icin).
Ayni dosya tekrar yuklenirse otomatik guncelleme yapilir (upsert).
"""
from __future__ import annotations
import re
import uuid
from pathlib import Path
from typing import List, Dict

def _load_pdf(path: str) -> str:
    import pdfplumber
    parts = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                parts.append(t)
    return "\n\n".join(parts)

def _load_docx(path: str) -> str:
    from docx import Document
    doc = Document(path)
    return "\n\n".join(p.text for p in doc.paragraphs if p.text.strip())

def _load_txt(path: str) -> str:
    return Path(path).read_text(encoding="utf-8", errors="ignore")

LOADERS = {".pdf": _load_pdf, ".docx": _load_docx, ".txt": _load_txt, ".md": _load_txt}

class DocumentProcessor:
    def __init__(self, upload_dir: str, chunk_size: int = 800, chunk_overlap: int = 150):
        self.upload_dir    = Path(upload_dir)
        self.chunk_size    = chunk_size
        self.chunk_overlap = chunk_overlap

    def process_file(self, file_path: str, team: str = "shared") -> List[Dict]:
        path   = Path(file_path)
        loader = LOADERS.get(path.suffix.lower())
        if not loader:
            raise ValueError("Desteklenmeyen dosya tipi: " + path.suffix)
        raw   = self._clean(loader(str(path)))
        chunks = self._split(raw)
        return [
            {
                "id":       team + "_" + path.stem + "_" + str(i),
                "text":     chunk,
                "doc":      path.name,
                "chunk_id": path.stem + "_chunk" + str(i),
                "source":   str(path),
                "team":     team,
            }
            for i, chunk in enumerate(chunks)
        ]

    @staticmethod
    def _clean(text: str) -> str:
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r"[ \t]+", " ", text)
        return text.strip()

    def _split(self, text: str) -> List[str]:
        paragraphs = [p.strip() for p in re.split(r"\n\n+", text) if p.strip()]
        chunks: List[str] = []
        current = ""
        for para in paragraphs:
            if len(current) + len(para) + 1 <= self.chunk_size:
                current = (current + "\n\n" + para).strip()
            else:
                if current:
                    chunks.append(current)
                if len(para) > self.chunk_size:
                    sentences = re.split(r"(?<=[.!?])\s+", para)
                    sub = ""
                    for sent in sentences:
                        if len(sub) + len(sent) + 1 <= self.chunk_size:
                            sub = (sub + " " + sent).strip()
                        else:
                            if sub:
                                chunks.append(sub)
                            sub = sent
                    current = sub
                else:
                    current = para
        if current:
            chunks.append(current)
        overlapped = []
        for i, chunk in enumerate(chunks):
            if i == 0:
                overlapped.append(chunk)
            else:
                tail = chunks[i-1][-self.chunk_overlap:].strip()
                overlapped.append((tail + " " + chunk) if tail else chunk)
        return overlapped
