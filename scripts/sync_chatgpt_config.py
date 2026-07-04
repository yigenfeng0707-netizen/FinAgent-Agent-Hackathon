#!/usr/bin/env python3
"""从 D:\\ChatGPT配置.txt 同步 primary，保留 .env 中现有 fallback。"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(r"D:\ChatGPT配置.txt")
ENV = ROOT / ".env"


def parse_chatgpt(text: str) -> dict[str, str]:
    model = re.search(r"modelid[：:]\s*(\S+)", text, re.I)
    base = re.search(r"base_url[：:]\s*(\S+)", text, re.I)
    key = re.search(r"APIkey[：:]\s*\n(\S+)", text, re.I) or re.search(
        r"APIkey[：:]\s*(\S+)", text, re.I
    )
    if not all([model, base, key]):
        raise SystemExit(f"无法解析 {SOURCE}")
    return {
        "LLM_BASE_URL": base.group(1).strip(),
        "LLM_API_KEY": key.group(1).strip(),
        "LLM_MODEL": model.group(1).strip(),
    }


def read_env() -> dict[str, str]:
    out: dict[str, str] = {}
    if not ENV.exists():
        return out
    for line in ENV.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def write_env(values: dict[str, str]) -> None:
    lines = ENV.read_text(encoding="utf-8").splitlines() if ENV.exists() else []
    keys = set(values)
    kept = [ln for ln in lines if ln.split("=", 1)[0].strip() not in keys]
    block = ["", "# ===== primary（sync_chatgpt_config.py · D:\\ChatGPT配置.txt）====="]
    for k, v in values.items():
        block.append(f"{k}={v}")
    ENV.write_text("\n".join(kept + block) + "\n", encoding="utf-8")
    print(f"已同步 primary → {values['LLM_MODEL']} @ {values['LLM_BASE_URL']}")


def main() -> None:
    if not SOURCE.exists():
        raise SystemExit(f"未找到: {SOURCE}")
    primary = parse_chatgpt(SOURCE.read_text(encoding="utf-8"))
    # 若当前 primary 是 qwen，自动降为 fallback1（仅当 fallback1 未配置时）
    current = read_env()
    if (
        current.get("LLM_MODEL") == "qwen3.6-plus"
        and not current.get("LLM_FALLBACK1_MODEL")
    ):
        primary["LLM_FALLBACK1_BASE_URL"] = current.get("LLM_BASE_URL", "")
        primary["LLM_FALLBACK1_API_KEY"] = current.get("LLM_API_KEY", "")
        primary["LLM_FALLBACK1_MODEL"] = "qwen3.6-plus"
    write_env(primary)


if __name__ == "__main__":
    main()
