"""指标计算 Agent：派生指标（增速、PE/PB）+ 异常检测。"""
from __future__ import annotations

from ..confidence import calibrate_indicators
from ..models import AgentState
from .base import BaseAgent


class CalculatorAgent(BaseAgent):
    name = "calculator"
    description = "派生财务指标与异常检测"

    async def run(self, state: AgentState) -> AgentState:
        enriched: list[dict] = []
        names = {it.get("name", ""): it for it in state.indicators}
        for it in state.indicators:
            enriched.append(it)
        # 示例派生：若同时有营收与去年营收，算增速
        rev = names.get("营业收入")
        rev_prev = names.get("营业收入(上期)")
        if rev and rev_prev:
            try:
                cur = float(rev["value"]); prev = float(rev_prev["value"])
                if prev:
                    enriched.append({
                        "name": "营收增速",
                        "value": round((cur - prev) / prev * 100, 2),
                        "unit": "%",
                        "period": rev.get("period", ""),
                        "source": "派生",
                    })
            except (ValueError, TypeError):
                pass
        # 异常检测：校准后置信度过低告警
        state.indicators = calibrate_indicators(
            enriched,
            cleaned_docs=state.cleaned_docs,
            key_metrics=state.key_metrics,
        )
        low = [it for it in state.indicators if it.get("confidence", 1.0) < 0.6]
        if low:
            state.errors.append(f"[calculator] 低置信度指标 {len(low)} 个")
        return state
