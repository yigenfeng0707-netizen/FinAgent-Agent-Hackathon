"""Word 研报导出（python-docx + 指标表 + 可选图表）。"""
from __future__ import annotations

import io
import re
from datetime import datetime
from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


def _set_doc_font(doc: Document) -> None:
    style = doc.styles["Normal"]
    style.font.name = "Microsoft YaHei"
    style.font.size = Pt(11)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")


def _add_cover(doc: Document, subject: str, task_id: str) -> None:
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("FinAgent 投研简报")
    run.bold = True
    run.font.size = Pt(26)
    run.font.color.rgb = RGBColor(0x15, 0x65, 0xC0)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = sub.add_run(subject)
    r2.font.size = Pt(18)
    r2.bold = True

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta.add_run(
        f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}  |  "
        f"任务 ID：{task_id}  |  FinAgent v0.1"
    ).font.size = Pt(10)
    doc.add_paragraph()


def _add_indicator_table(doc: Document, indicators: list[dict[str, Any]]) -> None:
    if not indicators:
        return
    doc.add_heading("关键财务指标", level=1)
    table = doc.add_table(rows=1, cols=5)
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    for i, text in enumerate(["指标", "数值", "单位", "周期", "置信度"]):
        hdr[i].text = text
        for p in hdr[i].paragraphs:
            for r in p.runs:
                r.bold = True
    for it in indicators:
        row = table.add_row().cells
        row[0].text = str(it.get("name", ""))
        row[1].text = str(it.get("value", ""))
        row[2].text = str(it.get("unit", ""))
        row[3].text = str(it.get("period", ""))
        conf = it.get("confidence", 1.0)
        try:
            row[4].text = f"{float(conf) * 100:.0f}%"
        except (TypeError, ValueError):
            row[4].text = str(conf)
    doc.add_paragraph()


def _add_indicator_chart(doc: Document, indicators: list[dict[str, Any]]) -> None:
    """数值型指标 Top5 柱状图（嵌入 Word）。"""
    numeric: list[tuple[str, float]] = []
    for it in indicators:
        try:
            v = float(it.get("value", ""))
            name = str(it.get("name", ""))[:12]
            numeric.append((name, v))
        except (TypeError, ValueError):
            continue
    if len(numeric) < 2:
        return
    numeric.sort(key=lambda x: x[1], reverse=True)
    numeric = numeric[:5]

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
        plt.rcParams["axes.unicode_minus"] = False
        fig, ax = plt.subplots(figsize=(6, 3.2))
        names = [n for n, _ in numeric]
        vals = [v for _, v in numeric]
        bars = ax.bar(names, vals, color="#3B82F6")
        ax.set_title("核心指标对比", fontsize=12)
        ax.tick_params(axis="x", rotation=20, labelsize=9)
        for bar, val in zip(bars, vals, strict=True):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height(),
                f"{val:g}",
                ha="center",
                va="bottom",
                fontsize=8,
            )
        fig.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=150)
        plt.close(fig)
        buf.seek(0)
        doc.add_heading("指标可视化", level=2)
        doc.add_picture(buf, width=Inches(5.8))
        doc.add_paragraph()
    except Exception:
        return


def _add_review_block(doc: Document, review: dict[str, Any]) -> None:
    doc.add_heading("数字一致性复核", level=1)
    ok = review.get("consistent", True)
    p = doc.add_paragraph()
    run = p.add_run("✓ 数字一致性通过" if ok else "✗ 发现不一致项")
    run.bold = True
    run.font.color.rgb = RGBColor(0x10, 0xB9, 0x81) if ok else RGBColor(0xEF, 0x44, 0x44)
    violations = review.get("violations") or []
    for v in violations[:10]:
        doc.add_paragraph(
            f"- {v.get('indicator', '')}: 期望 {v.get('expected', '')}，"
            f"报告 {v.get('report_value', '')}",
            style="List Bullet",
        )


def _parse_markdown_to_docx(doc: Document, md: str) -> None:
    """简易 Markdown → Word（标题/列表/表格/段落）。"""
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("# "):
            doc.add_heading(line[2:].strip(), level=1)
        elif line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=2)
        elif line.startswith("### "):
            doc.add_heading(line[4:].strip(), level=3)
        elif line.strip().startswith("|") and "|" in line:
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(set(c) <= {"-", ":"} for c in row):
                    rows.append(row)
                i += 1
            i -= 1
            if rows:
                tbl = doc.add_table(rows=len(rows), cols=len(rows[0]))
                tbl.style = "Table Grid"
                for ri, row in enumerate(rows):
                    for ci, cell in enumerate(row):
                        tbl.rows[ri].cells[ci].text = cell
                doc.add_paragraph()
        elif re.match(r"^[-*]\s+", line.strip()):
            doc.add_paragraph(re.sub(r"^[-*]\s+", "", line.strip()), style="List Bullet")
        elif re.match(r"^\d+\.\s+", line.strip()):
            doc.add_paragraph(re.sub(r"^\d+\.\s+", "", line.strip()), style="List Number")
        elif line.strip().startswith(">"):
            p = doc.add_paragraph(line.strip().lstrip(">").strip())
            p.paragraph_format.left_indent = Cm(0.5)
            for r in p.runs:
                r.italic = True
        elif line.strip():
            doc.add_paragraph(line.strip())
        i += 1


def build_docx(
    *,
    subject: str,
    task_id: str,
    report_md: str,
    indicators: list[dict[str, Any]],
    review: dict[str, Any],
) -> bytes:
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)
    _set_doc_font(doc)
    _add_cover(doc, subject, task_id)
    _add_indicator_table(doc, indicators)
    _add_indicator_chart(doc, indicators)
    _add_review_block(doc, review)
    doc.add_page_break()
    doc.add_heading("完整研报", level=1)
    _parse_markdown_to_docx(doc, report_md)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def safe_filename(subject: str) -> str:
    name = re.sub(r'[\\/:*?"<>|]', "_", subject.strip()) or "report"
    return f"FinAgent_{name}_{datetime.now().strftime('%Y%m%d')}.docx"
