"""抓取 Agent：合规公开数据源（示例实现，可插接真实 API）。"""
from __future__ import annotations

import hashlib
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

from ..config import get_settings
from ..data.builtin_dataset import lookup as builtin_lookup
from ..llm import LLMClient
from ..logging import logger
from ..models import AgentState
from .base import BaseAgent


class FetcherAgent(BaseAgent):
    name = "fetcher"
    description = "抓取公开财报/公告/资讯"

    def __init__(self, llm: LLMClient) -> None:
        super().__init__(llm)
        self.settings = get_settings()
        self.cache: Path = self.settings.data_cache_dir
        self.cache.mkdir(parents=True, exist_ok=True)

    async def run(self, state: AgentState) -> AgentState:
        builtin = builtin_lookup(state.query)
        if builtin:
            logger.info("使用内置合规数据集：{}", state.query)
            state.raw_docs = builtin
            return state
        docs: list[dict] = []
        async with httpx.AsyncClient(
            timeout=self.settings.data_fetch_timeout,
            headers={"User-Agent": "FinAgent/0.1 (+research)"},
        ) as client:
            for scope in state.raw_docs:
                topic = scope.get("scope", state.query)
                try:
                    text = await self._fetch_topic(client, topic)
                    docs.append(
                        {
                            "scope": topic,
                            "source": "公开资讯",
                            "text": text,
                            "hash": hashlib.sha256(text.encode()).hexdigest()[:16],
                        }
                    )
                except Exception as e:
                    logger.warning("抓取 {} 失败: {}", topic, e)
        # 网络抓取失败或为空时，回退到内置合规数据集（保证 Demo 稳定可演示）
        if not docs or all(not d.get("text") or d["text"].startswith("（无公开摘要") for d in docs):
            builtin = builtin_lookup(state.query)
            if builtin:
                logger.info("回退到内置数据集，命中 {} 条", len(builtin))
                docs = builtin
        state.raw_docs = docs
        return state

    async def _fetch_topic(self, client: httpx.AsyncClient, topic: str) -> str:
        """示例：抓取公开搜索摘要。生产环境替换为持牌数据 API。

        优先用 DuckDuckGo；不通则回退百度（国内可达）。
        """
        snippets = await self._try_duckduckgo(client, topic)
        if not snippets:
            snippets = await self._try_baidu(client, topic)
        return "\n".join(snippets) if snippets else f"（无公开摘要：{topic}）"

    async def _try_duckduckgo(self, client: httpx.AsyncClient, topic: str) -> list[str]:
        try:
            resp = await client.post(
                "https://html.duckduckgo.com/html/", data={"q": f"{topic} 财报 公告"}
            )
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "lxml")
            return [r.get_text(" ", strip=True) for r in soup.select(".result__snippet")[:8]]
        except Exception:
            return []

    async def _try_baidu(self, client: httpx.AsyncClient, topic: str) -> list[str]:
        try:
            resp = await client.get(
                "https://www.baidu.com/s",
                params={"wd": f"{topic} 财报 营收 净利润", "rn": 10},
            )
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "lxml")
            # 百度搜索结果摘要常见容器
            sels = soup.select(".c-abstract, .content-right_8Zs40, [class*='abstract']")
            out: list[str] = []
            for s in sels[:8]:
                t = s.get_text(" ", strip=True)
                if t and len(t) > 10:
                    out.append(t)
            return out
        except Exception:
            return []
