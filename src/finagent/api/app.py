"""FastAPI 应用：投研简报生成 + Token 看板 + 健康检查。"""
from __future__ import annotations

import io
import json
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from urllib.parse import quote

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from ..agents import AGENT_LABELS, AGENT_ORDER, build_graph
from ..config import get_settings
from ..export.docx import build_docx, safe_filename
from ..export.charts import build_chart_images
from ..llm import LLMClient
from ..logging import logger, setup_logging
from ..models import AgentState


class ResearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=200, description="公司/行业")


class ResearchResponse(BaseModel):
    task_id: str
    report: str
    indicators: list[dict]
    review: dict
    token_used: int
    errors: list[str]


class ExportDocxRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=200)
    task_id: str
    report: str
    indicators: list[dict] = Field(default_factory=list)
    review: dict = Field(default_factory=dict)
    model: str = Field(default="", description="生成模型名称，写入 Word 封面")


class ChartsPreviewRequest(BaseModel):
    indicators: list[dict] = Field(default_factory=list)


class ChartsPreviewResponse(BaseModel):
    charts: list[dict]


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


def build_initial_state(task_id: str, query: str) -> dict:
    """构造流水线初始状态（LangGraph 接受 dict 形式的 AgentState）。"""
    return AgentState(task_id=task_id, query=query).model_dump()


def state_to_response(task_id: str, result: dict) -> ResearchResponse:
    return ResearchResponse(
        task_id=task_id,
        report=result.get("report_md") or "",
        indicators=result.get("indicators", []),
        review=result.get("review") or {},
        token_used=result.get("token_used", 0),
        errors=result.get("errors", []),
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
    init = build_initial_state(task_id, req.query)
    try:
        result = await graph.ainvoke(init)
    except Exception as e:
        logger.exception("流水线失败")
        raise HTTPException(status_code=500, detail=str(e)) from e
    return state_to_response(task_id, result)


async def _research_event_stream(query: str) -> AsyncIterator[dict[str, str]]:
    """SSE：按 Agent 节点推送进度，最后推送完整结果。"""
    task_id = uuid.uuid4().hex[:12]
    init = build_initial_state(task_id, query)
    agents_meta = [
        {"node": n, "label": AGENT_LABELS[n], "index": i} for i, n in enumerate(AGENT_ORDER)
    ]
    yield {
        "event": "start",
        "data": json.dumps({"task_id": task_id, "agents": agents_meta}, ensure_ascii=False),
    }
    yield {
        "event": "progress",
        "data": json.dumps(
            {
                "node": AGENT_ORDER[0],
                "label": AGENT_LABELS[AGENT_ORDER[0]],
                "status": "running",
                "index": 0,
            },
            ensure_ascii=False,
        ),
    }

    result = dict(init)
    try:
        async for step in graph.astream(init):
            for node, update in step.items():
                result = {**result, **update}
                idx = AGENT_ORDER.index(node)
                yield {
                    "event": "progress",
                    "data": json.dumps(
                        {
                            "node": node,
                            "label": AGENT_LABELS[node],
                            "status": "done",
                            "index": idx,
                        },
                        ensure_ascii=False,
                    ),
                }
                if idx + 1 < len(AGENT_ORDER):
                    nxt = AGENT_ORDER[idx + 1]
                    yield {
                        "event": "progress",
                        "data": json.dumps(
                            {
                                "node": nxt,
                                "label": AGENT_LABELS[nxt],
                                "status": "running",
                                "index": idx + 1,
                            },
                            ensure_ascii=False,
                        ),
                    }
    except Exception as e:
        logger.exception("流水线流式执行失败")
        yield {
            "event": "error",
            "data": json.dumps({"detail": str(e)}, ensure_ascii=False),
        }
        return

    resp = state_to_response(task_id, result)
    yield {
        "event": "complete",
        "data": json.dumps(resp.model_dump(), ensure_ascii=False),
    }


@app.post("/research/stream")
async def research_stream(req: ResearchRequest) -> EventSourceResponse:
    """SSE 流式研报生成：实时推送各 Agent 进度。"""
    return EventSourceResponse(_research_event_stream(req.query))


@app.post("/research/preview/charts", response_model=ChartsPreviewResponse)
async def preview_charts(req: ChartsPreviewRequest) -> ChartsPreviewResponse:
    """返回研报图表 PNG（base64），供网页预览与 Word 导出共用同一渲染逻辑。"""
    return ChartsPreviewResponse(charts=build_chart_images(req.indicators))


@app.post("/research/export/docx")
async def export_docx(req: ExportDocxRequest) -> StreamingResponse:
    """导出 Word 格式完整研报（含指标表与图表）。"""
    try:
        content = build_docx(
            subject=req.query,
            task_id=req.task_id,
            report_md=req.report,
            indicators=req.indicators,
            review=req.review,
            model=req.model,
        )
    except Exception as e:
        logger.exception("Word 导出失败")
        raise HTTPException(status_code=500, detail=str(e)) from e
    filename = safe_filename(req.query)
    encoded = quote(filename)
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f"attachment; filename=\"{encoded}\"; filename*=UTF-8''{encoded}",
        },
    )
