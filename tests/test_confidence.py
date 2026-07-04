"""置信度校准单测。"""
from __future__ import annotations

from finagent.confidence import calibrate_indicators
from finagent.data.builtin_dataset import lookup


def test_calibrate_spreads_scores_for_builtin_docs() -> None:
    docs = lookup("宁德时代")
    indicators = [
        {"name": "营业收入", "value": 4009.17, "unit": "亿元", "period": "2023年报", "confidence": 0.95},
        {"name": "全球市占率", "value": 36.8, "unit": "%", "period": "2023", "confidence": 0.95},
        {"name": "动力电池装机量", "value": 167.1, "unit": "GWh", "period": "2023", "confidence": 0.95},
    ]
    out = calibrate_indicators(
        indicators,
        cleaned_docs=docs,
        key_metrics=["营业收入", "净利润"],
    )
    scores = [it["confidence"] for it in out]
    assert max(scores) - min(scores) >= 0.05
    assert all(0.55 <= s <= 0.98 for s in scores)
    rev = next(it for it in out if it["name"] == "营业收入")
    news_only = next(it for it in out if it["name"] == "动力电池装机量")
    assert rev["confidence"] >= 0.88
    assert news_only["confidence"] <= 0.82
    assert rev["confidence"] - news_only["confidence"] >= 0.08
    assert "confidence_basis" in rev


def test_derived_metric_fixed_score() -> None:
    out = calibrate_indicators(
        [{"name": "营收增速", "value": 22.01, "unit": "%", "source": "派生", "confidence": 0.95}],
    )
    assert out[0]["confidence"] == 0.88
    assert "公式派生" in out[0]["confidence_basis"]


def test_missing_in_text_penalized() -> None:
    docs = lookup("宁德时代")
    out = calibrate_indicators(
        [{"name": "虚构指标", "value": 99999, "unit": "亿元", "confidence": 0.95}],
        cleaned_docs=docs,
    )
    assert out[0]["confidence"] < 0.75
