"""指标置信度校准：规则 + 多源交叉验证，避免 LLM 自评一律 95%。"""
from __future__ import annotations

import re
from typing import Any


def _as_float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _value_variants(value: Any) -> list[str]:
    fv = _as_float(value)
    if fv is None:
        s = str(value).strip()
        return [s] if s else []
    raw = f"{fv:g}"
    return list(dict.fromkeys([raw, f"{fv:.2f}", f"{fv:.1f}", f"{fv:.0f}"]))


def _value_in_text(value: Any, text: str) -> bool:
    if not text:
        return False
    for v in _value_variants(value):
        if v and v in text:
            return True
    fv = _as_float(value)
    if fv is not None and re.search(rf"{re.escape(str(fv).split('.')[0])}(?:\.\d+)?", text):
        return True
    return False


def _doc_scope(doc: dict) -> str:
    return str(doc.get("scope", "") or doc.get("source", "")).lower()


def _count_doc_hits(value: Any, docs: list[dict]) -> int:
    return sum(1 for d in docs if _value_in_text(value, d.get("text", "")))


def _doc_types_with_value(value: Any, docs: list[dict]) -> list[str]:
    types: list[str] = []
    for d in docs:
        if _value_in_text(value, d.get("text", "")):
            types.append(_doc_scope(d) or "other")
    return types


def _source_tier(it: dict, docs: list[dict]) -> str:
    src = str(it.get("source", "") or it.get("source_doc", "")).lower()
    if it.get("source") == "派生":
        return "derived"
    joined = " ".join(_doc_scope(d) for d in docs) + " " + src
    if "年报" in joined or "年度报告" in joined:
        return "annual"
    if "公告" in joined:
        return "announcement"
    if any(k in joined for k in ("资讯", "竞品", "行业")):
        return "news"
    return "other"


def _name_penalty(name: str) -> float:
    fuzzy = ("预计", "约", "推测", "或", "左右", "区间", "有望")
    return 0.12 if any(k in name for k in fuzzy) else 0.0


def calibrate_indicators(
    indicators: list[dict],
    *,
    cleaned_docs: list[dict] | None = None,
    key_metrics: list[str] | None = None,
) -> list[dict]:
    """对抽取/派生指标做客观校准，返回新 list（含 confidence 与 confidence_basis）。"""
    docs = cleaned_docs or []
    keys = {k.strip() for k in (key_metrics or []) if k.strip()}
    out: list[dict] = []

    for it in indicators:
        row = dict(it)
        name = str(row.get("name", ""))
        hit_types = _doc_types_with_value(row.get("value"), docs)
        tier = _source_tier(row, docs)
        hits = len(hit_types) or _count_doc_hits(row.get("value"), docs)
        in_text = hits > 0
        llm_raw = _as_float(row.get("confidence"))
        llm_prior = min(max(llm_raw if llm_raw is not None else 0.82, 0.5), 0.98)

        if tier == "derived":
            score = 0.88
            basis = "公式派生（双指标可核对）"
        else:
            score = 0.58
            parts: list[str] = ["基线58%"]

            if in_text:
                score += 0.16
                parts.append("原文可核对+16%")
            if hits >= 2:
                score += 0.08
                parts.append("多源交叉+8%")

            has_annual = any("年报" in t for t in hit_types)
            has_news = any(t for t in hit_types if any(k in t for k in ("资讯", "竞品", "行业")))
            has_announce = any("公告" in t for t in hit_types)

            if has_annual:
                score += 0.10
                parts.append("年报命中+10%")
            elif has_announce:
                score += 0.06
                parts.append("公告命中+6%")
            elif has_news and not has_annual:
                score -= 0.12
                parts.append("仅资讯来源-12%")

            if keys and any(k in name for k in keys):
                score += 0.05
                parts.append("规划重点+5%")

            pen = _name_penalty(name)
            if pen:
                score -= pen
                parts.append("表述模糊-12%")

            if not in_text:
                score -= 0.18
                parts.append("未在原文命中-18%")

            score = 0.74 * score + 0.26 * llm_prior
            basis = "；".join(parts)

        score = round(min(max(score, 0.55), 0.98), 2)
        row["confidence"] = score
        row["confidence_basis"] = basis
        out.append(row)

    return out
