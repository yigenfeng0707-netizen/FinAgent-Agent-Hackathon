"""财报知识库 RAG（默认内存实现；装 chroma 时升级为持久向量库）。

设计为可插拔：默认 InMemoryKB 零依赖可跑；安装 [vec] extras 后自动用 Chroma。
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections import deque

from ..config import get_settings
from ..logging import logger


class BaseKB(ABC):
    @abstractmethod
    def add(self, docs: list[str], metas: list[dict] | None = None) -> None: ...

    @abstractmethod
    def search(self, query: str, k: int = 4) -> list[dict]: ...


class InMemoryKB(BaseKB):
    """TF-IDF-lite 关键词召回（零依赖兜底）。"""

    def __init__(self) -> None:
        self._docs: list[dict] = []

    def add(self, docs: list[str], metas: list[dict] | None = None) -> None:
        for i, d in enumerate(docs):
            self._docs.append({"text": d, "meta": (metas[i] if metas and i < len(metas) else {})})

    def search(self, query: str, k: int = 4) -> list[dict]:
        qset = set(query.lower().split())
        scored = [
            (sum(w in d["text"].lower() for w in qset), d) for d in self._docs
        ]
        scored.sort(key=lambda x: x[0], reverse=True)
        return [d for s, d in scored[:k] if s > 0]


def build_kb() -> BaseKB:
    settings = get_settings()
    try:
        import chromadb  # noqa: F401
        return _ChromaKB(settings)  # type: ignore[arg-type]
    except ImportError:
        logger.info("未安装 chromadb，使用内存知识库")
        return InMemoryKB()


class _ChromaKB(BaseKB):  # pragma: no cover - 仅在装 chroma 时执行
    def __init__(self, settings) -> None:  # noqa: ANN001
        import chromadb
        self.settings = settings
        self.settings.vec_persist_path.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(self.settings.vec_persist_path))
        self.col = self.client.get_or_create_collection("finagent_kb")

    def add(self, docs: list[str], metas: list[dict] | None = None) -> None:
        ids = [f"doc_{i}" for i in range(len(docs))]
        self.col.add(documents=docs, ids=ids, metadatas=metas or [{}] * len(docs))

    def search(self, query: str, k: int = 4) -> list[dict]:
        res = self.col.query(query_texts=[query], n_results=k)
        return [{"text": t, "meta": m} for t, m in zip(
            (res["documents"][0] if res["documents"] else []),
            (res["metadatas"][0] if res["metadatas"] else []),
        )]


__all__ = ["BaseKB", "InMemoryKB", "build_kb"]
