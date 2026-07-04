"""图表渲染单测。"""
from __future__ import annotations

import base64

from finagent.export.charts import build_chart_images, chart_financial_bar


def test_chart_financial_bar_png() -> None:
    indicators = [
        {"name": "营收", "value": 4009, "unit": "亿元", "confidence": 0.9},
        {"name": "净利润", "value": 441, "unit": "亿元", "confidence": 0.85},
    ]
    png = chart_financial_bar(indicators)
    assert png is not None
    assert png[:8] == b"\x89PNG\r\n\x1a\n"


def test_build_chart_images() -> None:
    indicators = [
        {"name": "营收", "value": 4009, "unit": "亿元", "confidence": 0.9},
        {"name": "净利润", "value": 441, "unit": "亿元", "confidence": 0.85},
        {"name": "全球市占率", "value": 36.8, "unit": "%", "confidence": 0.92},
        {"name": "储能市占率", "value": 40, "unit": "%", "confidence": 0.9},
    ]
    charts = build_chart_images(indicators)
    assert len(charts) >= 2
    for c in charts:
        assert c["id"]
        assert c["title"]
        raw = base64.b64decode(c["png_base64"])
        assert raw[:8] == b"\x89PNG\r\n\x1a\n"
