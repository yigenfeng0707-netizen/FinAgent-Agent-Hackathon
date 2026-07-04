"""Word 导出单测。"""
from __future__ import annotations

from finagent.export.docx import build_docx, docx_stats, safe_filename


def test_build_docx_minimal() -> None:
    md = (  # noqa: E501
        "# 宁德时代 每日投研简报\n\n## 一、核心观点\n\n1. 营收净利双增\n2. 市占率全球第一\n\n"
        "## 二、关键财务指标\n\n| 指标 | 数值 |\n|---|---|\n| 营收 | 4009 |\n\n"
        "## 四、风险提示\n\n- 原材料价格波动"
    )
    indicators = [
        {"name": "营收", "value": 4009, "unit": "亿元", "period": "2024", "confidence": 0.9},
        {"name": "净利润", "value": 441, "unit": "亿元", "period": "2024", "confidence": 0.85},
        {"name": "全球市占率", "value": 36.8, "unit": "%", "period": "2024", "confidence": 0.92},
        {"name": "储能市占率", "value": 40, "unit": "%", "period": "2024", "confidence": 0.9},
    ]
    data = build_docx(
        subject="宁德时代",
        task_id="abc123",
        report_md=md,
        indicators=indicators,
        review={"consistent": True, "violations": []},
        model="test-model",
    )
    assert isinstance(data, bytes)
    assert len(data) > 5000
    assert data[:2] == b"PK"
    stats = docx_stats(data)
    assert stats["tables"] >= 2
    assert stats["images"] >= 2  # 财务柱状图 + 市占率饼图 + 置信度


def test_safe_filename() -> None:
    name = safe_filename("宁德时代/测试", suffix="gpt55")
    assert "/" not in name
    assert "gpt55" in name
    assert name.endswith(".docx")
