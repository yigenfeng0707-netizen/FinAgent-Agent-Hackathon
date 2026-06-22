"""LLM 客户端封装（OpenAI 兼容，默认指向 AtomGit AI GLM-5.2）。

特性：
- tenacity 重试 + 超时
- Token 用量埋点（赛事要求100M额度监控）
- 流式与非流式
"""
from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass

from openai import AsyncOpenAI
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from .config import Settings, get_settings
from .logging import logger


@dataclass(slots=True)
class TokenUsage:
    prompt: int = 0
    completion: int = 0
    total: int = 0


class TokenBudgetExceeded(RuntimeError):
    """超出赛事 Token 预算。"""


class LLMClient:
    """异步 LLM 客户端 + 用量计数器。"""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._client = AsyncOpenAI(
            base_url=self.settings.llm_base_url,
            api_key=self.settings.llm_api_key,
            timeout=self.settings.llm_timeout,
            max_retries=self.settings.llm_max_retries,
        )
        self.usage = TokenUsage()
        self._budget = self.settings.token_budget
        self._warn_threshold = self.settings.token_warn_threshold

    def _check_budget(self) -> None:
        if self.usage.total >= self._budget:
            raise TokenBudgetExceeded(
                f"Token 预算耗尽：{self.usage.total}/{self._budget}"
            )
        if self.usage.total >= self._warn_threshold:
            logger.warning(
                "Token 用量告警 {}/{} ({:.1%})",
                self.usage.total,
                self._budget,
                self.usage.total / self._budget,
            )

    def _acc(self, usage) -> None:
        self.usage.prompt += getattr(usage, "prompt_tokens", 0)
        self.usage.completion += getattr(usage, "completion_tokens", 0)
        self.usage.total = self.usage.prompt + self.usage.completion
        logger.info("LLM 用量累计 prompt={} completion={} total={}", self.usage.prompt, self.usage.completion, self.usage.total)
        self._check_budget()

    @retry(
        retry=retry_if_exception_type(Exception),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        reraise=True,
    )
    async def chat(
        self,
        messages: list[dict],
        *,
        temperature: float = 0.2,
        max_tokens: int | None = None,
        response_format: dict | None = None,
    ) -> str:
        kwargs: dict = {
            "model": self.settings.llm_model,
            "messages": messages,
            "temperature": temperature,
        }
        if max_tokens:
            kwargs["max_tokens"] = max_tokens
        if response_format:
            kwargs["response_format"] = response_format
        resp = await self._client.chat.completions.create(**kwargs)
        if resp.usage:
            self._acc(resp.usage)
        return resp.choices[0].message.content or ""

    async def stream(
        self, messages: list[dict], *, temperature: float = 0.2
    ) -> AsyncIterator[str]:
        stream = await self._client.chat.completions.create(
            model=self.settings.llm_model,
            messages=messages,
            temperature=temperature,
            stream=True,
            stream_options={"include_usage": True},
        )
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
        if stream.usage:
            self._acc(stream.usage)


__all__ = ["LLMClient", "TokenUsage", "TokenBudgetExceeded"]
