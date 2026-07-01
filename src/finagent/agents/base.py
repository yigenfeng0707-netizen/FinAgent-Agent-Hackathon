"""Agent 基类：统一的提示模板、错误处理、Token 计数透传。"""
from __future__ import annotations

from abc import ABC, abstractmethod

from ..llm import LLMClient
from ..logging import logger
from ..models import AgentState


class BaseAgent(ABC):
    """所有 Agent 的基类。"""

    name: str = "base"
    description: str = ""

    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    @abstractmethod
    async def run(self, state: AgentState) -> AgentState:
        """执行 Agent 逻辑，返回更新后的 state。"""

    async def _chat(self, system: str, user: str, *, temperature: float = 0.2, max_tokens: int | None = None) -> str:
        logger.info("Agent[{}] 调用 LLM", self.name)
        return await self.llm.chat(
            [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def _err(self, state: AgentState, msg: str) -> AgentState:
        logger.error("Agent[{}] 失败: {}", self.name, msg)
        state.errors.append(f"[{self.name}] {msg}")
        return state
