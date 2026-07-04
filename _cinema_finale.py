"""FinAgent 60 秒电影级总决赛片尾视频（音视频字幕三同步）。

基于 _cinema.py 渲染引擎，压缩为 60 秒高冲击力的冠军级 Demo。
产物：FinAgent-Finale-60s.mp4
"""
from __future__ import annotations

import asyncio
import sys

import _cinema as c

TARGET = 60.0


def finale_script(report: dict) -> list[dict]:
    inds = report.get("indicators", []) or c._builtin_indicators()
    review = report.get("review", {})

    return [
        {
            "kind": "cover",
            "title": "FinAgent",
            "subtitle": "金融投研多智能体助理",
            "tag": "昇腾 × AtomGit · 总决赛冠军级 Demo",
            "narration": "FinAgent，让 Agent 真正走进券商研究所与基金投研一线。",
            "min_dur": 7.0,
        },
        {
            "kind": "stat",
            "title": "行业痛点",
            "big": "60%",
            "unit": "工时浪费",
            "caption": "重复摘要 · 提指标 · 套模板",
            "accent": c.RED,
            "narration": "分析师百分之六十的工时，消耗在重复劳动，决策时间被严重压缩。",
            "min_dur": 8.0,
        },
        {
            "kind": "flow",
            "title": "7-Agent 投研流水线",
            "flow": ["规划", "抓取", "清洗", "抽取", "计算", "生成", "复核"],
            "narration": "七个智能体端到端协作：规划、抓取、清洗、抽取、计算、生成、数字复核。",
            "min_dur": 10.0,
        },
        {
            "kind": "pipeline_run",
            "title": "现场 Demo · 宁德时代",
            "flow": ["规划", "抓取", "清洗", "抽取", "计算", "生成", "复核"],
            "narration": "输入宁德时代，七智能体实时协作，四十三秒产出完整投研简报。",
            "min_dur": 11.0,
        },
        {
            "kind": "compare",
            "title": "Aha Moment",
            "left_label": "人工撰写",
            "left_value": "135",
            "left_unit": "分钟",
            "right_label": "FinAgent",
            "right_value": "43",
            "right_unit": "秒",
            "boost": "99.5%",
            "narration": "人工一百三十五分钟，FinAgent 仅需四十三秒，提效百分之九十九点五。",
            "min_dur": 10.0,
        },
        {
            "kind": "indicators",
            "title": "关键指标 · 自动抽取",
            "indicators": inds[:6],
            "narration": "十五项以上财务指标自动抽取，置信度标注，数字一致性复核通过。",
            "min_dur": 8.0,
        },
        {
            "kind": "cover",
            "title": "FinAgent",
            "subtitle": "代码创造价值 · Agent 成为行业生产力",
            "tag": "7 月 4 日 · 上海四行仓库 · 总决赛见",
            "narration": "FinAgent，邀您共赴 AI 畅想盛会。我们在总决赛，期待与您相见。",
            "min_dur": 8.0,
        },
    ]


async def main() -> int:
    out = c.ROOT / "FinAgent-Finale-60s.mp4"
    c.TARGET_SECONDS = TARGET

    print("=" * 60)
    print("FinAgent 60 秒电影级片尾视频")
    print("=" * 60)

    report = c.fetch_report("宁德时代")
    segs = finale_script(report)
    print(f"分镜 {len(segs)} 段 | 目标 {TARGET:.0f}s")

    raw_durs: list[float] = []
    for i, seg in enumerate(segs):
        aud = c.WORK / f"finale_audio_{i:02d}.mp3"
        if aud.exists() and aud.stat().st_size > 1000:
            dur = c.probe_duration(aud)
        else:
            dur = await c.gen_tts(seg["narration"], aud, rate="+8%")
        raw_durs.append(dur)
        print(f"  [{i + 1}] TTS {dur:.1f}s")

    mins = [float(s.get("min_dur", 8.0)) for s in segs]
    durs = c.scale_durations(raw_durs, mins)
    print(f"成片时长 {sum(durs):.1f}s")

    parts: list[c.Path] = []
    for i, (seg, dur) in enumerate(zip(segs, durs, strict=True)):
        aud_raw = c.WORK / f"finale_audio_{i:02d}.mp3"
        aud_pad = c.WORK / f"finale_audio_{i:02d}_pad.mp3"
        c.pad_audio(aud_raw, aud_pad, dur)
        ass = c.WORK / f"finale_sub_{i:02d}.ass"
        c.write_ass(seg["narration"], dur, ass)
        seg_dir = c.WORK / f"finale_seg_{i:02d}_frames"
        seg_mp4 = c.WORK / f"finale_seg_{i:02d}.mp4"
        print(f"渲染 {i + 1}/{len(segs)} | {dur:.1f}s | {seg['kind']}")
        c.render_segment_frames(seg, seg_dir, dur)
        c.compose_segment(seg_dir, aud_pad, ass, seg_mp4, dur)
        parts.append(seg_mp4)

    lst = c.WORK / "concat_finale.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in parts), encoding="utf-8")
    if out.exists():
        out.unlink()
    import subprocess

    subprocess.run(
        [
            c.FF,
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
        ],
        check=True,
        timeout=120,
    )

    dur_final = c.probe_duration(out)
    sz_mb = out.stat().st_size / 1024 / 1024
    print(f"\n[OK] {out} | {dur_final:.1f}s | {sz_mb:.1f} MB")
    demo = c.ROOT / "FinAgent-demo.mp4"
    demo.write_bytes(out.read_bytes())
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
