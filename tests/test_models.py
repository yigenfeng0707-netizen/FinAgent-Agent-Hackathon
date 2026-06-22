"""领域模型单测。"""
from __future__ import annotations

import pytest

from finagent.models import AgentState, ResearchReport, ReportSection, FinancialIndicator


def test_agent_state_defaults() -> None:
    s = AgentState(task_id="t1", query="宁德时代")
    assert s.task_id == "t1"
    assert s.indicators == []
    assert s.finished is False
    assert s.token_used == 0


def test_indicator_confidence_bounds() -> None:
    with pytest.raises(ValueError):
        FinancialIndicator(name="x", value=1.0, confidence=1.5)


def test_report_build() -> None:
    r = ResearchReport(
        title="测试", subject="X",
        summary="s",
        indicators=[FinancialIndicator(name="营收", value=10.0, unit="亿元")],
        sections=[ReportSection(title="一", content="c")],
    )
    assert r.date  # 自动填充
    assert len(r.indicators) == 1
