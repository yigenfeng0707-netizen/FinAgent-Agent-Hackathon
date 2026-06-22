"""FastAPI 应用：投研简报生成 + Token 看板 + 健康检查。"""
from __future__ import annotations

import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from ..agents import build_graph
from ..config import get_settings
from ..llm import LLMClient
from ..logging import logger, setup_logging


class ResearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=200, description="公司/行业")


class ResearchResponse(BaseModel):
    task_id: str
    report: str
    indicators: list[dict]
    review: dict
    token_used: int
    errors: list[str]


settings = get_settings()
setup_logging()
llm = LLMClient(settings)
graph = build_graph(llm)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("FinAgent 启动 | 模型={} | 预算={}", settings.llm_model, settings.token_budget)
    yield
    logger.info("FinAgent 关闭 | Token 总用量={}", llm.usage.total)


app = FastAPI(
    title="FinAgent API",
    description="金融投研多智能体助理 — 昇腾 × AtomGit Agent Hackathon",
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "model": settings.llm_model, "version": "0.1.0"}


@app.get("/usage")
async def usage() -> dict:
    """Token 用量看板（赛事要求100M额度监控）。"""
    return {
        "prompt": llm.usage.prompt,
        "completion": llm.usage.completion,
        "total": llm.usage.total,
        "budget": settings.token_budget,
        "warn_threshold": settings.token_warn_threshold,
        "ratio": round(llm.usage.total / settings.token_budget, 4),
    }


@app.post("/research", response_model=ResearchResponse)
async def research(req: ResearchRequest) -> ResearchResponse:
    task_id = uuid.uuid4().hex[:12]
    init = AgentState_init(task_id, req.query)
    try:
        result = await graph.ainvoke(init)
    except Exception as e:  # noqa: BLE001
        logger.exception("流水线失败")
        raise HTTPException(status_code=500, detail=str(e)) from e
    return ResearchResponse(
        task_id=task_id,
        report=result.get("report_md") or "",
        indicators=result.get("indicators", []),
        review=result.get("review") or {},
        token_used=result.get("token_used", 0),
        errors=result.get("errors", []),
    )


def AgentState_init(task_id: str, query: str) -> dict:
    from ..models import AgentState
    return AgentState(task_id=task_id, query=query).model_dump()
