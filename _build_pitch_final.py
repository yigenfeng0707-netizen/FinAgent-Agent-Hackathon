"""在修改过的 FinAgent-Pitch.pptx 末尾插入 60 秒电影级 MP4，生成最终稿。"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

ROOT = Path(r"D:\atomCode")
SRC = ROOT / "FinAgent-Pitch.pptx"
VIDEO = ROOT / "FinAgent-Finale-60s.mp4"
OUT = ROOT / "FinAgent-Pitch-Final.pptx"

TITLE_COLOR = RGBColor(0x15, 0x65, 0xC0)
FONT = "微软雅黑"


def build() -> Path:
    if not SRC.exists():
        raise SystemExit(f"找不到源 PPT: {SRC}")
    if not VIDEO.exists():
        raise SystemExit(f"请先生成视频: python _cinema_finale.py → {VIDEO}")

    prs = Presentation(str(SRC))
    content_layout = prs.slide_layouts[2]

    slide = prs.slides.add_slide(content_layout)

    title_box = slide.shapes.add_textbox(Inches(0.85), Inches(0.45), Inches(11.5), Inches(0.75))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = "FinAgent · 60 秒冠军级 Demo"
    run.font.name = FONT
    run.font.size = Pt(32)
    run.font.bold = True
    run.font.color.rgb = TITLE_COLOR

    sub = slide.shapes.add_textbox(Inches(0.85), Inches(1.05), Inches(11.5), Inches(0.45))
    sp = sub.text_frame.paragraphs[0].add_run()
    sp.text = "1920×1080 超清 · 音视频字幕三同步 · 现场全屏播放"
    sp.font.name = FONT
    sp.font.size = Pt(16)
    sp.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

    # 16:9 视频区域（几乎全宽）
    slide.shapes.add_movie(
        str(VIDEO.resolve()),
        Inches(0.55),
        Inches(1.55),
        Inches(12.2),
        Inches(6.85),
        poster_frame_image=None,
        mime_type="video/mp4",
    )

    slide.notes_slide.notes_text_frame.text = (
        "【总决赛片尾 · 60 秒电影级 Demo】\n"
        "操作：全屏播放本页嵌入视频 FinAgent-Finale-60s.mp4。\n"
        "旁白与字幕已三同步，无需额外解说。\n"
        "若现场网络不稳，可播放 U 盘同文件或根目录 FinAgent-demo.mp4。\n"
        "话术：「最后用 60 秒，带您感受 FinAgent 的真实冲击力。」"
    )

    prs.save(str(OUT))
    return OUT


if __name__ == "__main__":
    path = build()
    n = len(Presentation(str(path)).slides)
    print(f"OK: {path} ({path.stat().st_size // 1024} KB, {n} slides)")
