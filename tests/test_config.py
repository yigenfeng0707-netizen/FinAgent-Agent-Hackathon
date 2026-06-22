"""配置加载单测。"""
from __future__ import annotations

import os

from finagent.config import Settings


def test_defaults(monkeypatch) -> None:  # noqa: ANN001
    # 隔离环境变量与 .env，确保测的是代码默认值而非运行时配置
    for k in (
        "LLM_MODEL", "LLM_API_KEY", "LLM_BASE_URL", "TOKEN_BUDGET",
        "TOKEN_WARN_RATIO", "CORS_ORIGINS", "APP_ENV",
    ):
        monkeypatch.delenv(k, raising=False)
    s = Settings(_env_file=None)  # type: ignore[call-arg]
    assert s.llm_model == "glm-5.2"
    assert s.token_budget == 100_000_000
    assert s.cors_list == ["http://localhost:3000"]


def test_warn_threshold(monkeypatch) -> None:  # noqa: ANN001
    for k in ("TOKEN_BUDGET", "TOKEN_WARN_RATIO"):
        monkeypatch.delenv(k, raising=False)
    s = Settings(_env_file=None, token_budget=1000, token_warn_ratio=0.8)  # type: ignore[call-arg]
    assert s.token_warn_threshold == 800


def test_env_override(monkeypatch) -> None:  # noqa: ANN001
    # 验证赛事下发的真实配置能正确加载
    monkeypatch.setenv("LLM_MODEL", "sensenova-6.7-flash-lite")
    monkeypatch.setenv("LLM_API_KEY", "sk-test")
    s = Settings(_env_file=None)  # type: ignore[call-arg]
    assert s.llm_model == "sensenova-6.7-flash-lite"
    assert s.llm_api_key == "sk-test"
    _ = os  # 避免 unused import 告警

