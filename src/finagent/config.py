"""运行时配置（pydantic-settings，从环境变量/.env 读取）。"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # 运行环境
    app_env: str = "production"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    log_level: str = "INFO"

    # 大模型（主通道 + 可选 fallback，见 D:\自定义大模型配置.txt）
    llm_base_url: str = "https://ai.atomgit.com/v1"
    llm_api_key: str = "replace-with-your-atomgit-api-key"
    llm_model: str = "glm-5.2"
    llm_timeout: int = 120
    llm_max_retries: int = 3

    llm_fallback1_base_url: str = ""
    llm_fallback1_api_key: str = ""
    llm_fallback1_model: str = ""

    llm_fallback2_base_url: str = ""
    llm_fallback2_api_key: str = ""
    llm_fallback2_model: str = ""

    # Token 预算监控
    token_budget: int = 100_000_000
    token_warn_ratio: float = 0.8

    # 向量库
    vec_store: str = "chroma"
    vec_persist_path: Path = Path("./data/vector")
    embed_model: str = "BAAI/bge-small-zh-v1.5"

    # 数据源
    data_fetch_timeout: int = 30
    data_cache_dir: Path = Path("./data/cache")
    data_report_tpl: Path = Path("./assets/report_template.md")

    # 复核一致性阈值
    recon_tolerance: float = 0.005

    # CORS
    cors_origins: str = "http://localhost:3000"

    @computed_field  # type: ignore[prop-deprecated]
    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @computed_field  # type: ignore[prop-deprecated]
    @property
    def token_warn_threshold(self) -> int:
        return int(self.token_budget * self.token_warn_ratio)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
