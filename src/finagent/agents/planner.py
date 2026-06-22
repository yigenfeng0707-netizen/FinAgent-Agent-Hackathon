"""规划 Agent：拆解任务、产出抓取清单。"""
from __future__ import annotations

import json

from ..llm import LLMClient
from ..models import AgentState
from .base import BaseAgent

SYSTEM = """你是金融投研任务规划师。
根据用户输入的公司/行业，产出 JSON 抓取清单：
{
  "subject": "主体名称",
  "scope": ["需要抓取的信息维度，如：年报、公告、行业资讯、竞品"],
  "key_metrics": ["重点关注财务指标，如：营业收入、净利润、毛利率、PE、PB、营收增速"],
  "plan": "一句话执行计划"
}
仅返回 JSON，禁止解释。"""


class PlannerAgent(BaseAgent):
    name = "planner"
    description = "拆解投研任务，产出抓取与指标清单"

    def __init__(self, llm: LLMClient) -> None:
        super().__init__(llm)

    async def run(self, state: AgentState) -> AgentState:
        try:
            raw = await self._chat(SYSTEM, state.query, temperature=0.1)
            plan = json.loads(raw)
            state.plan = plan.get("plan", "")
            state.raw_docs = plan.get("scope", []) and [{"scope": s} for s in plan["scope"]]
            # key_metrics 暂存于 cleaned_docs 占位，后续 extractor 使用
            state.cleaned_docs = [{"key_metrics": plan.get("key_metrics", [])}]
            logger_extra = plan.get("key_metrics", [])
            from ... import _noop  # noqa: F401  (避免未用变量告警)
            _ = logger_extra
        except Exception as e:  # noqa: BLE001
            return self._err(state, f"规划失败: {e}")
        return state
