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
