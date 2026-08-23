"""Agent 流水线常量。"""
from __future__ import annotations

AGENT_ORDER: list[str] = [
    "planner",
    "fetcher",
    "alternative_data",
    "cleaner",
    "extractor",
    "calculator",
    "writer",
    "reviewer",
]

AGENT_LABELS: dict[str, str] = {
    "planner": "规划 Agent",
    "fetcher": "抓取 Agent",
    "alternative_data": "另类数据 Agent",
    "cleaner": "清洗 Agent",
    "extractor": "抽取 Agent",
    "calculator": "计算 Agent",
    "writer": "生成 Agent",
    "reviewer": "复核 Agent",
}
