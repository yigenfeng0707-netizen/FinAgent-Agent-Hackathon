"""知识库构建单测：验证 vec_store 配置被尊重、chromadb 不可用时回退 InMemoryKB。"""
from __future__ import annotations

from finagent.kb.store import InMemoryKB, build_kb


def test_build_kb_defaults_to_inmemory_when_vec_store_not_chroma(monkeypatch) -> None:
    """VEC_STORE != 'chroma' 时强制走内存知识库，不尝试导入 chromadb。"""
    monkeypatch.setenv("VEC_STORE", "memory")
    # 清掉 lru_cache 缓存的 settings，确保新 env 生效
    from finagent.config import get_settings
    get_settings.cache_clear()
    kb = build_kb()
    assert isinstance(kb, InMemoryKB)
    get_settings.cache_clear()


def test_build_kb_fallback_when_chromadb_missing(monkeypatch) -> None:
    """VEC_STORE=chroma 但 chromadb 不可导入 → 回退 InMemoryKB，不抛异常。"""
    monkeypatch.setenv("VEC_STORE", "chroma")
    from finagent.config import get_settings
    get_settings.cache_clear()

    # 模拟 chromadb 不可导入
    import builtins
    real_import = builtins.__import__

    def fake_import(name: str, *args, **kwargs):
        if name == "chromadb":
            raise ImportError("simulated: chromadb not installed")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    kb = build_kb()
    assert isinstance(kb, InMemoryKB)
    get_settings.cache_clear()


def test_inmemory_kb_add_and_search() -> None:
    kb = InMemoryKB()
    kb.add(["宁德时代营收4009亿元", "比亚迪营收6023亿元"], metas=[{"scope": "年报"}, {"scope": "年报"}])
    hits = kb.search("宁德时代 营收", k=2)
    assert hits
    assert "宁德时代" in hits[0]["text"]
    assert hits[0]["meta"]["scope"] == "年报"


def test_inmemory_kb_empty_query_returns_empty() -> None:
    kb = InMemoryKB()
    kb.add(["文档内容"])
    # 不匹配任何关键词 → 返回空
    assert kb.search("完全不相关的词", k=4) == []
