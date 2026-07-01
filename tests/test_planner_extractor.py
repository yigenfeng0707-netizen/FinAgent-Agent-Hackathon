"""planner → extractor 链路单测：验证 key_metrics 正确透传。

回归 #1 bug：planner 旧实现把 key_metrics 塞进 cleaned_docs 占位，被 cleaner 冲掉、
extractor 又从不读取 → 规划的重点指标清单实际未生效。本测试锁定该链路。
"""
from __future__ import annotations

import json

from finagent.agents.extractor import ExtractorAgent
from finagent.agents.planner import PlannerAgent
from finagent.models import AgentState


class _StubLLM:
    """按调用次序依次返回预设响应，并记录最后一次 user prompt 用于断言透传。"""

    def __init__(self, responses: list[str]) -> None:
        self._responses = list(responses)
        self.last_user: str = ""

    async def chat(self, messages: list[dict], **kwargs) -> str:
        self.last_user = messages[-1]["content"]
        return self._responses.pop(0) if self._responses else ""


PLAN_JSON = json.dumps({
    "subject": "宁德时代",
    "scope": ["年报", "公告"],
    "key_metrics": ["营业收入", "净利润", "毛利率", "营收增速"],
    "plan": "抓年报与公告，抽取核心指标",
})

EXTRACT_JSON = json.dumps([
    {"name": "营业收入", "value": 4009.17, "unit": "亿元", "period": "2023年报", "confidence": 0.95},
    {"name": "净利润", "value": 441.12, "unit": "亿元", "period": "2023年报", "confidence": 0.95},
])


async def test_planner_writes_key_metrics_to_state() -> None:
    llm = _StubLLM([PLAN_JSON])
    out = await PlannerAgent(llm).run(AgentState(task_id="t", query="宁德时代"))
    assert out.key_metrics == ["营业收入", "净利润", "毛利率", "营收增速"]
    assert out.raw_docs == [{"scope": "年报"}, {"scope": "公告"}]
    # 旧 bug 回归：key_metrics 不应再污染 cleaned_docs
    assert all("key_metrics" not in d for d in out.cleaned_docs)


async def test_extractor_receives_key_metrics_hint() -> None:
    llm = _StubLLM([EXTRACT_JSON])
    state = AgentState(
        task_id="t", query="宁德时代",
        key_metrics=["营业收入", "净利润"],
        cleaned_docs=[{"scope": "年报", "text": "宁德时代2023年营业收入4009.17亿元，净利润441.12亿元。"}],
    )
    out = await ExtractorAgent(llm).run(state)
    # extractor 的 user prompt 必须包含重点抽取清单
    assert "重点抽取清单" in llm.last_user
    assert "营业收入" in llm.last_user
    assert len(out.indicators) == 2
    assert out.indicators[0]["name"] == "营业收入"


async def test_planner_to_extractor_pipeline() -> None:
    """planner 产出的 key_metrics 能被 extractor 读到（不再被 cleaner 冲掉）。"""
    llm = _StubLLM([PLAN_JSON, EXTRACT_JSON])
    s = AgentState(task_id="t", query="宁德时代")
    s = await PlannerAgent(llm).run(s)
    # 模拟 cleaner 重建 cleaned_docs（冲掉任何占位项）
    s.cleaned_docs = [{"scope": "年报", "text": "宁德时代2023年营收4009.17亿元，净利润441.12亿元。"}]
    s = await ExtractorAgent(llm).run(s)
    assert s.key_metrics == ["营业收入", "净利润", "毛利率", "营收增速"]  # cleaner 冲不掉
    assert "重点抽取清单" in llm.last_user  # extractor 读到了
    assert len(s.indicators) == 2


async def test_planner_fallback_on_invalid_json() -> None:
    """LLM 返回非 JSON → 规划失败回退，errors 非空，链路不中断。"""
    llm = _StubLLM(["这不是JSON"])
    out = await PlannerAgent(llm).run(AgentState(task_id="t", query="宁德时代"))
    assert any("规划失败" in e for e in out.errors)
    assert out.key_metrics == []  # 失败时保持默认空，不污染下游
