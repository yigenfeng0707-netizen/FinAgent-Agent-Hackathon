"""清洗 Agent 单测（无外部依赖）。"""
from __future__ import annotations

from finagent.agents.cleaner import CleanerAgent
from finagent.models import AgentState


class _StubLLM:
    async def chat(self, *a, **k):  # noqa: ANN002
        return ""


async def test_cleaner_dedup_and_strip() -> None:
    agent = CleanerAgent(_StubLLM())  # type: ignore[arg-type]
    state = AgentState(
        task_id="t", query="x",
        raw_docs=[
            {"scope": "a", "text": "  <b>hello</b>   world  "},
            {"scope": "b", "text": "hello world"},  # 与上一条清洗后重复
            {"scope": "c", "text": "   "},  # 空白
        ],
    )
    out = await agent.run(state)
    assert len(out.cleaned_docs) == 1
    assert out.cleaned_docs[0]["text"] == "hello world"


async def test_cleaner_empty_errors() -> None:
    agent = CleanerAgent(_StubLLM())  # type: ignore[arg-type]
    state = AgentState(task_id="t", query="x", raw_docs=[{"scope": "a", "text": "   "}])
    out = await agent.run(state)
    assert out.cleaned_docs == []
    assert any("清洗" in e for e in out.errors)
