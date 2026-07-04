"""研报元信息（生成时间等）规范化。"""
from __future__ import annotations

import re
from datetime import datetime


def normalize_report_meta(md: str, *, subject: str, date: str | None = None) -> str:
    """统一研报头部生成时间与主体。"""
    today = date or datetime.now().strftime("%Y-%m-%d")
    meta = f"> 生成时间：{today} ｜ 主体：{subject} ｜ FinAgent v0.1"
    if re.search(r"^>\s*生成时间：", md, re.MULTILINE):
        return re.sub(r"^>\s*生成时间：[^\n]*", meta, md, count=1, flags=re.MULTILINE)
    lines = md.splitlines()
    out: list[str] = []
    inserted = False
    for i, line in enumerate(lines):
        out.append(line)
        if not inserted and line.startswith("# ") and i + 1 < len(lines) and lines[i + 1].strip() == "":
            out.append("")
            out.append(meta)
            inserted = True
    if not inserted:
        out = [f"# {subject} 每日投研简报", "", meta, ""] + lines
    return "\n".join(out)
