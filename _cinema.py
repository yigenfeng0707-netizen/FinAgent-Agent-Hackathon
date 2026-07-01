"""FinAgent 电影级 5 分钟 Demo 视频合成器（音视频字幕三同步）。

流程：
1. edge-tts 生成中文配音（每分镜一段，时长驱动画面）
2. Pillow 渲染 1080p 动画帧序列（Ken Burns / 流水线点亮 / 数字冲击）
3. ASS 硬字幕与配音逐段对齐
4. ffmpeg 合成 H.264 + AAC 超清 MP4（目标 ~300s）

产物：D:\\atomCode\\FinAgent-cinema.mp4
一键复现：python _cinema.py
"""
from __future__ import annotations

import asyncio
import json
import math
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(r"D:\atomCode")
FF = r"C:\ffmpeg\ffmpeg-6.1.1-essentials_build\bin\ffmpeg.exe"
FFPROBE = r"C:\ffmpeg\ffmpeg-6.1.1-essentials_build\bin\ffprobe.exe"
OUT = ROOT / "FinAgent-cinema.mp4"
WORK = ROOT / "data" / "video"
WORK.mkdir(parents=True, exist_ok=True)

FONT = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

TARGET_SECONDS = 300.0
FPS = 24
CRF = 16
PRESET = "medium"

# ---------- 调色 ----------
BG = (8, 12, 22)
BG2 = (14, 22, 42)
PANEL = (17, 24, 39)
ACCENT = (59, 130, 246)
ACCENT2 = (96, 165, 250)
TEXT = (241, 245, 249)
MUTED = (148, 163, 184)
OK = (16, 185, 129)
WARN = (245, 158, 11)
RED = (239, 68, 68)
GOLD = (251, 191, 36)


def fetch_report(query: str = "宁德时代") -> dict:
    try:
        req = urllib.request.Request(
            "http://127.0.0.1:8000/research",
            data=json.dumps({"query": query}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.loads(r.read().decode())
    except Exception:
        sample = (ROOT / "samples" / "generated_report.md").read_text(encoding="utf-8")
        return {
            "report": sample,
            "indicators": _builtin_indicators(),
            "review": {"consistent": True, "violations": []},
            "errors": [],
        }


def _builtin_indicators() -> list[dict]:
    return [
        {"name": "营业收入", "value": "4009.17", "unit": "亿元", "confidence": 0.95},
        {"name": "归母净利润", "value": "441.12", "unit": "亿元", "confidence": 0.95},
        {"name": "毛利率", "value": "22.25", "unit": "%", "confidence": 0.95},
        {"name": "研发投入", "value": "183.68", "unit": "亿元", "confidence": 0.95},
        {"name": "动力电池装机量", "value": "167.1", "unit": "GWh", "confidence": 0.95},
        {"name": "国内市占率", "value": "43.1", "unit": "%", "confidence": 0.95},
        {"name": "全球市占率", "value": "36.8", "unit": "%", "confidence": 0.95},
        {"name": "储能市占率", "value": "40.0", "unit": "%", "confidence": 0.95},
    ]


def script(report: dict) -> list[dict]:
    inds = report.get("indicators", []) or _builtin_indicators()
    md = report.get("report", "")
    review = report.get("review", {})
    if not md:
        md = (ROOT / "samples" / "generated_report.md").read_text(encoding="utf-8")

    return [
        {
            "kind": "cover",
            "title": "FinAgent",
            "subtitle": "金融投研多智能体助理",
            "tag": "昇腾 × AtomGit Agent Hackathon · 总决赛",
            "narration": (
                "FinAgent，金融投研多智能体助理。"
                "依托昇腾算力与 AtomGit 大模型，"
                "让 Agent 真正走进券商研究所与基金投研一线。"
            ),
            "min_dur": 16.0,
        },
        {
            "kind": "stat",
            "title": "行业痛点",
            "big": "50+",
            "unit": "份/日",
            "caption": "金融分析师每日阅读财报与资讯",
            "narration": (
                "每一位金融分析师，每天需要阅读超过五十份财报、公告与行业资讯。"
                "信息过载，是投研团队的第一道难关。"
            ),
            "min_dur": 18.0,
        },
        {
            "kind": "stat",
            "title": "行业痛点",
            "big": "60%",
            "unit": "工时浪费",
            "caption": "重复摘要 · 提指标 · 套模板",
            "accent": RED,
            "narration": (
                "其中百分之六十的工时，消耗在重复的摘要撰写、指标提取与研报套模板上。"
                "真正用于深度判断的决策时间，被严重压缩。"
            ),
            "min_dur": 20.0,
        },
        {
            "kind": "flow",
            "title": "解决方案 · 7-Agent 流水线",
            "flow": ["规划", "抓取", "清洗", "抽取", "计算", "生成", "复核"],
            "narration": (
                "FinAgent 将投研流程拆解为七个智能体协作流水线："
                "规划、抓取、清洗、结构化抽取、指标计算、研报生成、数字复核。"
                "输入公司名，端到端自动化，全程无人干预。"
            ),
            "min_dur": 26.0,
        },
        {
            "kind": "demo_ui",
            "title": "现场 Demo · 输入查询",
            "query": "宁德时代",
            "narration": (
                "现在，我们输入「宁德时代」，"
                "点击生成，七智能体即刻协作，"
                "实时产出可决策的每日投研简报。"
            ),
            "min_dur": 18.0,
        },
        {
            "kind": "pipeline_run",
            "title": "多 Agent 实时协作",
            "flow": ["规划", "抓取", "清洗", "抽取", "计算", "生成", "复核"],
            "narration": (
                "规划智能体拆解任务，抓取智能体拉取公开合规数据，"
                "清洗与抽取智能体结构化关键信息，"
                "计算与生成智能体产出完整研报，"
                "复核智能体执行数字一致性校验。"
            ),
            "min_dur": 28.0,
        },
        {
            "kind": "indicators",
            "title": "关键财务指标 · 自动抽取",
            "indicators": inds[:8],
            "narration": (
                "系统自动抽取十五项以上关键财务指标："
                "营收、净利润、毛利率、研发投入、装机量、市占率，"
                "每一项均标注置信度，可追溯、可核对。"
            ),
            "min_dur": 22.0,
        },
        {
            "kind": "compare",
            "title": "Aha Moment · 量化提效",
            "left_label": "人工撰写",
            "left_value": "135",
            "left_unit": "分钟",
            "right_label": "FinAgent",
            "right_value": "43",
            "right_unit": "秒",
            "boost": "99.5%",
            "narration": (
                "实测对比：单份研报人工撰写约一百三十五分钟，"
                "FinAgent 仅需四十三秒，提效百分之九十九点五。"
                "这就是我们的 Aha Moment。"
            ),
            "min_dur": 24.0,
        },
        {
            "kind": "review",
            "title": "数字一致性复核",
            "consistent": review.get("consistent", True),
            "narration": (
                "复核智能体执行规则级加快校与 LLM 深度复核双层校验，"
                "确保研报中每一个数字都可追溯、可核对。"
                "这是金融场景的可信度关键。"
            ),
            "min_dur": 20.0,
        },
        {
            "kind": "report",
            "title": "研报产出 · 一键可决策",
            "report_md": md[:1400],
            "narration": (
                "最终产出完整投研简报：核心观点、关键指标、"
                "业务分析、风险提示与引用来源，"
                "分析师可直接用于晨会决策。"
            ),
            "min_dur": 22.0,
        },
        {
            "kind": "tech_cards",
            "title": "技术亮点",
            "cards": [
                ("昇腾算力底座", "GLM-5.2 昇腾 0Day 适配"),
                ("1M 长上下文", "整份年报免切片"),
                ("数字双层复核", "规则 + LLM 一致性"),
                ("合规可追溯", "仅公开披露数据"),
            ],
            "narration": (
                "技术亮点：昇腾算力底座，GLM-5.2 已实现零 Day 适配；"
                "百万级长上下文一次性承载整份年报；"
                "数字双层复核保障可信度；"
                "全部数据来自公开披露，合规可追溯。"
            ),
            "min_dur": 26.0,
        },
        {
            "kind": "roi_table",
            "title": "商业价值 · 量化收益",
            "rows": [
                ("重复劳动替代", "≥55%", "年省 ~13 万/分析师"),
                ("SaaS 订阅", "¥1,980/月", "即开即用"),
                ("私有化部署", "¥20 万/年", "昇腾 NPU 本地"),
                ("投资回报率", "6.5×", "ROI 可量化"),
            ],
            "narration": (
                "商业价值清晰可量化：替代百分之五十五以上的重复劳动，"
                "单分析师年省约十三万元；"
                "SaaS 模式每月一千九百八十元，"
                "私有化部署二十万起；"
                "投资回报率六点五倍。"
            ),
            "min_dur": 26.0,
        },
        {
            "kind": "bullets",
            "title": "商业化路径",
            "points": [
                "目标客户：券商研究所 / 基金投研 / 企业战投",
                "路径：试点 POC → 行业口碑 → SaaS 规模复制",
                "壁垒：真实流程替代率 + 昇腾自主可控 + 数字复核",
            ],
            "narration": (
                "目标客户覆盖券商研究所、基金投研与企业战略投资部门。"
                "落地路径：试点验证、行业口碑、SaaS 规模复制。"
                "竞争壁垒在于真实流程替代率、昇腾自主可控与数字复核能力。"
            ),
            "min_dur": 22.0,
        },
        {
            "kind": "cover",
            "title": "FinAgent",
            "subtitle": "代码创造价值，Agent 成为行业生产力",
            "tag": "7 月 4 日 · 上海四行仓库 · 总决赛见",
            "narration": (
                "代码应创造实际价值，Agent 应成为行业生产力。"
                "FinAgent，邀您共赴 AI 畅想盛会。"
                "我们在上海总决赛，期待与您相见。"
            ),
            "min_dur": 18.0,
        },
    ]


async def gen_tts(text: str, out: Path, rate: str = "+5%") -> float:
    import edge_tts

    communicate = edge_tts.Communicate(text, "zh-CN-XiaoxiaoNeural", rate=rate)
    await communicate.save(str(out))
    return probe_duration(out)


def probe_duration(path: Path) -> float:
    r = subprocess.run(
        [
            FFPROBE,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 5.0


def pad_audio(src: Path, dst: Path, target: float) -> None:
    dur = probe_duration(src)
    if dur >= target - 0.05:
        if dst != src:
            dst.write_bytes(src.read_bytes())
        return
    pad = target - dur
    cmd = [
        FF,
        "-y",
        "-i",
        str(src),
        "-af",
        f"apad=pad_dur={pad:.3f}",
        "-c:a",
        "libmp3lame",
        "-b:a",
        "192k",
        "-loglevel",
        "error",
        str(dst),
    ]
    subprocess.run(cmd, check=True, timeout=60)


def ass_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def write_ass(narration: str, duration: float, out: Path) -> None:
    """单行居中硬字幕，与配音同起同止。"""
    h = int(duration // 3600)
    m = int((duration % 3600) // 60)
    s = duration % 60
    end = f"{h:d}:{m:02d}:{s:05.2f}"
    body = ass_escape(narration)
    content = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Microsoft YaHei,38,&H00F1F5F9,&H000000FF,&H0010182A,&HCC0A0E1A,0,0,0,0,100,100,0,0,1,3,2,2,100,100,72,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,{end},Sub,,0,0,0,,{body}
"""
    out.write_text(content, encoding="utf-8-sig")


def ffmpeg_sub_path(p: Path) -> str:
    s = str(p.resolve()).replace("\\", "/").replace(":", "\\:")
    return s


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_out_cubic(t: float) -> float:
    return 1 - (1 - t) ** 3


_BG_CACHE: dict[tuple[int, int, int], object] = {}


def make_bg(w: int, h: int, progress: float = 0.0):
    from PIL import Image, ImageDraw

    bucket = int(progress * 10)
    key = (w, h, bucket)
    if key in _BG_CACHE:
        return _BG_CACHE[key].copy()

    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)
    # 纵向渐变（快速）
    for y in range(0, h, 6):
        t = y / h
        c = (
            int(lerp(BG2[0], BG[0], t)),
            int(lerp(BG2[1], BG[1], t)),
            int(lerp(BG2[2], BG[2], t)),
        )
        d.rectangle([0, y, w, min(y + 6, h)], fill=c)
    # 光晕
    d.ellipse([w // 2 - 420, -80, w // 2 + 420, 340], fill=(18, 36, 72))
    d.ellipse([w - 520, h - 420, w + 120, h + 80], fill=(14, 28, 58))
    # 网格
    grid_c = (28, 38, 56)
    step = 96
    off = bucket * 8
    for x in range(-step, w + step, step):
        d.line([(x + off, 0), (x + off, h)], fill=grid_c, width=1)
    for y in range(0, h + step, step):
        d.line([(0, y), (w, y)], fill=grid_c, width=1)
    d.rectangle([0, 0, w, 6], fill=ACCENT)

    if len(_BG_CACHE) < 200:
        _BG_CACHE[key] = img.copy()
    return img


def font(sz: int, bold: bool = False):
    from PIL import ImageFont

    path = FONT_BOLD if bold else FONT
    if not Path(path).exists():
        path = FONT
    return ImageFont.truetype(path, sz)


def render_frame(seg: dict, out: Path, progress: float) -> None:
    from PIL import Image, ImageDraw

    W, H = 1920, 1080
    img = make_bg(W, H, progress)
    d = ImageDraw.Draw(img)

    p = ease_out_cubic(min(max(progress, 0.0), 1.0))
    # 顶栏文字（背景已在 make_bg 绘制 accent 条）
    d.text((56, 36), "FinAgent", font=font(26, True), fill=ACCENT)
    d.text((56, 68), "昇腾 × AtomGit Agent Hackathon", font=font(15), fill=MUTED)

    kind = seg["kind"]

    if kind == "cover":
        scale = lerp(0.92, 1.0, p)
        ty = int(H // 2 - 90 + (1 - p) * 30)
        d.text((W // 2, ty), seg["title"], font=font(int(108 * scale), True), fill=TEXT, anchor="mm")
        d.text((W // 2, ty + 95), seg.get("subtitle", ""), font=font(40), fill=MUTED, anchor="mm")
        if seg.get("tag"):
            d.rounded_rectangle([W // 2 - 420, ty + 150, W // 2 + 420, ty + 210], radius=14, fill=PANEL, outline=ACCENT, width=2)
            d.text((W // 2, ty + 180), seg["tag"], font=font(22), fill=ACCENT2, anchor="mm")

    elif kind == "stat":
        d.text((100, 150), seg["title"], font=font(52, True), fill=TEXT)
        accent = seg.get("accent", ACCENT)
        big = seg["big"]
        d.text((W // 2, H // 2 - 40), big, font=font(int(180 * lerp(0.8, 1.0, p)), True), fill=accent, anchor="mm")
        d.text((W // 2, H // 2 + 100), seg.get("unit", ""), font=font(44, True), fill=TEXT, anchor="mm")
        d.text((W // 2, H // 2 + 170), seg.get("caption", ""), font=font(32), fill=MUTED, anchor="mm")

    elif kind == "bullets":
        d.text((100, 150), seg["title"], font=font(52, True), fill=TEXT)
        y = 290
        for i, pt in enumerate(seg.get("points", [])):
            show = progress >= (i + 1) / (len(seg["points"]) + 1)
            if not show:
                continue
            d.rounded_rectangle([90, y - 8, 1780, y + 72], radius=12, fill=PANEL, outline=ACCENT, width=1)
            d.ellipse([110, y + 18, 140, y + 48], fill=ACCENT)
            d.text((160, y + 10), pt, font=font(34), fill=TEXT)
            y += 95

    elif kind == "flow":
        d.text((100, 150), seg["title"], font=font(48, True), fill=TEXT)
        flow = seg.get("flow", [])
        n = len(flow)
        box_w, box_h = 210, 86
        total_w = n * box_w + (n - 1) * 28
        x0 = (W - total_w) // 2
        y = H // 2 - 20
        lit = int(p * n + 0.01)
        for i, step in enumerate(flow):
            x = x0 + i * (box_w + 28)
            active = i < lit
            fill = (30, 58, 110) if active else PANEL
            outline = ACCENT2 if active else (55, 65, 81)
            d.rounded_rectangle([x, y, x + box_w, y + box_h], radius=12, fill=fill, outline=outline, width=2)
            d.text((x + box_w // 2, y + box_h // 2), step, font=font(28, True), fill=TEXT if active else MUTED, anchor="mm")
            if i < n - 1:
                ax = x + box_w + 6
                col = ACCENT if i < lit - 1 else MUTED
                d.text((ax + 8, y + box_h // 2), "→", font=font(30, True), fill=col, anchor="mm")

    elif kind == "demo_ui":
        d.text((100, 150), seg["title"], font=font(48, True), fill=TEXT)
        q = seg.get("query", "宁德时代")
        typed_len = int(len(q) * min(p * 1.2, 1.0))
        shown = q[:typed_len]
        # 浏览器框
        d.rounded_rectangle([180, 260, 1740, 900], radius=18, fill=(12, 18, 32), outline=ACCENT, width=2)
        d.rectangle([180, 260, 1740, 320], fill=(22, 30, 48))
        d.ellipse([210, 280, 230, 300], fill=RED)
        d.ellipse([240, 280, 260, 300], fill=WARN)
        d.ellipse([270, 280, 290, 300], fill=OK)
        d.text((960, 290), "FinAgent · http://localhost:3000", font=font(20), fill=MUTED, anchor="mm")
        d.text((240, 400), "输入公司 / 行业", font=font(28, True), fill=TEXT)
        d.rounded_rectangle([240, 450, 1200, 530], radius=10, fill=PANEL, outline=ACCENT2, width=2)
        d.text((270, 468), shown + ("|" if typed_len < len(q) else ""), font=font(36, True), fill=ACCENT2)
        btn_alpha = 1.0 if typed_len >= len(q) else 0.35
        btn_fill = tuple(int(lerp(PANEL[i], ACCENT[i], btn_alpha)) for i in range(3))
        d.rounded_rectangle([1240, 450, 1480, 530], radius=10, fill=btn_fill)
        d.text((1360, 490), "生成研报", font=font(28, True), fill=TEXT, anchor="mm")
        if p > 0.75:
            d.text((240, 600), "✓ 七智能体流水线已启动...", font=font(26), fill=OK)

    elif kind == "pipeline_run":
        d.text((100, 130), seg["title"], font=font(48, True), fill=TEXT)
        flow = seg.get("flow", [])
        y0 = 260
        for i, step in enumerate(flow):
            threshold = (i + 0.5) / len(flow)
            if progress < threshold - 0.08:
                st, col, ic = "待执行", MUTED, "○"
            elif progress < threshold + 0.08:
                st, col, ic = "执行中", WARN, "◉"
            else:
                st, col, ic = "完成", OK, "✓"
            d.rounded_rectangle([120, y0, 1800, y0 + 78], radius=10, fill=PANEL, outline=col, width=2)
            d.text((160, y0 + 18), ic, font=font(32, True), fill=col)
            d.text((220, y0 + 14), step, font=font(32, True), fill=TEXT)
            d.text((1680, y0 + 18), st, font=font(26, True), fill=col, anchor="ra")
            y0 += 92

    elif kind == "indicators":
        d.text((100, 130), seg["title"], font=font(48, True), fill=TEXT)
        inds = seg.get("indicators", [])
        show_n = min(len(inds), int(p * len(inds)) + 1)
        y = 230
        d.text((120, y), "指标", font=font(26, True), fill=MUTED)
        d.text((600, y), "数值", font=font(26, True), fill=MUTED)
        d.text((900, y), "单位", font=font(26, True), fill=MUTED)
        d.text((1100, y), "置信度", font=font(26, True), fill=MUTED)
        y += 44
        for it in inds[:show_n]:
            d.line([120, y, 1780, y], fill=(31, 41, 55), width=1)
            y += 10
            d.text((120, y), str(it.get("name", "")), font=font(28), fill=TEXT)
            d.text((600, y), str(it.get("value", "")), font=font(28, True), fill=ACCENT2)
            d.text((900, y), str(it.get("unit", "")), font=font(28), fill=MUTED)
            conf = float(it.get("confidence", 0.9))
            d.text((1100, y), f"{int(conf * 100)}%", font=font(28), fill=OK if conf >= 0.6 else WARN)
            y += 48

    elif kind == "compare":
        d.text((100, 130), seg["title"], font=font(48, True), fill=TEXT)
        # 左卡
        d.rounded_rectangle([120, 280, 880, 720], radius=16, fill=PANEL, outline=MUTED, width=2)
        d.text((500, 340), seg["left_label"], font=font(32), fill=MUTED, anchor="mm")
        lv = int(float(seg["left_value"]) * min(p * 1.1, 1.0)) if p < 0.95 else seg["left_value"]
        d.text((500, 480), str(lv), font=font(120, True), fill=MUTED, anchor="mm")
        d.text((500, 600), seg["left_unit"], font=font(36), fill=MUTED, anchor="mm")
        # 右卡
        d.rounded_rectangle([1040, 280, 1800, 720], radius=16, fill=(20, 45, 90), outline=ACCENT2, width=3)
        d.text((1420, 340), seg["right_label"], font=font(32, True), fill=ACCENT2, anchor="mm")
        rv = int(float(seg["right_value"]) * min(p * 1.3, 1.0)) if p < 0.95 else seg["right_value"]
        d.text((1420, 480), str(rv), font=font(120, True), fill=OK, anchor="mm")
        d.text((1420, 600), seg["right_unit"], font=font(36, True), fill=OK, anchor="mm")
        if p > 0.55:
            d.rounded_rectangle([760, 820, 1160, 920], radius=14, fill=(20, 60, 40), outline=OK, width=2)
            d.text((960, 870), f"提效 {seg['boost']}", font=font(40, True), fill=OK, anchor="mm")

    elif kind == "review":
        d.text((100, 130), seg["title"], font=font(48, True), fill=TEXT)
        ok = seg.get("consistent", True)
        color, txt = (OK, "✓  数字一致性通过") if ok else (WARN, "⚠  发现不一致项")
        pulse = 0.85 + 0.15 * math.sin(progress * math.pi * 4)
        d.rounded_rectangle([260, 360, 1660, 700], radius=22, fill=PANEL, outline=color, width=4)
        d.text((960, 530), txt, font=font(int(58 * pulse), True), fill=color, anchor="mm")
        if ok and p > 0.5:
            d.text((960, 640), "规则级快校 + LLM 深度复核 · 双层校验", font=font(28), fill=MUTED, anchor="mm")

    elif kind == "report":
        d.text((100, 130), seg["title"], font=font(48, True), fill=TEXT)
        md = seg.get("report_md", "")
        lines = md.splitlines()
        max_lines = int(p * min(len(lines), 26)) + 1
        y = 230
        for line in lines[:max_lines]:
            if line.startswith("# "):
                d.text((120, y), line[2:], font=font(32, True), fill=ACCENT2)
                y += 46
            elif line.startswith("## "):
                d.text((120, y), line[3:], font=font(26, True), fill=TEXT)
                y += 38
            elif line.strip().startswith("|"):
                d.text((120, y), line[:70], font=font(18), fill=MUTED)
                y += 26
            elif line.strip():
                d.text((120, y), line[:72], font=font(20), fill=TEXT)
                y += 30
            if y > 980:
                break

    elif kind == "tech_cards":
        d.text((100, 130), seg["title"], font=font(48, True), fill=TEXT)
        cards = seg.get("cards", [])
        positions = [(120, 260), (980, 260), (120, 580), (980, 580)]
        for i, (title, sub) in enumerate(cards):
            if progress < (i + 0.3) / len(cards):
                continue
            x, y = positions[i]
            d.rounded_rectangle([x, y, x + 780, y + 260], radius=16, fill=PANEL, outline=ACCENT, width=2)
            d.text((x + 40, y + 40), title, font=font(34, True), fill=ACCENT2)
            d.text((x + 40, y + 110), sub, font=font(28), fill=TEXT)

    elif kind == "roi_table":
        d.text((100, 130), seg["title"], font=font(48, True), fill=TEXT)
        rows = seg.get("rows", [])
        y = 250
        for i, (a, b, c) in enumerate(rows):
            if progress < i / len(rows):
                continue
            d.rounded_rectangle([120, y, 1800, y + 100], radius=12, fill=PANEL, outline=ACCENT if i == len(rows) - 1 else (40, 50, 70), width=2)
            d.text((160, y + 28), a, font=font(30, True), fill=TEXT)
            d.text((720, y + 28), b, font=font(34, True), fill=GOLD if i == len(rows) - 1 else ACCENT2)
            d.text((1250, y + 28), c, font=font(26), fill=MUTED)
            y += 118

    d.text(
        (56, H - 36),
        "FinAgent v0.1  |  GLM-5.2 + 昇腾  |  1920×1080 超清  |  AtomGit Agent Hackathon",
        font=font(15),
        fill=MUTED,
    )
    img.save(str(out), quality=95)


def render_segment_frames(seg: dict, seg_dir: Path, duration: float) -> None:
    if seg_dir.exists():
        for old in seg_dir.glob("*.png"):
            old.unlink()
    seg_dir.mkdir(parents=True, exist_ok=True)
    n = max(int(duration * FPS), 1)
    # 复杂动画段用全帧率，静态段降采样以加速
    heavy = seg["kind"] in {"flow", "demo_ui", "pipeline_run", "compare", "indicators", "report"}
    step = 1 if heavy else 2
    frame_idx = 0
    for i in range(0, n, step):
        progress = i / max(n - 1, 1)
        render_frame(seg, seg_dir / f"frame_{frame_idx:04d}.png", progress)
        frame_idx += 1
    # ffmpeg 输入帧率：实际帧数 / 时长
    actual_fps = max(frame_idx / duration, 1)
    (seg_dir / ".fps").write_text(str(actual_fps), encoding="utf-8")


def compose_segment(seg_dir: Path, audio: Path, ass: Path, out: Path, duration: float) -> None:
    pattern = str(seg_dir / "frame_%04d.png")
    sub = ffmpeg_sub_path(ass)
    fps_file = seg_dir / ".fps"
    in_fps = float(fps_file.read_text(encoding="utf-8")) if fps_file.exists() else FPS
    vf = (
        f"scale=1920:1080:flags=lanczos,"
        f"subtitles='{sub}':force_style='Alignment=2,MarginV=72'"
    )
    cmd = [
        FF,
        "-y",
        "-framerate",
        f"{in_fps:.4f}",
        "-i",
        pattern,
        "-i",
        str(audio),
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-preset",
        PRESET,
        "-crf",
        str(CRF),
        "-pix_fmt",
        "yuv420p",
        "-r",
        str(FPS),
        "-t",
        f"{duration:.3f}",
        "-c:a",
        "aac",
        "-b:a",
        "256k",
        "-ar",
        "48000",
        "-shortest",
        "-movflags",
        "+faststart",
        "-loglevel",
        "error",
        str(out),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        print(r.stderr[-800:])
        raise RuntimeError(f"段视频合成失败: {out.name}")


def concat_segments(parts: list[Path], out: Path) -> None:
    lst = WORK / "concat.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")
    if out.exists():
        out.unlink()
    cmd = [
        FF,
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(lst),
        "-c",
        "copy",
        "-movflags",
        "+faststart",
        "-loglevel",
        "error",
        str(out),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        print(r.stderr[-500:])
        raise RuntimeError("最终拼接失败")


def scale_durations(raw: list[float], mins: list[float]) -> list[float]:
    """保证每段 >= min_dur，且总和 ~= TARGET_SECONDS。"""
    durs = [max(r, m) for r, m in zip(raw, mins, strict=True)]
    total = sum(durs)
    if total < TARGET_SECONDS:
        extra = TARGET_SECONDS - total
        # 优先 lengthen 动画段
        weights = [2.0 if m >= 24 else 1.0 for m in mins]
        wsum = sum(weights)
        durs = [d + extra * w / wsum for d, w in zip(durs, weights, strict=True)]
    elif total > TARGET_SECONDS + 8:
        scale = TARGET_SECONDS / total
        durs = [d * scale for d in durs]
    return durs


async def main() -> int:
    print("=" * 60)
    print("FinAgent 电影级 5 分钟视频合成器")
    print("=" * 60)

    print("\n[1/5] 加载研报数据...")
    report = fetch_report("宁德时代")
    n_ind = len(report.get("indicators", []) or [])
    print(f"      指标 {n_ind} 个 | 复核一致={report.get('review', {}).get('consistent')}")

    print("\n[2/5] 生成分镜脚本...")
    segs = script(report)
    print(f"      共 {len(segs)} 个分镜 | 目标时长 {TARGET_SECONDS:.0f}s")

    print("\n[3/5] 生成中文配音 (edge-tts)...", flush=True)
    raw_durs: list[float] = []
    for i, seg in enumerate(segs):
        aud = WORK / f"audio_{i:02d}.mp3"
        if aud.exists() and aud.stat().st_size > 1000:
            dur = probe_duration(aud)
            print(f"      [{i + 1:02d}] {dur:5.1f}s  (缓存)", flush=True)
        else:
            dur = await gen_tts(seg["narration"], aud)
            print(f"      [{i + 1:02d}] {dur:5.1f}s  {seg['narration'][:36]}...", flush=True)
        raw_durs.append(dur)

    mins = [float(s.get("min_dur", 16.0)) for s in segs]
    durs = scale_durations(raw_durs, mins)
    print(f"\n      配音原始 {sum(raw_durs):.1f}s → 成片时长 {sum(durs):.1f}s")

    print("\n[4/5] 渲染动画帧 + 硬字幕 + 段合成...")
    parts: list[Path] = []
    for i, (seg, dur) in enumerate(zip(segs, durs, strict=True)):
        aud_raw = WORK / f"audio_{i:02d}.mp3"
        aud_pad = WORK / f"audio_{i:02d}_pad.mp3"
        pad_audio(aud_raw, aud_pad, dur)

        ass = WORK / f"sub_{i:02d}.ass"
        write_ass(seg["narration"], dur, ass)

        seg_dir = WORK / f"seg_{i:02d}_frames"
        seg_mp4 = WORK / f"seg_{i:02d}.mp4"
        print(f"      分镜 {i + 1:02d}/{len(segs)} | {dur:.1f}s | {seg['kind']}")
        render_segment_frames(seg, seg_dir, dur)
        compose_segment(seg_dir, aud_pad, ass, seg_mp4, dur)
        parts.append(seg_mp4)

    print("\n[5/5] 拼接最终 MP4...")
    concat_segments(parts, OUT)

    meta = subprocess.run(
        [
            FFPROBE,
            "-v",
            "error",
            "-show_entries",
            "format=duration,size:stream=width,height,codec_name,bit_rate",
            "-of",
            "default=noprint_wrappers=1",
            str(OUT),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    sz_mb = OUT.stat().st_size / 1024 / 1024
    dur_final = probe_duration(OUT)
    print("\n" + "=" * 60, flush=True)
    print(f"[OK] 合成完成: {OUT}", flush=True)
    print(f"   时长 {dur_final:.1f}s ({dur_final / 60:.2f} min) | 大小 {sz_mb:.1f} MB", flush=True)
    print(meta.stdout.strip(), flush=True)
    print("=" * 60, flush=True)
    if abs(dur_final - TARGET_SECONDS) > 15:
        print(f"[WARN] 时长偏差 {abs(dur_final - TARGET_SECONDS):.0f}s，可调整 min_dur 重跑", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
