"""复核 Agent 规则级单测。"""
from __future__ import annotations

from finagent.agents.reviewer import ReviewerAgent
from finagent.models import AgentState


class _StubLLM:
    async def chat(self, *a, **k):  # noqa: ANN002
        return '{"consistent": true, "violations": [], "suggestions": []}'


def test_rule_check_finds_missing_number() -> None:
    agent = ReviewerAgent(_StubLLM())  # type: ignore[arg-type]
    report = "营收表现良好，但未提及具体数字。"
    indicators = [{"name": "营业收入", "value": 123.45, "unit": "亿元"}]
    v = agent._rule_check(report, indicators)
    assert len(v) == 1
    assert v[0]["indicator"] == "营业收入"


def test_rule_check_passes_when_present() -> None:
    agent = ReviewerAgent(_StubLLM())  # type: ignore[arg-type]
    report = "营业收入 123.45 亿元，同比增长。"
    indicators = [{"name": "营业收入", "value": 123.45, "unit": "亿元"}]
    assert agent._rule_check(report, indicators) == []


def test_rule_check_num_level_match() -> None:
    """数值级匹配：容忍浮点精度与单位换算。"""
    agent = ReviewerAgent(_StubLLM())  # type: ignore[arg-type]
    # 4009.17 在报告里写作 4009.17，应匹配
    r1 = agent._rule_check("营收 4009.17 亿元", [{"name": "营收", "value": 4009.17}])
    assert r1 == []
    # 单位换算：指标 0.5 亿元 = 5000 万元，报告写 5000 应匹配
    r2 = agent._rule_check("金额 5000 万元", [{"name": "金额", "value": 0.5, "unit": "亿元"}])
    assert r2 == []
