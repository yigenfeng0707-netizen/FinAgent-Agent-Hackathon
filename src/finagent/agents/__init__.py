"""Agent 注册表 + LangGraph 调度图。"""
from __future__ import annotations

from typing import Any

from langgraph.graph import END, StateGraph

from ..llm import LLMClient
from ..models import AgentState
from .base import BaseAgent
from .calculator import CalculatorAgent
from .cleaner import CleanerAgent
from .extractor import ExtractorAgent
from .fetcher import FetcherAgent
from .planner import PlannerAgent
from .reviewer import ReviewerAgent
from .writer import WriterAgent


def build_agents(llm: LLMClient) -> dict[str, BaseAgent]:
    return {
        "planner": PlannerAgent(llm),
        "fetcher": FetcherAgent(llm),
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
    order = ["planner", "fetcher", "cleaner", "extractor", "calculator", "writer", "reviewer"]
    for n in order:
        g.add_node(n, _wrap(agents[n]))
    for i in range(len(order) - 1):
        g.add_edge(order[i], order[i + 1])
    g.add_edge(order[-1], END)
    g.set_entry_point(order[0])
    return g.compile()


__all__ = ["build_agents", "build_graph"]
