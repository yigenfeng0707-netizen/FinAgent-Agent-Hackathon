"""
另类数据 Agent：多平台社交媒体数据采集与情感分析。

作为 FinAgent 流水线的第 8 个 Agent，通过 OpenCLI CLI 采集
知乎/小红书/雪球/微博等平台的公开社媒内容，进行金融情感分析
和关键词提取，为投研报告提供"另类数据"补充。

Empirical case for the paper:
  《双向赋能视角下金融投研大模型的数据治理体系》§4.5

Data for AI: 多平台另类数据采集（覆盖 3→7 维度）
AI for Data: 情感分析 + 关键词提取 → 结构化信号
"""
from __future__ import annotations

import json
import os
import subprocess
import time
from collections import Counter
from dataclasses import dataclass, field

from ..llm import LLMClient
from ..logging import logger
from ..models import AgentState
from .base import BaseAgent


# ── OpenCLI CLI 路径 ──────────────────────────────────────────
_OPENCLI_MAIN = os.environ.get(
    "OPENCLI_MAIN_JS",
    r"D:\remiocn\Users\SharedData\runtime\node-packages\node_modules\@jackwener\opencli\dist\src\main.js",
)


# ── 金融情感词典 ──────────────────────────────────────────────
STRONG_POSITIVE = [
    "买入", "增持", "暴涨", "大涨", "强势", "利好", "盈利",
    "增长", "突破", "新高", "机会", "低估", "抄底", "牛市",
]
POSITIVE = [
    "稳定", "回升", "改善", "优质", "龙头", "分红", "回购",
    "上涨", "乐观", "看好",
]
STRONG_NEGATIVE = [
    "暴跌", "大跌", "崩盘", "卖出", "减持", "亏损", "退市",
    "暴雷", "爆雷", "危机", "熊市", "恐慌",
]
NEGATIVE = [
    "下滑", "下降", "减少", "衰退", "风险", "担忧", "看空",
    "减仓", "下跌", "疲软", "低迷", "萎缩", "降幅",
]

DEGREE_ADVERBS = {
    "极其": 2.0, "非常": 1.8, "大幅": 1.6, "显著": 1.5,
    "明显": 1.3, "略微": 0.7, "小幅": 0.8,
}

FINANCIAL_KEYWORDS = [
    "茅台", "业绩", "利润", "净利润", "营收", "收入", "年报", "半年报",
    "季报", "财报", "买入", "卖出", "增持", "减持", "估值", "市盈率",
    "市净率", "分红", "股息", "增长", "下降", "下滑", "分析", "投资",
    "风险", "白酒", "消费", "飞天", "i茅台", "经销商", "批价", "零售",
    "股价", "市值", "回购", "机构", "评级", "目标价", "研报", "景气",
    "复苏", "需求", "供给",
]


@dataclass
class SocialNote:
    """一条社交媒体笔记/帖子。"""
    platform: str
    title: str = ""
    author: str = ""
    content: str = ""
    likes: int = 0
    url: str = ""
    published_at: str = ""
    sentiment_score: float = 0.0
    sentiment_label: str = "中性"


def analyze_sentiment(text: str) -> tuple[float, str]:
    """金融情感分析：基于扩展词典 + 程度副词加权。"""
    if not text:
        return 0.0, "中性"

    pos = 0.0
    neg = 0.0

    for w in STRONG_POSITIVE:
        if w in text:
            pos += 2.0
    for w in POSITIVE:
        if w in text:
            pos += 1.0
    for w in STRONG_NEGATIVE:
        if w in text:
            neg += 2.0
    for w in NEGATIVE:
        if w in text:
            neg += 1.0

    for adv, wt in DEGREE_ADVERBS.items():
        if adv in text:
            pos *= wt
            neg *= wt

    if pos + neg == 0:
        return 0.0, "中性"

    score = (pos - neg) / (pos + neg)
    if score > 0.3:
        return round(score, 2), "正面"
    elif score < -0.3:
        return round(score, 2), "负面"
    return round(score, 2), "中性"


def extract_keywords(texts: list[str], top_n: int = 10) -> list[tuple[str, int]]:
    """金融关键词频次提取。"""
    counter: Counter[str] = Counter()
    for text in texts:
        for kw in FINANCIAL_KEYWORDS:
            c = text.count(kw)
            if c > 0:
                counter[kw] += c
    return counter.most_common(top_n)


# ── OpenCLI 适配器 ────────────────────────────────────────────
def _run_opencli(*args: str, timeout: int = 60) -> list[dict]:
    """调用 OpenCLI CLI 并返回 JSON 结果。"""
    try:
        result = subprocess.run(
            ["node", _OPENCLI_MAIN, *args, "-f", "json"],
            capture_output=True, text=True, timeout=timeout,
        )
        if result.returncode == 0 and result.stdout.strip():
            return json.loads(result.stdout)
        logger.warning("OpenCLI {} 返回空", args[0])
        return []
    except Exception as e:
        logger.warning("OpenCLI 调用失败: {}", e)
        return []


def collect_zhihu(keyword: str, limit: int = 10) -> list[SocialNote]:
    """知乎搜索。"""
    items = _run_opencli("zhihu", "search", keyword, "--limit", str(limit))
    return [
        SocialNote(
            platform="知乎",
            title=item.get("title", ""),
            author=item.get("author", ""),
            content=item.get("title", ""),
            likes=item.get("votes", 0),
            url=item.get("url", ""),
        )
        for item in items
    ]


def collect_xiaohongshu(keyword: str, limit: int = 20) -> list[SocialNote]:
    """小红书搜索。"""
    items = _run_opencli("xiaohongshu", "search", keyword, "--limit", str(limit))
    notes = []
    for item in items:
        try:
            likes = int(item.get("likes", 0))
        except (TypeError, ValueError):
            likes = 0
        notes.append(SocialNote(
            platform="小红书",
            title=item.get("title", ""),
            author=item.get("author", ""),
            content=item.get("title", ""),
            likes=likes,
            url=item.get("url", ""),
            published_at=item.get("published_at", ""),
        ))
    return notes


def collect_xueqiu(symbol: str, limit: int = 10) -> list[SocialNote]:
    """雪球讨论（需要股票代码如 SH600519）。"""
    items = _run_opencli("xueqiu", "comments", symbol, "--limit", str(limit))
    return [
        SocialNote(
            platform="雪球",
            title=item.get("text", "")[:50],
            author=item.get("author", ""),
            content=item.get("text", ""),
            likes=item.get("likes", 0),
            url=item.get("url", ""),
            published_at=item.get("created_at", ""),
        )
        for item in items
    ]


def collect_weibo(keyword: str, limit: int = 10) -> list[SocialNote]:
    """微博搜索（需要微博登录态）。"""
    items = _run_opencli("weibo", "search", keyword, "--limit", str(limit))
    return [
        SocialNote(
            platform="微博",
            title=item.get("text", "")[:50],
            author=item.get("author", ""),
            content=item.get("text", ""),
            likes=item.get("likes", 0),
            url=item.get("url", ""),
        )
        for item in items
    ]


# ── Agent 主体 ────────────────────────────────────────────────
class AlternativeDataAgent(BaseAgent):
    """另类数据 Agent（FinAgent 第 8 个 Agent）。

    采集多平台社交媒体数据，进行情感分析和关键词提取，
    输出结构化另类数据补充到 AgentState.raw_docs 中。

    采集平台：知乎 / 小红书 / 雪球 / 微博
    数据维度覆盖：3→7（从传统量价+财报到社媒情感+讨论热度+关键词趋势）
    """

    name = "alternative_data"
    description = "另类数据采集与情感分析（知乎/小红书/雪球/微博）"

    # 股票代码映射（常见 A 股）
    SYMBOL_MAP = {
        "贵州茅台": "SH600519",
        "中国平安": "SH601318",
        "招商银行": "SH600036",
        "宁德时代": "SZ300750",
        "比亚迪": "SZ002594",
    }

    async def run(self, state: AgentState) -> AgentState:
        query = state.query
        symbol = self.SYMBOL_MAP.get(query, "")

        logger.info("AlternativeDataAgent 采集: query={}, symbol={}", query, symbol)

        all_notes: list[SocialNote] = []
        all_notes.extend(collect_zhihu(query, limit=10))
        all_notes.extend(collect_xiaohongshu(query, limit=20))
        if symbol:
            all_notes.extend(collect_xueqiu(symbol, limit=10))

        if not all_notes:
            logger.warning("另类数据采集为空，跳过")
            return state

        # 情感分析
        for note in all_notes:
            text = f"{note.title} {note.content}"
            score, label = analyze_sentiment(text)
            note.sentiment_score = score
            note.sentiment_label = label

        # 关键词提取
        texts = [f"{n.title} {n.content}" for n in all_notes]
        top_keywords = extract_keywords(texts)

        # 统计
        platforms: dict[str, dict] = {}
        for n in all_notes:
            p = n.platform
            if p not in platforms:
                platforms[p] = {"count": 0, "likes": 0, "pos": 0, "neu": 0, "neg": 0}
            platforms[p]["count"] += 1
            platforms[p]["likes"] += n.likes
            if n.sentiment_label == "正面":
                platforms[p]["pos"] += 1
            elif n.sentiment_label == "中性":
                platforms[p]["neu"] += 1
            else:
                platforms[p]["neg"] += 1

        total = len(all_notes)
        pos = sum(1 for n in all_notes if n.sentiment_label == "正面")
        neu = sum(1 for n in all_notes if n.sentiment_label == "中性")
        neg = sum(1 for n in all_notes if n.sentiment_label == "负面")

        # 输出结构化数据
        alt_doc = {
            "scope": f"另类数据·社媒采集（{query}）",
            "source": "OpenCLI（知乎/小红书/雪球/微博）",
            "text": (
                f"另类数据采集报告\n"
                f"关键词: {query}\n"
                f"采集时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"总条数: {total}\n"
                f"平台分布: {', '.join(f'{p}={s["count"]}条' for p, s in platforms.items())}\n"
                f"情感分布: 正面 {pos}({pos/total*100:.1f}%), "
                f"中性 {neu}({neu/total*100:.1f}%), "
                f"负面 {neg}({neg/total*100:.1f}%)\n"
                f"TOP 关键词: {', '.join(f'{k}({v}次)' for k, v in top_keywords)}\n"
                f"\n代表内容:\n"
                + "\n".join(
                    f"[{n.platform}] {n.title[:40]} (点赞:{n.likes}, 情感:{n.sentiment_label})"
                    for n in all_notes[:5]
                )
            ),
            "structured": {
                "total_notes": total,
                "platforms": platforms,
                "sentiment": {
                    "positive": pos, "neutral": neu, "negative": neg,
                    "positive_pct": round(pos / total * 100, 1),
                    "neutral_pct": round(neu / total * 100, 1),
                    "negative_pct": round(neg / total * 100, 1),
                },
                "top_keywords": top_keywords,
                "notes": [
                    {
                        "platform": n.platform,
                        "title": n.title,
                        "author": n.author,
                        "likes": n.likes,
                        "sentiment": n.sentiment_label,
                        "score": n.sentiment_score,
                        "url": n.url,
                    }
                    for n in all_notes
                ],
            },
        }

        state.raw_docs.append(alt_doc)
        logger.info(
            "另类数据采集完成: {} 条, 正面{} 中性{} 负面{}",
            total, pos, neu, neg,
        )
        return state
