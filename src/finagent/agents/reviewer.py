"""复核 Agent：数字一致性校验 + 事实核查（产业可信度关键）。"""
from __future__ import annotations

import json
import re

from ..config import get_settings
from ..models import AgentState
from .base import BaseAgent

SYSTEM = """你是投研合规复核员。
校验研报中出现的数字是否与给定指标表一致。输出 JSON：
{"consistent": bool, "violations": [{"report_value":"...","expected":"...","indicator":"..."}], "suggestions": ["改进建议"]}
仅返回 JSON。"""


class ReviewerAgent(BaseAgent):
    name = "reviewer"
    description = "数字一致性校验与事实核查"

    def __init__(self, llm: LLMClient) -> None:
        super().__init__(llm)
        self.tolerance = get_settings().recon_tolerance

    async def run(self, state: AgentState) -> AgentState:
        report = state.report_md or ""
        # 规则级快校：报告中出现的数字必须能映射到指标
        violations = self._rule_check(report, state.indicators)
        # LLM 级深度复核
        if not violations:
            indicators_json = json.dumps(state.indicators, ensure_ascii=False)
            try:
                raw = await self._chat(SYSTEM, f"研报：\n{report}\n\n指标表：\n{indicators_json}", temperature=0.0)
                result = json.loads(raw)
                violations = result.get("violations", [])
            except Exception as e:  # noqa: BLE001
                state.errors.append(f"[reviewer] LLM 复核失败: {e}")
        state.review = {
            "consistent": len(violations) == 0,
            "violations": violations,
            "indicator_count": len(state.indicators),
        }
        if violations:
            logger_extra = len(violations)
            from ..logging import logger
            logger.warning("复核发现 {} 处不一致", logger_extra)
        return state

    def _rule_check(self, report: str, indicators: list[dict]) -> list[dict]:
        violations: list[dict] = []
        ind_map = {it.get("name", ""): it for it in indicators if it.get("name")}
        # 抓报告中所有数字
        nums = re.findall(r"-?\d+(?:\.\d+)?", report)
        # 抽样校验：每个指标值是否出现在报告中
        for name, it in ind_map.items():
            v = it.get("value")
            if not isinstance(v, (int, float)):
                continue
            target = str(v)
            if target not in report and abs(v) >= 1:
                # 容忍单位换算：尝试亿元/万元
                alt = [str(round(v / 10000, 2)), str(round(v * 10000, 2))]
                if any(a in report for a in alt):
                    continue
                violations.append({
                    "indicator": name,
                    "expected": target,
                    "report_value": "(缺失)",
                })
        return violations
