"""研报生成 Agent：基于模板生成结构化 Markdown 研报。"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from ..config import get_settings
from ..llm import LLMClient
from ..models import AgentState
from ..report_meta import normalize_report_meta
from .base import BaseAgent

SYSTEM = """你是资深金融研报撰写人。
按用户给定的模板，结合输入的指标与素材，撰写一份客观、严谨、可决策的中文投研简报。
- 数字必须与输入完全一致，禁止臆造
- 报告元信息中的「生成时间」必须使用用户提供的当前日期，禁止使用历史日期
- 风险因素至少 3 条
- 引用来源标注在末尾
输出纯 Markdown。"""


class WriterAgent(BaseAgent):
    name = "writer"
    description = "按模板生成投研简报 Markdown"

    def __init__(self, llm: LLMClient) -> None:
        super().__init__(llm)
        tpl = get_settings().data_report_tpl
        if tpl and Path(tpl).exists():
            self.template = Path(tpl).read_text(encoding="utf-8")
        else:
            self.template = (
                "# {{subject}} 每日投研简报\n\n## 一、核心观点\n\n"
                "## 二、关键指标\n\n## 三、业务分析\n\n## 四、风险提示\n\n## 五、参考资料\n"
            )

    def _render_template(self, state: AgentState) -> str:
        today = datetime.now().strftime("%Y-%m-%d")
        return self.template.replace("{{date}}", today).replace("{{subject}}", state.query)

    async def run(self, state: AgentState) -> AgentState:
        today = datetime.now().strftime("%Y-%m-%d")
        context = self._build_context(state)
        tpl = self._render_template(state)
        try:
            md = await self._chat(
                SYSTEM,
                f"模板：\n{tpl}\n\n当前日期（生成时间必须使用）：{today}\n\n输入素材：\n{context}",
                temperature=0.3,
                max_tokens=2048,
            )
            state.report_md = normalize_report_meta(md, subject=state.query, date=today)
        except Exception as e:
            return self._err(state, f"生成失败: {e}")
        return state

    @staticmethod
    def _build_context(state: AgentState) -> str:
        ind = "\n".join(
            f"- {it.get('name')}: {it.get('value')} {it.get('unit','')} "
            f"(周期:{it.get('period','')}, 置信度:{it.get('confidence','')})"
            for it in state.indicators
        )
        docs = "\n".join(
            f"- [{d.get('scope')}] {d.get('text','')[:400]}" for d in state.cleaned_docs
        )
        return f"主体：{state.query}\n\n【指标】\n{ind}\n\n【素材】\n{docs}"
