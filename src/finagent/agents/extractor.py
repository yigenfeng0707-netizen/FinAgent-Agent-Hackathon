"""结构化抽取 Agent：从文本提取财务实体与指标。"""
from __future__ import annotations

import json

from ..models import AgentState
from .base import BaseAgent

SYSTEM = """你是财务结构化抽取专家。
从输入文本提取财务指标，输出 JSON 数组：
[{"name":"营业收入","value":123.45,"unit":"亿元","period":"2025年报","source":"片段来源","confidence":0.9}]
- value 必为数字或空字符串
- 仅抽取文本明确提及的数据，禁止臆造
- 单位统一归一（元/万元/亿元）
- **指标名称必须唯一且带主体/上下文**，避免歧义合并。例如同一字段名下若属不同公司，须命名为"宁德时代-动力电池装机量"、"比亚迪-动力电池装机量"，不可都叫"动力电池装机量"
仅返回 JSON 数组，禁止解释。"""


class ExtractorAgent(BaseAgent):
    name = "extractor"
    description = "结构化抽取财务实体与指标"

    async def run(self, state: AgentState) -> AgentState:
        all_indicators: list[dict] = []
        for d in state.cleaned_docs:
            text = d.get("text", "")
            if not text:
                continue
            try:
                raw = await self._chat(SYSTEM, text[:8000], temperature=0.0)
                items = json.loads(raw)
                if isinstance(items, list):
                    for it in items:
                        it["source_doc"] = d.get("scope", "")
                        all_indicators.append(it)
            except Exception as e:  # noqa: BLE001
                state.errors.append(f"[extractor] {e}")
        # 合并同名指标（取置信度最高）
        merged: dict[str, dict] = {}
        for it in all_indicators:
            key = it.get("name", "")
            if not key:
                continue
            if key not in merged or it.get("confidence", 0) > merged[key].get("confidence", 0):
                merged[key] = it
        state.indicators = list(merged.values())
        return state
