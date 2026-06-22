"""清洗 Agent：去噪、去重、规范化。"""
from __future__ import annotations

import re

from ..models import AgentState
from .base import BaseAgent


class CleanerAgent(BaseAgent):
    name = "cleaner"
    description = "清洗去噪、去重、规范化文本"

    async def run(self, state: AgentState) -> AgentState:
        seen: set[str] = set()
        cleaned: list[dict] = []
        for d in state.raw_docs:
            text = d.get("text", "")
            text = re.sub(r"<[^>]+>", " ", text)
            text = re.sub(r"\s+", " ", text).strip()
            if not text or text in seen:
                continue
            seen.add(text)
            cleaned.append({**d, "text": text})
        state.cleaned_docs = cleaned
        if not cleaned:
            return self._err(state, "清洗后无可用文档")
        return state
