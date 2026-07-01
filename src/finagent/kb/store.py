"""财报知识库 RAG（默认内存实现；装 chroma 时升级为持久向量库）。

设计为可插拔：默认 InMemoryKB 零依赖可跑；安装 [vec] extras 后自动用 Chroma。
"""
from __future__ import annotations

from abc import ABC, abstractmethod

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


def _load_embedding_function(model_name: str):
    """加载 sentence-transformers embedding 模型，不可用返回 None（chromadb 回退默认）。"""
    try:
        from sentence_transformers import SentenceTransformer
        logger.info("加载 embedding 模型: {}", model_name)
        return SentenceTransformer(model_name)
    except ImportError:
        logger.warning(
            "未安装 sentence-transformers，Chroma 将使用默认 embedding（与 EMBED_MODEL={} 配置不符）",
            model_name,
        )
        return None
    except Exception as e:
        logger.warning("加载 embedding 模型 {} 失败，回退默认: {}", model_name, e)
        return None


def build_kb() -> BaseKB:
    settings = get_settings()
    # 显式尊重 vec_store 配置：仅当配置为 chroma 且 chromadb 可导入时才用 Chroma
    if settings.vec_store != "chroma":
        logger.info("VEC_STORE={}，使用内存知识库", settings.vec_store)
        return InMemoryKB()
    try:
        import chromadb  # noqa: F401
        return _ChromaKB(settings)  # type: ignore[arg-type]
    except ImportError:
        logger.info("未安装 chromadb，回退内存知识库")
        return InMemoryKB()


class _ChromaKB(BaseKB):  # pragma: no cover - 仅在装 chroma 时执行
    def __init__(self, settings) -> None:
        import chromadb
        from chromadb.utils import embedding_functions
        self.settings = settings
        self.settings.vec_persist_path.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(self.settings.vec_persist_path))
        # 注入 embedding_function：优先用 sentence-transformers 加载配置的 EMBED_MODEL，
        # 不可用则回退 chromadb 默认（onnx-mini-lm），并已在 _load_embedding_function 中告警
        embed_fn = None
        st_model = _load_embedding_function(settings.embed_model)
        if st_model is not None:
            embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name=settings.embed_model
            )
        self.col = self.client.get_or_create_collection(
            "finagent_kb", embedding_function=embed_fn
        )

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
