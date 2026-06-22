"""pytest conftest：注入最小环境，避免真实 LLM Key。

注意：不设置 TOKEN_BUDGET 等会影响默认值断言的变量，
仅在确实需要覆盖的测试中通过 monkeypatch 临时设置。
"""
from __future__ import annotations

import os

# 仅注入不影响默认值的必要项，避免污染 test_config 的默认断言
os.environ.setdefault("LLM_API_KEY", "test-key")
os.environ.setdefault("APP_ENV", "test")
