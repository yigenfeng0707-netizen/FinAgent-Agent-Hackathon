#!/usr/bin/env python3
"""从 D:\\自定义大模型配置.txt 同步 LLM 配置到项目 .env。"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(r"D:\自定义大模型配置.txt")
ENV = ROOT / ".env"

PRIMARY_MODEL = "qwen3.6-plus"  # 与 D:\大模型配置.txt 中 primary 一致


def parse_source(text: str) -> dict[str, str]:
    primary_key = re.search(r"API Key:\s*(\S+)", text)
    fb1_url = re.search(r"fallback1：\s*\nBaseurl:(\S+)", text, re.I)
    fb1_key = re.search(r"fallback1：[\s\S]*?ApiKey:\s*(\S+)", text, re.I)
    fb1_model = re.search(r"fallback1：[\s\S]*?modelid:(\S+)", text, re.I)
    fb2_url = re.search(r"fallback2：[\s\S]*?BaseUrl[：:]\s*(\S+)", text, re.I)
    fb2_key = re.search(r"fallback2：[\s\S]*?APIkey[：:]\s*(\S+)", text, re.I)
    fb2_model = re.search(r"fallback2：[\s\S]*?Modelid[：:]\s*(\S+)", text, re.I)
    if not primary_key:
        raise SystemExit(f"无法解析 primary API Key: {SOURCE}")
    return {
        "LLM_BASE_URL": "https://token-plan.cn-beijing.maas.aliyuncs.com/compatible-mode/v1",
        "LLM_API_KEY": primary_key.group(1),
        "LLM_MODEL": PRIMARY_MODEL,
        "LLM_FALLBACK1_BASE_URL": fb1_url.group(1) if fb1_url else "",
        "LLM_FALLBACK1_API_KEY": fb1_key.group(1) if fb1_key else "",
        "LLM_FALLBACK1_MODEL": fb1_model.group(1) if fb1_model else "",
        "LLM_FALLBACK2_BASE_URL": fb2_url.group(1).rstrip("：") if fb2_url else "",
        "LLM_FALLBACK2_API_KEY": fb2_key.group(1) if fb2_key else "",
        "LLM_FALLBACK2_MODEL": fb2_model.group(1) if fb2_model else "",
    }


def merge_env(values: dict[str, str]) -> None:
    lines = ENV.read_text(encoding="utf-8").splitlines() if ENV.exists() else []
    keys = set(values)
    kept = [ln for ln in lines if not ln.split("=", 1)[0] in keys]
    block = ["", "# ===== 大模型（sync_llm_config.py 自动生成）====="]
    for k, v in values.items():
        block.append(f"{k}={v}")
    ENV.write_text("\n".join(kept + block) + "\n", encoding="utf-8")
    print(f"已同步 {len(values)} 项到 {ENV}")


def main() -> None:
    if not SOURCE.exists():
        raise SystemExit(f"未找到配置文件: {SOURCE}")
    merge_env(parse_source(SOURCE.read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
