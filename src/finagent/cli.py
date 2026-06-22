"""命令行入口：finagent run / finagent research <query>。"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys

from .agents import build_graph
from .config import get_settings
from .llm import LLMClient
from .logging import logger, setup_logging


async def _run_research(query: str) -> None:
    settings = get_settings()
    setup_logging()
    llm = LLMClient(settings)
    graph = build_graph(llm)
    from .models import AgentState
    state = AgentState(task_id="cli", query=query).model_dump()
    result = await graph.ainvoke(state)
    print("=" * 60)
    print(result.get("report_md") or "(无研报输出)")
    print("=" * 60)
    print(json.dumps({"indicators": result.get("indicators", []), "review": result.get("review", {}), "errors": result.get("errors", [])}, ensure_ascii=False, indent=2))
    logger.info("Token 用量: {}", llm.usage.total)


def main() -> int:
    parser = argparse.ArgumentParser(prog="finagent", description="金融投研多智能体助理")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run", help="启动 API 服务").set_defaults(func=lambda _: asyncio.run(_serve()))
    p = sub.add_parser("research", help="直接生成研报")
    p.add_argument("query", help="公司/行业")
    p.set_defaults(func=lambda a: asyncio.run(_run_research(a.query)))
    args = parser.parse_args()
    args.func(args)
    return 0


async def _serve() -> None:
    import uvicorn
    settings = get_settings()
    uvicorn.run("finagent.api.app:app", host=settings.app_host, port=settings.app_port, log_level=settings.log_level.lower())


if __name__ == "__main__":
    sys.exit(main())
