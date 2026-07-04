"""结构化抽取 Agent：从文本提取财务实体与指标。"""
from __future__ import annotations

import json

from ..confidence import calibrate_indicators
from ..models import AgentState
from .base import BaseAgent

SYSTEM = """你是财务结构化抽取专家。
从输入文本提取财务指标，输出 JSON 数组：
[{"name":"营业收入","value":123.45,"unit":"亿元","period":"2025年报","source":"片段来源","confidence":0.9}]
- value 必为数字或空字符串
- 仅抽取文本明确提及的数据，禁止臆造
- confidence 为自评初值(0.5-1.0)，系统会按来源与交叉验证再校准
- 单位统一归一（元/万元/亿元）
- **指标名称必须唯一且带主体/上下文**，避免歧义合并。例如同一字段名下若属不同公司，须命名为"宁德时代-动力电池装机量"、"比亚迪-动力电池装机量"，不可都叫"动力电池装机量"
仅返回 JSON 数组，禁止解释。"""


class ExtractorAgent(BaseAgent):
    name = "extractor"
    description = "结构化抽取财务实体与指标"

    async def run(self, state: AgentState) -> AgentState:
        all_indicators: list[dict] = []
        # 规划阶段产出的重点指标清单，作为抽取优先级提示注入 user prompt
        metrics_hint = ""
        if state.key_metrics:
            metrics_hint = "\n\n【重点抽取清单（务必优先覆盖，缺失则按文本实际抽取）】\n- " + "\n- ".join(state.key_metrics)
        chunks = [d.get("text", "") for d in state.cleaned_docs if d.get("text")]
        combined = "\n\n".join(chunks)[:6000]
        if not combined:
            state.errors.append("[extractor] 无可用文本")
            return state
        try:
            raw = await self._chat(
                SYSTEM,
                f"{combined}{metrics_hint}",
                temperature=0.0,
                max_tokens=1536,
            )
            items = json.loads(raw)
            if isinstance(items, list):
                for it in items:
                    it["source_doc"] = state.query
                    all_indicators.append(it)
        except Exception as e:
            state.errors.append(f"[extractor] {e}")
        # 合并同名指标（取置信度最高）
        merged: dict[str, dict] = {}
        for it in all_indicators:
            key = it.get("name", "")
            if not key:
                continue
            if key not in merged or it.get("confidence", 0) > merged[key].get("confidence", 0):
                merged[key] = it
        state.indicators = calibrate_indicators(
            list(merged.values()),
            cleaned_docs=state.cleaned_docs,
            key_metrics=state.key_metrics,
        )
        return state
