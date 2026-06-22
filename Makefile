# 统一 Makefile（Windows 用 make.cmd 兼容；推荐 Git Bash / WSL 跑 make）
PY := python
VENV := .venv
PIP := $(VENV)/bin/pip
ifdef COMSPEC
  VENV_BIN := $(VENV)/Scripts
else
  VENV_BIN := $(VENV)/bin
endif

.PHONY: help venv install dev-install lint type test test-cov run run-dev clean docker

help:
	@echo "FinAgent targets: venv install dev-install lint type test test-cov run run-dev docker clean"

venv:
	$(PY) -m venv $(VENV)

install:
	$(VENV_BIN)/python -m pip install -U pip
	$(VENV_BIN)/pip install -e .

dev-install:
	$(VENV_BIN)/python -m venv $(VENV)
	$(VENV_BIN)/python -m pip install -U pip
	$(VENV_BIN)/pip install -e ".[dev,vec]"
	$(VENV_BIN)/python -m playwright install --with-deps chromium || true

lint:
	$(VENV_BIN)/ruff check src tests
	$(VENV_BIN)/ruff format --check src tests

type:
	$(VENV_BIN)/mypy src

test:
	$(VENV_BIN)/pytest -q

test-cov:
	$(VENV_BIN)/pytest --cov-report=html

run:
	$(VENV_BIN)/uvicorn finagent.api.app:app --host 0.0.0.0 --port 8000

run-dev:
	$(VENV_BIN)/uvicorn finagent.api.app:app --reload --host 0.0.0.0 --port 8000

docker:
	docker compose build
	docker compose up -d

clean:
	rm -rf build dist *.egg-info .pytest_cache .mypy_cache .ruff_cache .coverage htmlcov data
	find . -type d -name __pycache__ -exec rm -rf {} +
