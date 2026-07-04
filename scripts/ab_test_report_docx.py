"""A/B 测试：GPT-5.5 vs Qwen3.6-plus 研报质量 + Word 导出对比。"""
from __future__ import annotations

import asyncio
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
OUT = ROOT / "output" / "doc" / "ab_test"
OUT.mkdir(parents=True, exist_ok=True)


def _read_env() -> dict[str, str]:
    env: dict[str, str] = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    return env


def _indicators() -> list[dict]:
    sample = ROOT / "samples" / "generated_report.md"
    md = sample.read_text(encoding="utf-8") if sample.exists() else ""
    inds: list[dict] = []
    in_table = False
    for line in md.splitlines():
        if line.startswith("| 指标"):
            in_table = True
            continue
        if in_table and line.startswith("|"):
            if set(line.replace("|", "").replace("-", "").strip()) <= set():
                continue
            cols = [c.strip() for c in line.strip("|").split("|")]
            if len(cols) >= 5:
                try:
                    conf = float(cols[4])
                except ValueError:
                    conf = 0.95
                inds.append(
                    {
                        "name": cols[0],
                        "value": cols[1],
                        "unit": cols[2],
                        "period": cols[3],
                        "confidence": conf,
                    }
                )
        elif in_table and not line.startswith("|"):
            break
    return inds or [
        {"name": "营业收入", "value": "4009.17", "unit": "亿元", "period": "2023", "confidence": 0.95},
        {"name": "归母净利润", "value": "441.12", "unit": "亿元", "period": "2023", "confidence": 0.95},
        {"name": "毛利率", "value": "22.25", "unit": "%", "period": "2023", "confidence": 0.95},
        {"name": "研发投入", "value": "183.68", "unit": "亿元", "period": "2023", "confidence": 0.95},
        {"name": "全球市占率", "value": "36.8", "unit": "%", "period": "2023", "confidence": 0.95},
        {"name": "储能市占率", "value": "40", "unit": "%", "period": "2023", "confidence": 0.95},
    ]


async def _write_report(model_label: str, base_url: str, api_key: str, model: str) -> str:
    from openai import AsyncOpenAI

    inds = _indicators()
    ind_text = "\n".join(
        f"- {i['name']}: {i['value']} {i['unit']} ({i['period']})" for i in inds
    )
    client = AsyncOpenAI(base_url=base_url, api_key=api_key, timeout=120)
    prompt = f"""主体：宁德时代

【指标】
{ind_text}

请撰写完整中文投研简报 Markdown，含：核心观点(5条)、关键财务指标表、业务分析、风险提示(3条)、参考资料。
数字必须与指标一致。"""

    r = await client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "你是资深金融研报撰写人，输出纯 Markdown。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.3,
        max_tokens=2048,
    )
    md = r.choices[0].message.content or ""
    (OUT / f"report_{model_label}.md").write_text(md, encoding="utf-8")
    return md


def _score_report(md: str) -> dict[str, int | float]:
    return {
        "chars": len(md),
        "sections": md.count("##"),
        "risk_items": len(re.findall(r"风险", md)),
        "table_rows": max(0, md.count("\n|") - md.count("|---|")),
        "has_references": int("参考" in md or "资料" in md),
    }


async def main() -> int:
    from finagent.export.docx import build_docx, docx_stats, safe_filename

    env = _read_env()
    variants = [
        ("gpt55", env["LLM_BASE_URL"], env["LLM_API_KEY"], env["LLM_MODEL"], "GPT-5.5"),
        (
            "qwen",
            env["LLM_FALLBACK1_BASE_URL"],
            env["LLM_FALLBACK1_API_KEY"],
            env["LLM_FALLBACK1_MODEL"],
            "Qwen3.6-plus",
        ),
    ]
    inds = _indicators()
    review = {"consistent": True, "violations": []}
    results: list[dict] = []

    print("=" * 60)
    print("A/B 测试：研报撰写 + Word 图文并茂导出")
    print("=" * 60)

    for label, url, key, model, display in variants:
        print(f"\n[{display}] 生成研报...")
        try:
            md = await _write_report(label, url, key, model)
        except Exception as e:
            print(f"  FAIL: {e}")
            results.append({"model": display, "error": str(e)})
            continue
        text_score = _score_report(md)
        doc_bytes = build_docx(
            subject="宁德时代",
            task_id=f"ab_{label}",
            report_md=md,
            indicators=inds,
            review=review,
            model=display,
        )
        fname = safe_filename("宁德时代", suffix=label)
        path = OUT / fname
        path.write_bytes(doc_bytes)
        dstats = docx_stats(doc_bytes)
        row = {
            "model": display,
            "report": text_score,
            "docx": dstats,
            "docx_file": str(path),
            "md_file": str(OUT / f"report_{label}.md"),
        }
        results.append(row)
        print(f"  研报 {text_score['chars']} 字 | Word {dstats['size_bytes']/1024:.0f}KB")
        print(f"  表格 {dstats['tables']} | 图片 {dstats['images']} | 段落 {dstats['paragraphs']}")

    summary_path = OUT / "ab_summary.json"
    summary_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[OK] 结果目录: {OUT}")
    print(f"     摘要: {summary_path}")

    if len(results) == 2 and "error" not in results[0] and "error" not in results[1]:
        a, b = results[0], results[1]
        winner = a["model"] if a["docx"]["images"] >= b["docx"]["images"] else b["model"]
        if a["report"]["chars"] != b["report"]["chars"]:
            richer = a["model"] if a["report"]["chars"] > b["report"]["chars"] else b["model"]
            print(f"\n结论预览:")
            print(f"  - Word 图表丰富度: {winner}")
            print(f"  - 研报篇幅: {richer} ({a['report']['chars']} vs {b['report']['chars']} 字)")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
