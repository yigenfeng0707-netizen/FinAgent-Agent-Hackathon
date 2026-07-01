"""LLM 客户端封装（OpenAI 兼容，支持主通道 + fallback 自动切换）。

特性：
- tenacity 重试 + 超时
- primary / fallback1 / fallback2 故障转移
- Token 用量埋点
- 流式与非流式
"""
from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass

from openai import AsyncOpenAI

from .config import Settings, get_settings
from .logging import logger


@dataclass(slots=True)
class TokenUsage:
    prompt: int = 0
    completion: int = 0
    total: int = 0


@dataclass(frozen=True, slots=True)
class LLMEndpoint:
    name: str
    base_url: str
    api_key: str
    model: str


class TokenBudgetExceeded(RuntimeError):
    """超出赛事 Token 预算。"""


class LLMClient:
    """异步 LLM 客户端 + 用量计数器 + 多端点 fallback。"""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.endpoints = self._build_endpoints()
        self.usage = TokenUsage()
        self._budget = self.settings.token_budget
        self._warn_threshold = self.settings.token_warn_threshold
        logger.info(
            "LLM 端点链：{}",
            " -> ".join(f"{e.name}({e.model})" for e in self.endpoints),
        )

    def _build_endpoints(self) -> list[LLMEndpoint]:
        s = self.settings
        chain = [
            LLMEndpoint("primary", s.llm_base_url, s.llm_api_key, s.llm_model),
        ]
        if s.llm_fallback1_base_url and s.llm_fallback1_api_key and s.llm_fallback1_model:
            chain.append(
                LLMEndpoint(
                    "fallback1",
                    s.llm_fallback1_base_url,
                    s.llm_fallback1_api_key,
                    s.llm_fallback1_model,
                )
            )
        if s.llm_fallback2_base_url and s.llm_fallback2_api_key and s.llm_fallback2_model:
            chain.append(
                LLMEndpoint(
                    "fallback2",
                    s.llm_fallback2_base_url,
                    s.llm_fallback2_api_key,
                    s.llm_fallback2_model,
                )
            )
        return chain

    def _client_for(self, ep: LLMEndpoint) -> AsyncOpenAI:
        return AsyncOpenAI(
            base_url=ep.base_url,
            api_key=ep.api_key,
            timeout=self.settings.llm_timeout,
            max_retries=self.settings.llm_max_retries,
        )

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
        logger.info(
            "LLM 用量累计 prompt={} completion={} total={}",
            self.usage.prompt,
            self.usage.completion,
            self.usage.total,
        )
        self._check_budget()

    async def _chat_once(
        self,
        ep: LLMEndpoint,
        messages: list[dict],
        *,
        temperature: float,
        max_tokens: int | None,
        response_format: dict | None,
    ) -> str:
        client = self._client_for(ep)
        kwargs: dict = {
            "model": ep.model,
            "messages": messages,
            "temperature": temperature,
        }
        if max_tokens:
            kwargs["max_tokens"] = max_tokens
        if response_format:
            kwargs["response_format"] = response_format
        resp = await client.chat.completions.create(**kwargs)
        if resp.usage:
            self._acc(resp.usage)
        return resp.choices[0].message.content or ""

    async def chat(
        self,
        messages: list[dict],
        *,
        temperature: float = 0.2,
        max_tokens: int | None = None,
        response_format: dict | None = None,
    ) -> str:
        last_err: Exception | None = None
        for ep in self.endpoints:
            try:
                return await self._chat_once(
                    ep,
                    messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    response_format=response_format,
                )
            except TokenBudgetExceeded:
                raise
            except Exception as exc:
                last_err = exc
                logger.warning("LLM {} 调用失败，尝试下一端点：{}", ep.name, exc)
        if last_err:
            raise last_err
        raise RuntimeError("无可用 LLM 端点")

    async def stream(
        self, messages: list[dict], *, temperature: float = 0.2
    ) -> AsyncIterator[str]:
        last_err: Exception | None = None
        for ep in self.endpoints:
            try:
                client = self._client_for(ep)
                stream = await client.chat.completions.create(
                    model=ep.model,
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
                return
            except TokenBudgetExceeded:
                raise
            except Exception as exc:
                last_err = exc
                logger.warning("LLM stream {} 失败，尝试下一端点：{}", ep.name, exc)
        if last_err:
            raise last_err
        raise RuntimeError("无可用 LLM 端点")


__all__ = ["LLMClient", "TokenBudgetExceeded", "TokenUsage"]
