"""API 健康检查单测（不依赖 LLM 真实调用）。"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from finagent.api.app import app


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


def test_health(client: TestClient) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "model" in body


def test_usage(client: TestClient) -> None:
    r = client.get("/usage")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] >= 0
    assert body["budget"] > 0


def test_research_validation(client: TestClient) -> None:
    r = client.post("/research", json={"query": ""})
    assert r.status_code == 422  # pydantic 校验失败


def test_export_docx(client: TestClient) -> None:
    r = client.post(
        "/research/export/docx",
        json={
            "query": "测试公司",
            "task_id": "t001",
            "report": "# 标题\n\n正文",
            "indicators": [{"name": "营收", "value": 100, "unit": "亿"}],
            "review": {"consistent": True, "violations": []},
        },
    )
    assert r.status_code == 200
    assert "wordprocessingml" in r.headers.get("content-type", "")
    assert len(r.content) > 1000
