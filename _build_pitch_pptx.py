"""基于官方 Agent Hackathon.pptx 模板生成 FinAgent 5 分钟路演 PPT。"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(r"D:\atomCode")
TEMPLATE = ROOT / "Agent Hackathon.pptx"
OUTPUT = ROOT / "FinAgent-Pitch.pptx"

# 官方模板配色（浅底内容页 + 蓝色强调）
TITLE_COLOR = RGBColor(0x15, 0x65, 0xC0)
BODY_COLOR = RGBColor(0x33, 0x33, 0x33)
ACCENT_COLOR = RGBColor(0xE5, 0x39, 0x35)
MUTED_COLOR = RGBColor(0x66, 0x66, 0x66)

FONT = "微软雅黑"


def delete_slide(prs: Presentation, index: int) -> None:
    slide_id = prs.slides._sldIdLst[index]  # noqa: SLF001
    r_id = slide_id.rId
    prs.part.drop_rel(r_id)
    del prs.slides._sldIdLst[index]


def set_run_style(run, *, size: int, bold: bool = False, color=BODY_COLOR) -> None:
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def fill_title_placeholder(slide, lines: list[str]) -> None:
    for shape in slide.shapes:
        if not shape.is_placeholder:
            continue
        if shape.placeholder_format.type == 3:  # CENTER_TITLE
            tf = shape.text_frame
            tf.clear()
            for i, line in enumerate(lines):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                p.alignment = PP_ALIGN.CENTER
                run = p.add_run()
                run.text = line
                set_run_style(run, size=44 if i == 0 else 28, bold=i == 0, color=TITLE_COLOR if i == 0 else MUTED_COLOR)
            return


def fill_toc(slide, items: list[str]) -> None:
    placeholders = [sh for sh in slide.shapes if sh.is_placeholder and sh.has_text_frame]
    placeholders.sort(key=lambda s: (s.top, s.left))
    for ph, text in zip(placeholders, items, strict=False):
        tf = ph.text_frame
        tf.clear()
        p = tf.paragraphs[0]
        run = p.add_run()
        run.text = text
        set_run_style(run, size=24, bold=True, color=TITLE_COLOR)


def add_content_slide(prs, layout, title: str, bullets: list[str], *, note: str = "") -> None:
    slide = prs.slides.add_slide(layout)
    # 标题
    box = slide.shapes.add_textbox(Inches(0.85), Inches(0.55), Inches(11.5), Inches(0.9))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = title
    set_run_style(run, size=34, bold=True, color=TITLE_COLOR)

    # 正文
    body = slide.shapes.add_textbox(Inches(0.85), Inches(1.55), Inches(11.5), Inches(5.6))
    btf = body.text_frame
    btf.word_wrap = True
    btf.vertical_anchor = MSO_ANCHOR.TOP
    for i, line in enumerate(bullets):
        p = btf.paragraphs[0] if i == 0 else btf.add_paragraph()
        p.space_after = Pt(10)
        p.level = 0
        if line.startswith("##"):
            run = p.add_run()
            run.text = line[2:].strip()
            set_run_style(run, size=22, bold=True, color=TITLE_COLOR)
        elif line.startswith(">>"):
            run = p.add_run()
            run.text = line[2:].strip()
            set_run_style(run, size=26, bold=True, color=ACCENT_COLOR)
        else:
            run = p.add_run()
            run.text = line
            set_run_style(run, size=22, color=BODY_COLOR)

    if note:
        slide.notes_slide.notes_text_frame.text = note


def build() -> Path:
    prs = Presentation(str(TEMPLATE))
    cover_layout = prs.slide_layouts[0]
    toc_layout = prs.slide_layouts[1]
    content_layout = prs.slide_layouts[2]
    end_layout = prs.slide_layouts[3]

    # 保留封面、目录，删除示例内容页与尾页后重建
    cover_slide = prs.slides[0]
    toc_slide = prs.slides[1]
    delete_slide(prs, 3)  # 先删尾页
    delete_slide(prs, 2)  # 再删空白内容页

    fill_title_placeholder(
        cover_slide,
        ["FinAgent", "金融投研多智能体助理"],
    )
    cover_slide.notes_slide.notes_text_frame.text = (
        "【0:00-0:15 封面】\n"
        "FinAgent，金融投研多智能体助理。昇腾 × AtomGit Agent Hackathon 总决赛作品。"
    )

    fill_toc(
        toc_slide,
        [
            "01  行业痛点",
            "02  解决方案",
            "03  现场 Demo",
            "04  技术亮点",
            "05  量化收益",
            "06  商业化路径",
        ],
    )
    toc_slide.notes_slide.notes_text_frame.text = (
        "【0:15-0:30 目录】\n"
        "今天从痛点、方案、Demo、技术、收益到商业化，5 分钟讲清 FinAgent 如何落地。"
    )

    slides_data: list[tuple[str, list[str], str]] = [
        (
            "01  行业痛点",
            [
                "金融分析师每天阅读 50+ 份财报、公告与行业资讯",
                ">>60% 工时耗于重复摘要、提取指标、套用研报模板",
                "真正用于深度判断的决策时间被严重压缩",
                "这是券商研究所、基金投研团队的共性高频痛点",
            ],
            "【0:30-1:00 痛点 · 30s】强调 60% 红色数字，引出「替代重复劳动」需求。",
        ),
        (
            "02  解决方案 · 7-Agent 流水线",
            [
                "规划 → 抓取 → 清洗 → 抽取 → 计算 → 生成 → 复核",
                "输入公司/行业名称，一键生成可决策的每日投研简报",
                "辅以 RAG 财务知识库 + 数字一致性双层复核",
                "对齐真实投研工作流，全程无人干预",
            ],
            "【1:00-1:40 方案 · 40s】指流程图，一句话讲清 7 个 Agent 分工。",
        ),
        (
            "03  现场 Demo",
            [
                ">>输入「宁德时代」→ 43 秒生成完整投研简报",
                "15+ 关键财务指标（含置信度）",
                "4 大业务分析板块 + 风险提示 + 引用来源",
                "数字一致性复核：✓ 通过",
                "##演示方式",
                "优先：播放 FinAgent-cinema.mp4（5 分钟电影级 Demo）",
                "备用：本地 Docker http://localhost:3000 实机演示",
            ],
            "【1:40-2:30 Demo · 50s】切视频或浏览器，这是 Aha Moment，勿超时。",
        ),
        (
            "04  技术亮点",
            [
                "昇腾算力底座：GLM-5.2 昇腾 0Day 适配 + Atlas NPU 本地部署",
                "1M 长上下文：整份年报一次性载入，避免切片丢指标",
                "数字双层复核：规则级快校 + LLM 深度校验",
                "合规可追溯：仅公开披露数据，引用标注来源",
            ],
            "【2:30-3:15 技术 · 45s】突出昇腾 + 长上下文 + 金融可信度。",
        ),
        (
            "05  量化收益（实测）",
            [
                "单份研报：人工 135 分钟 → FinAgent 43 秒，提效 99.5%",
                "替代 55%+ 分析师重复劳动，年省 ~13 万/人",
                ">>ROI 6.5×（SaaS ¥1,980/月 · 私有化 ¥20 万/年）",
                "测试条件：宁德时代单期，GLM-5.2，Token ~1.5 万",
            ],
            "【3:15-3:50 收益 · 35s】表格数字是评委记忆点，语速稍慢。",
        ),
        (
            "06  商业化路径",
            [
                "目标客户：券商研究所 / 基金投研 / 企业战略投资部",
                "落地路径：试点 POC → 行业口碑 → SaaS 规模复制",
                "竞争壁垒：真实替代率可量化 + 昇腾自主可控 + 数字复核",
                ">>代码创造价值，Agent 成为行业生产力",
            ],
            "【3:50-4:50 商业 · 60s】收束到可落地、可收费、可复用。",
        ),
    ]

    for title, bullets, note in slides_data:
        add_content_slide(prs, content_layout, title, bullets, note=note)

    # 官方尾页
    end_slide = prs.slides.add_slide(end_layout)
    end_slide.notes_slide.notes_text_frame.text = (
        "【4:50-5:00 尾页 · 10s】\n"
        "感谢评委，欢迎 7 月 4 日上海四行仓库总决赛交流。FinAgent 团队。"
    )

    prs.save(str(OUTPUT))
    return OUTPUT


if __name__ == "__main__":
    out = build()
    print(f"OK: {out} ({out.stat().st_size // 1024} KB, {len(Presentation(str(out)).slides)} slides)")
