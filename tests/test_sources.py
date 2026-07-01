"""data/sources.py 接口契约单测。"""
from __future__ import annotations

from finagent.data.sources import BaseSource, get_sources


def test_get_sources_returns_list() -> None:
    """默认无注册数据源（抓取由 FetcherAgent 直接走公开网页 + 内置数据集兜底）。"""
    srcs = get_sources()
    assert isinstance(srcs, list)
    # 默认空 list，生产环境注入持牌数据源
    assert srcs == []


def test_basesource_is_abstract() -> None:
    """BaseSource 是抽象接口，不能直接实例化。"""
    import pytest
    with pytest.raises(TypeError):
        BaseSource()  # type: ignore[abstract]


def test_basesource_contract() -> None:
    """子类必须实现 fetch。"""

    class _Impl(BaseSource):
        name = "test"
        license = "测试合规声明"

        async def fetch(self, subject: str) -> list[dict]:
            return [{"scope": subject, "source": self.name}]

    s = _Impl()
    assert s.name == "test"
    assert s.license == "测试合规声明"
