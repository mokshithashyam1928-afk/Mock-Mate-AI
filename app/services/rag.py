from __future__ import annotations

import re
from dataclasses import dataclass


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[A-Za-z][A-Za-z0-9+#.-]{1,}", text.lower()))


@dataclass
class ResumeChunk:
    chunk_id: int
    text: str


class ResumeKnowledgeBase:
    def __init__(self, resume_text: str, chunk_size: int = 500) -> None:
        self.resume_text = resume_text.strip()
        self.chunks = self._chunk_text(self.resume_text, chunk_size)

    def _chunk_text(self, text: str, chunk_size: int) -> list[ResumeChunk]:
        if not text.strip():
            return []
        normalized = re.sub(r"\r\n?", "\n", text)
        paragraphs = [part.strip() for part in normalized.split("\n") if part.strip()]
        chunks: list[ResumeChunk] = []
        current = ""
        chunk_id = 1
        for paragraph in paragraphs:
            if len(current) + len(paragraph) + 1 > chunk_size and current:
                chunks.append(ResumeChunk(chunk_id=chunk_id, text=current.strip()))
                chunk_id += 1
                current = paragraph
            else:
                current = f"{current}\n{paragraph}".strip()
        if current:
            chunks.append(ResumeChunk(chunk_id=chunk_id, text=current.strip()))
        return chunks

    def retrieve(self, query: str, limit: int = 3) -> list[str]:
        query_tokens = _tokenize(query)
        ranked: list[tuple[int, str]] = []
        for chunk in self.chunks:
            score = len(query_tokens & _tokenize(chunk.text))
            ranked.append((score, chunk.text))
        ranked.sort(key=lambda item: item[0], reverse=True)
        return [text for score, text in ranked[:limit] if score > 0] or [c.text for c in self.chunks[:limit]]

    def summarize_profile(self) -> str:
        highlights = self.retrieve("skills experience projects achievements", limit=3)
        return "\n\n".join(highlights) if highlights else self.resume_text[:900]
