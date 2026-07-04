"""研报元信息单测。"""
from __future__ import annotations

from finagent.report_meta import normalize_report_meta


def test_normalize_replaces_stale_date() -> None:
    md = "# 宁德时代 每日投研简报\n\n> 生成时间：2024-05-22 ｜ 主体：宁德时代 ｜ FinAgent v0.1\n\n## 摘要"
    out = normalize_report_meta(md, subject="宁德时代", date="2026-07-03")
    assert "2024-05-22" not in out
    assert "2026-07-03" in out
    assert "主体：宁德时代" in out


def test_normalize_inserts_meta_if_missing() -> None:
    md = "# 测试\n\n正文"
    out = normalize_report_meta(md, subject="测试公司", date="2026-07-03")
    assert "2026-07-03" in out
