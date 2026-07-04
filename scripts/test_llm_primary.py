#!/usr/bin/env python3
"""测试当前 .env 中的 primary LLM 连通性（不打印 API Key）。"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from finagent.config import get_settings
from finagent.llm import LLMClient


async def main() -> int:
    get_settings.cache_clear()
    s = get_settings()
    print(f"primary: {s.llm_model} @ {s.llm_base_url}")
    llm = LLMClient(s)
    try:
        text = await llm.chat(
            [{"role": "user", "content": "用一句话介绍宁德时代，不超过30字。"}],
            max_tokens=60,
            temperature=0.2,
        )
        print("OK:", text.strip()[:120])
        print(f"tokens used: {llm.usage.total}")
        return 0
    except Exception as e:
        print("FAIL:", type(e).__name__, str(e)[:200])
        return 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
