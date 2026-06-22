"""配置加载单测。"""
from __future__ import annotations

from finagent.config import Settings


def test_defaults() -> None:
    s = Settings()  # type: ignore[call-arg]
    assert s.llm_model == "glm-5.2"
    assert s.token_budget == 100_000_000
    assert s.cors_list == ["http://localhost:3000"]


def test_warn_threshold() -> None:
    s = Settings(token_budget=1000, token_warn_ratio=0.8)  # type: ignore[call-arg]
    assert s.token_warn_threshold == 800
