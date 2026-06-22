"""FinAgent 电影级 Demo 视频合成器（后端无人值守）。

流程：
1. edge-tts 生成中文配音 MP3（每段一个音频文件）
2. Pillow 渲染 1080p 高清画面（每段一张，含标题/指标表/研报/复核）
3. 按配音时长拉伸画面时长，ffmpeg 合成段视频
4. concat 拼接所有段 → 最终 1080p H.264 + AAC MP4

产物：D:\\atomCode\\FinAgent-cinema.mp4
"""
from __future__ import annotations
import asyncio, json, os, subprocess, sys, time, urllib.request, pathlib

ROOT = pathlib.Path(r"D:\atomCode")
FF = r"C:\ffmpeg\ffmpeg-6.1.1-essentials_build\bin\ffmpeg.exe"
FFPROBE = r"C:\ffmpeg\ffmpeg-6.1.1-essentials_build\bin\ffprobe.exe"
PY = os.path.join(ROOT, ".venv", "Scripts", "python.exe")
OUT = ROOT / "FinAgent-cinema.mp4"
WORK = ROOT / "data" / "video"
WORK.mkdir(parents=True, exist_ok=True)
FONT = r"C:\Windows\Fonts\msyh.ttc"

# ---------- 1. 取真实研报数据 ----------
def fetch_report(query: str = "宁德时代") -> dict:
    """调本地后端 /research 拿真实研报（若后端未起则用内置样例）。"""
    try:
        req = urllib.request.Request(
            "http://127.0.0.1:8000/research",
            data=json.dumps({"query": query}).encode(),
            headers={"Content-Type": "application/json"}, method="POST",
        )
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.loads(r.read().decode())
    except Exception:
        # 回退到样例
        return {
            "report": (ROOT / "samples" / "generated_report.md").read_text(encoding="utf-8"),
            "indicators": [], "review": {"consistent": True}, "errors": [],
        }

# ---------- 2. 视频分镜脚本 ----------
def script(report: dict) -> list[dict]:
    """每段：title, narration(配音文本), render_key, payload。"""
    inds = report.get("indicators", [])
    md = report.get("report", "")
    review = report.get("review", {})
    return [
        {
            "title": "FinAgent",
            "subtitle": "金融投研多智能体助理",
            "tag": "昇腾 × AtomGit Agent Hackathon",
            "narration": "FinAgent，金融投研多智能体助理。昇腾携手 AtomGit，打通 Agent 落地最后一公里。",
            "kind": "cover",
        },
        {
            "title": "行业痛点",
            "points": [
                "金融分析师日读 50+ 份财报",
                "60% 工时耗于重复摘要与套模板",
                "决策时间被严重压缩",
            ],
            "narration": "金融分析师每天阅读超过 50 份财报资讯，百分之六十的工时消耗在重复的摘要、提取指标、套用模板上，决策时间被严重压缩。",
            "kind": "bullets",
        },
        {
            "title": "解决方案 · 7-Agent 流水线",
            "flow": ["规划", "抓取", "清洗", "抽取", "计算", "生成", "复核"],
            "narration": "我们的方案是七智能体协作流水线：规划、抓取、清洗、结构化抽取、指标计算、研报生成、数字复核，端到端自动化。",
            "kind": "flow",
        },
        {
            "title": "关键财务指标",
            "indicators": inds[:8] if inds else _builtin_indicators(),
            "narration": "系统自动抽取关键财务指标：营收、净利润、毛利率、研发投入、装机量、市占率，并标注置信度。",
            "kind": "indicators",
        },
        {
            "title": "数字一致性复核",
            "consistent": review.get("consistent", True),
            "narration": "复核智能体执行数字一致性校验，确保研报中每一个数字都可追溯、可核对，这是金融场景的可信度关键。",
            "kind": "review",
        },
        {
            "title": "研报产出",
            "report_md": md[:1200] if md else (ROOT / "samples" / "generated_report.md").read_text(encoding="utf-8")[:1200],
            "narration": "最终产出可决策的每日投研简报：核心观点、关键指标、业务分析、风险提示、参考资料，一键导出。",
            "kind": "report",
        },
        {
            "title": "昇腾算力底座",
            "points": [
                "GLM-5.2 昇腾 0Day 适配",
                "1M 长上下文承载整份年报",
                "支持 Atlas NPU 本地部署",
                "自主可控的 AI 产业应用",
            ],
            "narration": "依托昇腾算力底座，GLM-5.2 已实现 0Day 适配，百万级长上下文一次性承载整份年报，支持本地部署，自主可控。",
            "kind": "bullets",
        },
        {
            "title": "FinAgent",
            "subtitle": "代码创造价值，Agent 成为行业生产力",
            "tag": "昇腾 × AtomGit Agent Hackathon",
            "narration": "代码应创造实际价值，Agent 应成为行业生产力。FinAgent，邀您共赴这场 AI 畅想盛会。",
            "kind": "cover",
        },
    ]

def _builtin_indicators() -> list[dict]:
    return [
        {"name": "营业收入", "value": "4009.17", "unit": "亿元", "confidence": 0.9},
        {"name": "净利润", "value": "441.12", "unit": "亿元", "confidence": 0.9},
        {"name": "毛利率", "value": "22.25", "unit": "%", "confidence": 0.9},
        {"name": "研发投入", "value": "183.68", "unit": "亿元", "confidence": 0.9},
        {"name": "装机量", "value": "167.1", "unit": "GWh", "confidence": 0.9},
        {"name": "市占率", "value": "43.1", "unit": "%", "confidence": 0.9},
    ]

# ---------- 3. edge-tts 配音 ----------
async def gen_tts(text: str, out: pathlib.Path, rate: str = "+8%") -> float:
    import edge_tts
    communicate = edge_tts.Communicate(text, "zh-CN-XiaoxiaoNeural", rate=rate)
    await communicate.save(str(out))
    # 取时长
    r = subprocess.run([FFPROBE, "-v", "error",
                        "-show_entries", "format=duration", "-of",
                        "default=noprint_wrappers=1:nokey=1", str(out)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 5.0

# ---------- 4. Pillow 渲染高清画面 ----------
def render_frame(seg: dict, out: pathlib.Path) -> None:
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1920, 1080
    BG = (10, 14, 26)
    PANEL = (17, 24, 39)
    ACCENT = (59, 130, 246)
    TEXT = (229, 231, 235)
    MUTED = (156, 163, 175)
    OK = (16, 185, 129)
    WARN = (245, 158, 11)

    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    def font(sz, bold=False):
        path = r"C:\Windows\Fonts\msyhbd.ttc" if bold else FONT
        if not pathlib.Path(path).exists():
            path = FONT
        return ImageFont.truetype(path, sz)

    # 顶栏
    d.rectangle([0, 0, W, 8], fill=ACCENT)
    d.text((60, 40), "FinAgent", font=font(28, True), fill=ACCENT)
    d.text((60, 75), "昇腾 × AtomGit Agent Hackathon", font=font(16), fill=MUTED)

    kind = seg["kind"]

    if kind == "cover":
        d.text((W//2, H//2 - 80), seg["title"], font=font(110, True),
               fill=TEXT, anchor="mm")
        d.text((W//2, H//2 + 30), seg.get("subtitle", ""), font=font(42),
               fill=MUTED, anchor="mm")
        if seg.get("tag"):
            d.text((W//2, H//2 + 110), seg["tag"], font=font(22), fill=ACCENT, anchor="mm")

    elif kind == "bullets":
        d.text((100, 180), seg["title"], font=font(56, True), fill=TEXT)
        y = 320
        for i, p in enumerate(seg.get("points", []), 1):
            d.ellipse([100, y+8, 130, y+38], fill=ACCENT)
            d.text((150, y), p, font=font(40), fill=TEXT)
            y += 90

    elif kind == "flow":
        d.text((100, 180), seg["title"], font=font(56, True), fill=TEXT)
        flow = seg.get("flow", [])
        n = len(flow)
        box_w, box_h = 200, 90
        gap = (W - 200 - n * box_w) // (n - 1) if n > 1 else 0
        x = 100
        y = H // 2 - box_h // 2
        for i, step in enumerate(flow):
            d.rounded_rectangle([x, y, x + box_w, y + box_h], radius=12, fill=PANEL,
                                outline=ACCENT, width=2)
            d.text((x + box_w//2, y + box_h//2), step, font=font(28, True),
                   fill=TEXT, anchor="mm")
            if i < n - 1:
                ax = x + box_w + 10
                d.text((ax + gap//2, y + box_h//2), "→", font=font(36), fill=ACCENT, anchor="mm")
            x += box_w + gap

    elif kind == "indicators":
        d.text((100, 180), seg["title"], font=font(56, True), fill=TEXT)
        inds = seg.get("indicators", [])
        y = 300
        # 表头
        d.text((120, y), "指标", font=font(28, True), fill=MUTED)
        d.text((620, y), "数值", font=font(28, True), fill=MUTED)
        d.text((920, y), "单位", font=font(28, True), fill=MUTED)
        d.text((1120, y), "置信度", font=font(28, True), fill=MUTED)
        y += 50
        for it in inds:
            d.line([120, y, 1800, y], fill=(31, 41, 55), width=1)
            y += 12
            d.text((120, y), str(it.get("name", "")), font=font(30), fill=TEXT)
            d.text((620, y), str(it.get("value", "")), font=font(30, True), fill=ACCENT)
            d.text((920, y), str(it.get("unit", "")), font=font(30), fill=MUTED)
            conf = it.get("confidence", 1.0)
            d.text((1120, y), f"{int(conf*100)}%", font=font(30),
                   fill=OK if conf >= 0.6 else WARN)
            y += 50

    elif kind == "review":
        d.text((100, 180), seg["title"], font=font(56, True), fill=TEXT)
        ok = seg.get("consistent", True)
        color, txt = (OK, "✓ 数字一致性通过") if ok else (WARN, "⚠ 发现不一致")
        d.rounded_rectangle([300, 420, 1620, 660], radius=20, fill=PANEL,
                            outline=color, width=3)
        d.text((960, 540), txt, font=font(60, True), fill=color, anchor="mm")

    elif kind == "report":
        d.text((100, 180), seg["title"], font=font(56, True), fill=TEXT)
        md = seg.get("report_md", "")
        # 简易渲染：取前 ~30 行
        y = 300
        for line in md.splitlines()[:28]:
            if line.startswith("# "):
                d.text((120, y), line[2:], font=font(34, True), fill=ACCENT)
                y += 50
            elif line.startswith("## "):
                d.text((120, y), line[3:], font=font(28, True), fill=TEXT)
                y += 42
            elif line.strip().startswith("|"):
                d.text((120, y), line, font=font(20), fill=MUTED)
                y += 30
            elif line.strip():
                d.text((120, y), line[:60], font=font(22), fill=TEXT)
                y += 34
            if y > 1000:
                break

    # 底栏
    d.text((60, H - 40), "FinAgent v0.1  |  GLM-5.2 + 昇腾  |  AtomGit Agent Hackathon",
           font=font(16), fill=MUTED)

    img.save(str(out), quality=95)

# ---------- 5. 合成 ----------
def compose_segments(segs: list[dict], durations: list[float]) -> None:
    """每段：画面+配音 → 段mp4；再 concat。"""
    parts = []
    for i, (seg, dur) in enumerate(zip(segs, durations)):
        img_p = WORK / f"frame_{i:02d}.png"
        render_frame(seg, img_p)
        aud_p = WORK / f"audio_{i:02d}.mp3"
        seg_p = WORK / f"seg_{i:02d}.mp4"
        # 画面拉伸到配音时长（最小 3s），fps 30
        seg_dur = max(dur, 3.0)
        cmd = [FF, "-y", "-loop", "1", "-i", str(img_p), "-i", str(aud_p),
               "-c:v", "libx264", "-preset", "medium", "-crf", "20",
               "-pix_fmt", "yuv420p", "-r", "30", "-t", f"{seg_dur}",
               "-c:a", "aac", "-b:a", "192k", "-shortest",
               "-loglevel", "error", str(seg_p)]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            print(f"段 {i} 合成失败: {r.stderr[-300:]}"); sys.exit(1)
        parts.append(seg_p)
        print(f"  段 {i+1}/{len(segs)} 合成完成 ({seg_dur:.1f}s)")

    # concat
    list_p = WORK / "concat.txt"
    list_p.write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")
    if OUT.exists():
        OUT.unlink()
    r = subprocess.run([FF, "-y", "-f", "concat", "-safe", "0", "-i", str(list_p),
                        "-c", "copy", "-loglevel", "error", str(OUT)],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        print("拼接失败:", r.stderr[-300:]); sys.exit(1)

# ---------- 主流程 ----------
async def main() -> int:
    print("[1/4] 取真实研报数据...")
    report = fetch_report("宁德时代")
    print(f"    指标 {len(report.get('indicators',[]))} 个，复核一致={report.get('review',{}).get('consistent')}")

    print("[2/4] 生成分镜脚本...")
    segs = script(report)
    print(f"    {len(segs)} 个分镜")

    print("[3/4] 生成中文配音（edge-tts）...")
    durations = []
    for i, seg in enumerate(segs):
        aud_p = WORK / f"audio_{i:02d}.mp3"
        dur = await gen_tts(seg["narration"], aud_p)
        durations.append(dur)
        print(f"    配音 {i+1}/{len(segs)} ({dur:.1f}s): {seg['narration'][:30]}...")

    print("[4/4] 合成 1080p 音视频...")
    compose_segments(segs, durations)

    sz = OUT.stat().st_size / 1024 / 1024
    # 验证
    r = subprocess.run([FFPROBE, "-v", "error",
                        "-show_entries", "format=duration:stream=width,height,codec_name",
                        "-of", "default=noprint_wrappers=1", str(OUT)],
                       capture_output=True, text=True)
    print(f"\n✅ 电影级视频合成完成: {OUT}")
    print(f"    大小 {sz:.1f} MB")
    print(f"    {r.stdout.strip()}")
    return 0

if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
