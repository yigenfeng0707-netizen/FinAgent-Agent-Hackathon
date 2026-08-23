"""领域数据模型（pydantic）。"""
from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field, HttpUrl, field_validator


class AgentName(StrEnum):
    PLANNER = "planner"
    FETCHER = "fetcher"
    ALTERNATIVE_DATA = "alternative_data"
    CLEANER = "cleaner"
    EXTRACTOR = "extractor"
    CALCULATOR = "calculator"
    WRITER = "writer"
    REVIEWER = "reviewer"


class AgentState(BaseModel):
    """LangGraph 全局状态（消息驱动）。"""

    task_id: str
    query: str  # 公司/行业
    plan: str | None = None
    key_metrics: list[str] = Field(default_factory=list)  # 规划阶段产出的重点指标清单，透传给 extractor
    raw_docs: list[dict] = Field(default_factory=list)
    alt_data: dict | None = None  # 另类数据（社媒采集+情感分析结果）
    cleaned_docs: list[dict] = Field(default_factory=list)
    indicators: list[dict] = Field(default_factory=list)
    report_md: str | None = None
    review: dict | None = None
    token_used: int = 0
    errors: list[str] = Field(default_factory=list)
    finished: bool = False


class FinancialIndicator(BaseModel):
    name: str
    value: float | str
    unit: str = ""
    period: str = ""
    source: str = ""
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class ReportSection(BaseModel):
    title: str
    content: str


class ResearchReport(BaseModel):
    title: str
    subject: str
    date: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d"))
    summary: str
    indicators: list[FinancialIndicator]
    sections: list[ReportSection]
    risks: list[str] = Field(default_factory=list)
    references: list[HttpUrl] = Field(default_factory=list)

    @field_validator("references", mode="before")
    @classmethod
    def _coerce_refs(cls, v: list[str]) -> list[str]:
        return [str(u) for u in v]
