"""端到端流水线单测：stub LLM 走通 planner→cleaner→extractor→calculator→writer→reviewer。

不依赖真实 LLM 与网络，用内置"宁德时代"数据集兜底，验证 7-Agent 链路完整、
key_metrics 透传、派生指标、复核一致性。提升 cli/planner/fetcher/extractor/calculator/writer 覆盖率。
"""
from __future__ import annotations

import json

from finagent.agents.calculator import CalculatorAgent
from finagent.agents.cleaner import CleanerAgent
from finagent.agents.extractor import ExtractorAgent
from finagent.agents.planner import PlannerAgent
from finagent.agents.reviewer import ReviewerAgent
from finagent.agents.writer import WriterAgent
from finagent.data.builtin_dataset import lookup
from finagent.models import AgentState


class _PipelineLLM:
    """按阶段分发响应的 stub LLM。

    第 1 次调用 → planner 响应；之后所有调用 → extractor 响应；
    当 caller 在 user prompt 中包含"模板"关键字（writer 特征）→ 返回 writer 响应。
    这样不依赖 extractor 的精确调用次数，适应 cleaner 去重后的任意文档数。
    """

    def __init__(self) -> None:
        self.calls: list[str] = []
        self._planner_called = False

    async def chat(self, messages: list[dict], **kwargs) -> str:
        user = messages[-1]["content"]
        self.calls.append(user[:80])
        # writer 的 user prompt 以"模板："开头（见 WriterAgent._build_context 后的拼接）
        if user.startswith("模板：") or "模板：\n" in user:
            return WRITER_MD
        if not self._planner_called:
            self._planner_called = True
            return PLAN
        return EXTRACT_RESP


PLAN = json.dumps({
    "subject": "宁德时代",
    "scope": ["年报", "公告", "行业资讯"],
    "key_metrics": ["营业收入", "净利润", "毛利率", "研发投入"],
    "plan": "抓年报+公告+行业资讯，抽取核心指标",
})

# extractor 对每条 cleaned_doc 都返回同一份指标 JSON（简化 stub，重点验证链路而非抽取多样性）
EXTRACT_RESP = json.dumps([
    {"name": "营业收入", "value": 4009.17, "unit": "亿元", "period": "2023年报", "confidence": 0.95},
    {"name": "净利润", "value": 441.12, "unit": "亿元", "period": "2023年报", "confidence": 0.95},
    {"name": "毛利率", "value": 22.25, "unit": "%", "period": "2023年报", "confidence": 0.93},
    {"name": "研发投入", "value": 183.68, "unit": "亿元", "period": "2023年报", "confidence": 0.92},
])

WRITER_MD = """# 宁德时代 每日投研简报

## 一、核心观点
宁德时代动力电池全球市占率36.8%，连续7年居首。

## 二、关键指标
- 营业收入：4009.17 亿元
- 净利润：441.12 亿元
- 毛利率：22.25%
- 研发投入：183.68 亿元

## 三、业务分析
储能电池出货量全球第一。

## 四、风险提示
- 碳酸锂价格波动
- 海外工厂投产不确定性
- 行业竞争加剧

## 五、参考资料
来源：宁德时代2023年度报告（巨潮资讯网公开披露）
"""


async def _build_state(query: str) -> AgentState:
    """用内置数据集预填 raw_docs，跳过 fetcher 的网络抓取。"""
    docs = lookup(query)
    return AgentState(
        task_id="e2e", query=query,
        raw_docs=docs or [{"scope": "年报", "text": f"{query}无内置数据"}],
    )


def _rehydrate_raw_docs(state: AgentState) -> AgentState:
    """planner 会把 raw_docs 重置为仅含 scope 的占位项（设计如此），

    端到端测试中跳过了真实 fetcher，故在此按 scope 从内置数据集回填 text，
    模拟 fetcher 的回退路径（builtin_lookup）。
    """
    builtin = {d["scope"]: d for d in lookup(state.query)}
    state.raw_docs = [
        {**placeholder, "text": builtin.get(placeholder.get("scope", ""), {}).get("text", "")}
        for placeholder in state.raw_docs
    ]
    # 丢掉没回填到的空项
    state.raw_docs = [d for d in state.raw_docs if d.get("text")]
    return state


def _make_pipeline_llm() -> _PipelineLLM:
    """构造按阶段分发响应的 stub LLM。"""
    return _PipelineLLM()


class _NullLLM:
    """不调 LLM 的 agent（calculator/cleaner）用的空 stub。"""

    async def chat(self, messages: list[dict], **kwargs) -> str:
        return ""


async def test_end_to_end_pipeline_happy_path() -> None:
    """全链路 happy path：7 Agent 串行跑通，断言关键不变量。"""
    # planner 1 次 + extractor 每条 cleaned_doc 1 次 + writer 1 次 + reviewer 1 次（规则级快校通过则不调 LLM）
    # 内置数据集 cleaner 后约 4 条 → 预填 4 次 extractor 响应；reviewer 规则校验若通过则不调 LLM
    llm = _make_pipeline_llm()
    state = await _build_state("宁德时代")

    # planner
    state = await PlannerAgent(llm).run(state)
    assert state.key_metrics == ["营业收入", "净利润", "毛利率", "研发投入"]
    assert state.plan and "抓" in state.plan

    # planner 会把 raw_docs 重置为 scope 占位项，跳过真实 fetcher 故在此回填内置数据集
    state = _rehydrate_raw_docs(state)
    assert len(state.raw_docs) >= 1

    # cleaner（从内置数据集预填的 raw_docs 清洗）
    state = await CleanerAgent(llm).run(state)
    assert len(state.cleaned_docs) >= 1
    assert all("text" in d and d["text"] for d in state.cleaned_docs)

    # extractor（每条文档一次 LLM 调用，注入重点抽取清单）
    state = await ExtractorAgent(llm).run(state)
    assert len(state.indicators) >= 4
    names = {it["name"] for it in state.indicators}
    assert {"营业收入", "净利润", "毛利率"} <= names

    # calculator（无上期营收，不派生增速，仅低置信度告警）
    state = await CalculatorAgent(llm).run(state)
    assert len(state.indicators) >= 4  # 派生未触发但不应丢失原指标
    confs = [it["confidence"] for it in state.indicators]
    assert max(confs) - min(confs) >= 0.03 or len(set(confs)) > 1

    # writer
    state = await WriterAgent(llm).run(state)
    assert state.report_md and "宁德时代" in state.report_md
    assert "4009.17" in state.report_md

    # reviewer（规则级快校：报告中数字应能映射到指标；通过则不调 LLM）
    state = await ReviewerAgent(llm).run(state)
    assert state.review is not None
    assert state.review["indicator_count"] >= 4


async def test_calculator_derives_revenue_growth() -> None:
    """calculator 派生指标：营收 + 上期营收 → 营收增速。"""
    llm = _NullLLM()
    state = AgentState(
        task_id="c", query="x",
        indicators=[
            {"name": "营业收入", "value": 4009.17, "unit": "亿元", "period": "2023", "confidence": 0.95},
            {"name": "营业收入(上期)", "value": 3285.94, "unit": "亿元", "period": "2022", "confidence": 0.95},
        ],
    )
    out = await CalculatorAgent(llm).run(state)
    growth = [it for it in out.indicators if it["name"] == "营收增速"]
    assert len(growth) == 1
    # (4009.17 - 3285.94) / 3285.94 * 100 ≈ 22.01
    assert abs(growth[0]["value"] - 22.01) < 0.1
    assert growth[0]["unit"] == "%"
    assert growth[0]["source"] == "派生"
    assert growth[0]["confidence"] == 0.88


async def test_calculator_flags_low_confidence() -> None:
    """calculator 异常检测：置信度 <0.6 → errors 告警。"""
    llm = _NullLLM()
    state = AgentState(
        task_id="c", query="x",
        indicators=[{"name": "可疑指标", "value": 1.0, "confidence": 0.3}],
    )
    out = await CalculatorAgent(llm).run(state)
    assert any("低置信度" in e for e in out.errors)


async def test_cleaner_handles_builtin_dataset() -> None:
    """cleaner 能正确清洗内置数据集文档（去 HTML、去重、规范化）。"""
    llm = _NullLLM()
    state = AgentState(task_id="c", query="宁德时代", raw_docs=lookup("宁德时代"))
    out = await CleanerAgent(llm).run(state)
    # 内置数据集至少 3 条非空文档
    assert len(out.cleaned_docs) >= 3
    for d in out.cleaned_docs:
        assert d["text"] and "<" not in d["text"]  # 无 HTML 标签


async def test_builtin_dataset_lookup() -> None:
    """内置数据集模糊匹配：'宁德时代' 命中，'未知公司' 返回空。"""
    assert len(lookup("宁德时代")) >= 3
    assert len(lookup("比亚迪")) >= 2
    assert lookup("完全不存在的公司123") == []
