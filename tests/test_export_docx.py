"""Word 导出单测。"""
from __future__ import annotations

from finagent.export.docx import build_docx, safe_filename


def test_build_docx_minimal() -> None:
    data = build_docx(
        subject="宁德时代",
        task_id="abc123",
        report_md="# 摘要\n\n测试研报内容。\n\n## 风险提示\n\n- 政策风险",
        indicators=[
            {"name": "营收", "value": 1000, "unit": "亿元", "period": "2024", "confidence": 0.9},
            {"name": "净利润", "value": 120, "unit": "亿元", "period": "2024", "confidence": 0.85},
        ],
        review={"consistent": True, "violations": []},
    )
    assert isinstance(data, bytes)
    assert len(data) > 1000
    assert data[:2] == b"PK"  # zip/docx magic


def test_safe_filename() -> None:
    name = safe_filename("宁德时代/测试")
    assert "/" not in name
    assert name.endswith(".docx")
