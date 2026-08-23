"""Agent 注册表 + LangGraph 调度图。"""
from __future__ import annotations

from typing import Any

from langgraph.graph import END, StateGraph

from ..llm import LLMClient
from ..models import AgentState
from .alternative_data import AlternativeDataAgent
from .base import BaseAgent
from .calculator import CalculatorAgent
from .cleaner import CleanerAgent
from .extractor import ExtractorAgent
from .fetcher import FetcherAgent
from .planner import PlannerAgent
from .pipeline import AGENT_LABELS, AGENT_ORDER
from .reviewer import ReviewerAgent
from .writer import WriterAgent


def build_agents(llm: LLMClient) -> dict[str, BaseAgent]:
    return {
        "planner": PlannerAgent(llm),
        "fetcher": FetcherAgent(llm),
        "alternative_data": AlternativeDataAgent(llm),
        "cleaner": CleanerAgent(llm),
        "extractor": ExtractorAgent(llm),
        "calculator": CalculatorAgent(llm),
        "writer": WriterAgent(llm),
        "reviewer": ReviewerAgent(llm),
    }


def _wrap(agent: BaseAgent):
    async def node(state_dict: Any) -> dict[str, Any]:
        # LangGraph 可能传入 dict 或 AgentState 实例，统一兼容
        if isinstance(state_dict, AgentState):
            state = state_dict
        elif isinstance(state_dict, dict):
            state = AgentState(**state_dict)
        else:  # 兜底：尝试模型_validate
            state = AgentState.model_validate(state_dict)
        out = await agent.run(state)
        return out.model_dump()
    return node


def build_graph(llm: LLMClient) -> Any:
    """构建多 Agent 流水线图。"""
    agents = build_agents(llm)
    g: StateGraph = StateGraph(AgentState)
    for n in AGENT_ORDER:
        g.add_node(n, _wrap(agents[n]))
    for i in range(len(AGENT_ORDER) - 1):
        g.add_edge(AGENT_ORDER[i], AGENT_ORDER[i + 1])
    g.add_edge(AGENT_ORDER[-1], END)
    g.set_entry_point(AGENT_ORDER[0])
    return g.compile()


__all__ = ["AGENT_LABELS", "AGENT_ORDER", "build_agents", "build_graph"]

