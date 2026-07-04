"""Word 研报导出 — 图文并茂、可直接使用的专业投研文档。"""
from __future__ import annotations

import io
import re
import zipfile
from datetime import datetime
from typing import Any

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

from ..report_meta import normalize_report_meta
from .charts import chart_confidence, chart_financial_bar, chart_market_pie
from .docx_fonts import FONT_EA, apply_run_font, style_paragraph_runs


BRAND = RGBColor(0x15, 0x65, 0xC0)
HEADER_BG = "1565C0"
ROW_ALT = "F0F4FA"
OK = RGBColor(0x10, 0xB9, 0x81)
WARN = RGBColor(0xEF, 0x44, 0x44)
FONT = FONT_EA


def _add_heading(doc: Document, text: str, level: int) -> None:
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        apply_run_font(run, bold=True)
        run.font.color.rgb = BRAND


def _add_para(doc: Document, text: str, *, style: str | None = None) -> None:
    p = doc.add_paragraph(text, style=style) if style else doc.add_paragraph(text)
    style_paragraph_runs(p)


def _set_doc_font(doc: Document) -> None:
    style = doc.styles["Normal"]
    style.font.name = FONT
    style.font.size = Pt(11)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    for level in range(1, 4):
        hs = doc.styles[f"Heading {level}"]
        hs.font.name = FONT
        hs.font.color.rgb = BRAND
        hs._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)


def _shade_cell(cell: Any, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def _set_cell_text(cell: Any, text: str, *, bold: bool = False, color: RGBColor | None = None) -> None:
    cell.text = ""
    run = cell.paragraphs[0].add_run(str(text))
    apply_run_font(run, size=10 if not bold else 11, bold=bold)
    if color:
        run.font.color.rgb = color


def _add_footer(doc: Document, subject: str) -> None:
    p = doc.sections[0].footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(f"FinAgent 投研研报 · {subject} · 仅供内部研究参考")
    apply_run_font(run, size=9)
    run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)


def _add_cover(doc: Document, subject: str, task_id: str, model: str = "") -> None:
    for _ in range(3):
        doc.add_paragraph()
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("FinAgent 投研简报")
    apply_run_font(run, size=32, bold=True)
    run.font.color.rgb = BRAND
    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = sub.add_run(subject)
    apply_run_font(r2, size=22, bold=True)
    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    parts = [f"生成时间：{datetime.now():%Y-%m-%d %H:%M}", f"任务 ID：{task_id}"]
    if model:
        parts.append(f"模型：{model}")
    parts.append("FinAgent v0.1")
    mr = meta.add_run("  |  ".join(parts))
    apply_run_font(mr, size=10)
    mr.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
    doc.add_page_break()


def _add_executive_summary(doc: Document, report_md: str) -> None:
    points: list[str] = []
    in_section = False
    for line in report_md.splitlines():
        if "核心观点" in line:
            in_section = True
            continue
        if in_section and line.startswith("##"):
            break
        m = re.match(r"^[\d\-*]+\.?\s*(.+)", line.strip())
        if in_section and m:
            points.append(m.group(1).strip())
    if not points:
        return
    _add_heading(doc, "执行摘要", 1)
    tbl = doc.add_table(rows=1, cols=1)
    cell = tbl.rows[0].cells[0]
    _shade_cell(cell, "E8F0FE")
    cell.text = ""
    for i, pt in enumerate(points[:5]):
        p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        run = p.add_run(f"• {pt}")
        apply_run_font(run, size=11)
    doc.add_paragraph()


def _add_styled_indicator_table(doc: Document, indicators: list[dict[str, Any]]) -> None:
    if not indicators:
        return
    _add_heading(doc, "关键财务指标", 1)
    cols = ["指标", "数值", "单位", "周期", "置信度"]
    table = doc.add_table(rows=1 + len(indicators), cols=len(cols))
    table.style = "Table Grid"
    for ci, h in enumerate(cols):
        cell = table.rows[0].cells[ci]
        _shade_cell(cell, HEADER_BG)
        _set_cell_text(cell, h, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
    for ri, it in enumerate(indicators, start=1):
        try:
            conf_s = f"{float(it.get('confidence', 1.0)) * 100:.0f}%"
        except (TypeError, ValueError):
            conf_s = str(it.get("confidence", ""))
        vals = [str(it.get("name", "")), str(it.get("value", "")), str(it.get("unit", "")),
                str(it.get("period", "")), conf_s]
        for ci, v in enumerate(vals):
            cell = table.rows[ri].cells[ci]
            if ri % 2 == 0:
                _shade_cell(cell, ROW_ALT)
            _set_cell_text(cell, v, bold=(ci == 1))
    doc.add_paragraph()


def _add_chart_png(doc: Document, png: bytes, heading: str, width: float = 5.8) -> None:
    buf = io.BytesIO(png)
    _add_heading(doc, heading, 2)
    doc.add_picture(buf, width=Inches(width))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run("数据来源：FinAgent 自动抽取 · 公开披露信息")
    apply_run_font(r, size=9)
    r.font.color.rgb = RGBColor(0x99, 0x99, 0x99)
    doc.add_paragraph()


def _add_financial_bar_chart(doc: Document, indicators: list[dict[str, Any]]) -> None:
    png = chart_financial_bar(indicators)
    if png:
        _add_chart_png(doc, png, "图 1  核心财务指标")


def _add_market_share_pie(doc: Document, indicators: list[dict[str, Any]]) -> None:
    png = chart_market_pie(indicators)
    if png:
        _add_chart_png(doc, png, "图 2  市占率结构")


def _add_confidence_chart(doc: Document, indicators: list[dict[str, Any]]) -> None:
    png = chart_confidence(indicators)
    if png:
        _add_chart_png(doc, png, "图 3  数据置信度")


def _add_review_block(doc: Document, review: dict[str, Any]) -> None:
    _add_heading(doc, "数字一致性复核", 1)
    ok = review.get("consistent", True)
    tbl = doc.add_table(rows=1, cols=1)
    cell = tbl.rows[0].cells[0]
    _shade_cell(cell, "ECFDF5" if ok else "FEF2F2")
    txt = "通过 — 研报数字与抽取指标一致" if ok else "未通过 — 发现不一致项"
    _set_cell_text(cell, txt, bold=True, color=OK if ok else WARN)


def _add_styled_md_table(doc: Document, rows: list[list[str]]) -> None:
    if not rows:
        return
    ncols = max(len(r) for r in rows)
    tbl = doc.add_table(rows=len(rows), cols=ncols)
    tbl.style = "Table Grid"
    for ri, row in enumerate(rows):
        for ci in range(ncols):
            val = row[ci] if ci < len(row) else ""
            cell = tbl.rows[ri].cells[ci]
            if ri == 0:
                _shade_cell(cell, HEADER_BG)
                _set_cell_text(cell, val, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
            else:
                if ri % 2 == 0:
                    _shade_cell(cell, ROW_ALT)
                _set_cell_text(cell, val)


def _parse_markdown_to_docx(doc: Document, md: str, *, skip_indicator_table: bool = True) -> None:
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if skip_indicator_table and "关键财务指标" in line and line.startswith("##"):
            while i < len(lines) and not (lines[i].startswith("##") and "关键财务" not in lines[i]):
                i += 1
            continue
        if line.startswith("# ") and "投研简报" not in line:
            _add_heading(doc, line[2:].strip(), 1)
        elif line.startswith("## "):
            _add_heading(doc, line[3:].strip(), 2)
        elif line.startswith("### "):
            _add_heading(doc, line[4:].strip(), 3)
        elif line.strip().startswith("|") and "|" in line:
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(set(c) <= {"-", ":"} for c in row):
                    rows.append(row)
                i += 1
            i -= 1
            _add_styled_md_table(doc, rows)
            doc.add_paragraph()
        elif re.match(r"^[-*]\s+", line.strip()):
            _add_para(doc, re.sub(r"^[-*]\s+", "", line.strip()), style="List Bullet")
        elif re.match(r"^\d+\.\s+", line.strip()):
            _add_para(doc, re.sub(r"^\d+\.\s+", "", line.strip()), style="List Number")
        elif line.strip().startswith(">"):
            p = doc.add_paragraph(line.strip().lstrip(">").strip())
            p.paragraph_format.left_indent = Cm(0.5)
            style_paragraph_runs(p)
            for r in p.runs:
                r.italic = True
        elif line.strip().startswith("**") and line.strip().endswith("**"):
            p = doc.add_paragraph()
            run = p.add_run(line.strip().strip("*"))
            apply_run_font(run, bold=True)
            run.font.color.rgb = BRAND
        elif line.strip():
            _add_para(doc, line.strip())
        i += 1


def docx_stats(data: bytes) -> dict[str, int]:
    stats = {"size_bytes": len(data), "tables": 0, "images": 0, "paragraphs": 0}
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        stats["images"] = sum(1 for n in zf.namelist() if n.startswith("word/media/"))
        if "word/document.xml" in zf.namelist():
            xml = zf.read("word/document.xml").decode("utf-8", errors="ignore")
            stats["tables"] = xml.count("<w:tbl")
            stats["paragraphs"] = xml.count("<w:p ")
    return stats


def build_docx(
    *,
    subject: str,
    task_id: str,
    report_md: str,
    indicators: list[dict[str, Any]],
    review: dict[str, Any],
    model: str = "",
) -> bytes:
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.3)
    section.right_margin = Cm(2.3)
    _set_doc_font(doc)
    report_md = normalize_report_meta(report_md, subject=subject)
    _add_cover(doc, subject, task_id, model=model)
    _add_executive_summary(doc, report_md)
    _add_styled_indicator_table(doc, indicators)
    _add_financial_bar_chart(doc, indicators)
    _add_market_share_pie(doc, indicators)
    _add_confidence_chart(doc, indicators)
    _add_review_block(doc, review)
    doc.add_page_break()
    _add_heading(doc, "完整研报正文", 1)
    _parse_markdown_to_docx(doc, report_md, skip_indicator_table=True)
    _add_footer(doc, subject)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def safe_filename(subject: str, suffix: str = "") -> str:
    name = re.sub(r'[\\/:*?"<>|]', "_", subject.strip()) or "report"
    tag = f"_{suffix}" if suffix else ""
    return f"FinAgent_{name}{tag}_{datetime.now().strftime('%Y%m%d')}.docx"
