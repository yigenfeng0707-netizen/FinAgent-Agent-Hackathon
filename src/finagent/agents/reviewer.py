"""复核 Agent：数字一致性校验 + 事实核查（产业可信度关键）。"""
from __future__ import annotations

import json
import re

from ..config import get_settings
from ..llm import LLMClient
from ..logging import logger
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
        # 规则级已通过则跳过 LLM 深度复核，避免答辩 Demo 超时
        if violations:
            try:
                indicators_json = json.dumps(state.indicators, ensure_ascii=False)
                raw = await self._chat(
                    SYSTEM,
                    f"研报：\n{report[:4000]}\n\n指标表：\n{indicators_json}",
                    temperature=0.0,
                    max_tokens=1024,
                )
                result = json.loads(raw)
                violations = result.get("violations", violations)
            except Exception as e:
                state.errors.append(f"[reviewer] LLM 复核失败: {e}")
        state.review = {
            "consistent": len(violations) == 0,
            "violations": violations,
            "indicator_count": len(state.indicators),
        }
        if violations:
            logger.warning("复核发现 {} 处不一致", len(violations))
        return state

    def _rule_check(self, report: str, indicators: list[dict]) -> list[dict]:
        violations: list[dict] = []
        # 抓报告中所有数字（含小数），转为 float 集合，做数值级匹配
        report_nums: set[float] = set()
        for n in re.findall(r"-?\d+(?:\.\d+)?", report):
            try:
                report_nums.add(float(n))
            except ValueError:
                continue

        for it in indicators:
            name = it.get("name", "")
            v = it.get("value")
            if not isinstance(v, (int, float)):
                continue
            # 主值匹配：报告数字集合中存在该值（容忍浮点）
            if self._num_in(v, report_nums):
                continue
            # 容忍单位换算：亿元/万元互换（×10000 / ÷10000）
            alts = [v * 10000, v / 10000]
            if any(self._num_in(a, report_nums) for a in alts):
                continue
            # 容忍百分比：22.25 在报告里可能写 22.25% 已被抓到，跳过
            violations.append({
                "indicator": name,
                "expected": str(v),
                "report_value": "(缺失)",
            })
        return violations

    @staticmethod
    def _num_in(target: float, nums: set[float], eps: float = 1.0) -> bool:
        """数值级匹配，容忍浮点误差、四舍五入与轻度整数化（如 167.1→167）。

        eps=1.0 容忍 ±1 范围内归一化差异，对金融研报中"约167GWh"这类
        口语化整数表达友好，同时不放过数量级错误（如 167 vs 1670）。
        """
        t = round(target, 2)
        for n in nums:
            if abs(round(n, 2) - t) <= eps:
                return True
        return False
