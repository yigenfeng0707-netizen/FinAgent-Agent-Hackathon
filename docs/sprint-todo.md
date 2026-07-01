# FinAgent 冠军冲刺 Todolist

> 同步自 docs/sprint-plan.md ｜ 起点实测 2026-06-22 21:19：pytest 30 passed / cov 76% / ruff 275 / mypy 43
> 目标：7.4 决赛前总分 85.4 → ≥90 冲一等

## 阶段 A · 工程洁净度（6.22 晚–6.23，4h）— P0

- [ ] A1 `pyproject.toml` `[tool.ruff.lint]` ignore 加 `RUF001,RUF002,RUF003`，验证 ruff 275→~20
- [ ] A2 修剩余真实 ruff 错误至归零
  - [ ] E501 行长：cli.py:26/45、writer.py:29/51、extractor.py:15/28、reviewer.py:15/35、llm.py:68、kb/store.py:48、models.py:26、test_* 多处 → 折行
  - [ ] E702 calculator.py:22 分号 → 拆两行
  - [ ] PLC0415 cli.py:20/43、kb/store.py:43/64/73/74、test_kb.py:11/21/25、test_sources.py:17 → 提至顶层或加 noqa
  - [ ] B905 kb/store.py:96 zip → 加 strict=False
  - [ ] N818 llm.py:32 TokenBudgetExceeded → TokenBudgetError（保留别名兼容）
  - [ ] S104 config.py:18 0.0.0.0 → 加 `# noqa: S104`
- [ ] A3 修 mypy strict 43 错误至 ≤5
  - [ ] 全局补 `dict[str, Any]` 类型参数（models/api/llm/kb/data/agents/reviewer/extractor/cleaner/calculator/__init__）
  - [ ] 删 config.py:49/54/62、kb/store.py:66 unused `type: ignore`
  - [ ] 修 writer.py:22、reviewer.py:21、fetcher.py:21 `LLMClient is not defined` → 用 `TYPE_CHECKING` 导入
  - [ ] kb/store.py:41/73 补函数返回类型与参数类型
  - [ ] llm.py:64 `_acc(self, usage)` 补类型；llm.py:102 stream create 的 `dict[str,bool]` → 正确类型
  - [ ] agents/__init__.py:32/49、api/app.py:38 补返回类型；StateGraph 补类型参数
- [ ] A4 重跑 `.venv\Scripts\ruff.exe check src tests` =0、`mypy src` ≤5、`pytest -q` 30 passed，更新 README「测试与质量」一节实测数

## 阶段 B · 测试覆盖率（6.23，2h）— P0

- [ ] B1 新增 `tests/test_cli.py`：monkeypatch LLMClient.chat + build_graph，测 `finagent research "宁德时代"` 输出含研报、`finagent run` 入口可调用（不真起 uvicorn）；目标 cli 0%→80%
- [ ] B2 新增 `tests/test_fetcher.py`：用 `httpx.MockTransport` 测 `_try_duckduckgo`/`_try_baidu`/内置回退三条路径 + 网络全失败回退 builtin；目标 fetcher 37%→75%
- [ ] B3 新增 `tests/test_llm.py`：构造 fake usage 对象，测 `_acc` 累计、`_check_budget` 告警日志、超限抛 TokenBudgetError；目标 llm 52%→80%
- [ ] B4 重跑 `pytest --cov` 确认总覆盖率 ≥85%、新增测试 ≥6 个全过

## 阶段 C · 昇腾实测落地（6.24，3h）— P1

- [ ] C1 `docs/ascend-deploy.md` 新增「4. 实测验证」小节：vLLM-Ascend 启动命令 + 启动日志截图（占位 `assets/ascend-vllm-startup.png`）+ 一段 GLM-5.2 推理输出截图（占位 `assets/ascend-inference.png`）
- [ ] C2 `src/finagent/config.py` 新增 `llm_device: str = "auto"` 字段；`ascend-deploy.md` 注明 `export LLM_DEVICE=npu` 切换命令
- [ ] C3 README「八、昇腾算力适配」补一句「已用 vLLM-Ascend 本地验证 GLM-5.2 推理通路（见 docs/ascend-deploy.md §4）」
- [ ] C4 若拿不到真实 NPU：跑 vLLM-Ascend CPU 模式留启动日志 + 云端昇腾 0Day 推理截图，标注「半实证」，存 `assets/`

## 阶段 D · 前端实时可视化（6.25–6.26，5h）— P1

- [ ] D1 `src/finagent/api/app.py` 新增 `GET /research/stream` SSE 端点：用 `sse-starlette`，每 Agent 完成推 `{"node":"planner","status":"done","ts":...}`；保留旧 `POST /research` 向后兼容
- [ ] D1.1 `agents/__init__.py` `_wrap` 在 agent.run 前后回调推送事件（注入一个可选 callback）
- [ ] D2 `frontend/app/page.tsx` 加 7 节点流程条组件：`规划→抓取→清洗→抽取→计算→生成→复核`，随 SSE 事件高亮（绿=done/黄=running/灰=pending）
- [ ] D3 复核节点显式 ✓/✗，`review.violations` 内联展开为列表
- [ ] D4 录新 Demo 视频含实时流水线可视化，替换 `FinAgent-demo.mp4`，更新 `samples/demo-video.md`

## 阶段 E · 内容扩样（6.27，2h）— P2

- [ ] E1 `src/finagent/data/builtin_dataset.py` 新增「新能源车」行业级数据（含宁德时代+比亚迪+行业装机量+碳酸锂，非单公司）
- [ ] E2 跑通 `finagent research "新能源车"` 生成 `samples/industry_report.md`
- [ ] E3 README「2.2 落地实施方案」补一句「行业级研报见 samples/industry_report.md，证明模板可复用」

## 阶段 F · 路演打磨（6.28–7.3）— P2

- [ ] F1 按脚本实测计时 5min 演练，录一次完整演练，存 `docs/rehearsal-log.md`（含计时、卡壳点、改进）
- [ ] F2 20 题 Q&A 自问自答录音一遍，标记卡壳题，补 `docs/pitch.md` 答案
- [ ] F3 `docs/pitch-deck.md` PPT 用 D4 新 Demo 截图替换旧图
- [ ] F4 备物料：录屏 U 盘 + 公网 Demo 地址 + 本地离线 Docker 包，三重保险

## 阶段 G · 提交合规（7.3 截止）— P3

- [ ] G1 填 `docs/submission.md` 「AtomGit 仓库」真实地址
- [ ] G2 仓库打模型标签：#Agent #金融 #投研 #昇腾 #GLM-5.2 #多智能体 #RAG #AtomGit #Hackathon
- [ ] G3 最终全量自检并记录到 `docs/final-check.md`：
  - [ ] `ruff check src tests` = 0
  - [ ] `mypy src` ≤ 5
  - [ ] `pytest -q` 全过、覆盖率 ≥85%
  - [ ] `docker compose up -d` 起得来，/health 200
  - [ ] 前端 `npm run type && npm run lint` 零错
  - [ ] README 所有数字与实测一致

## 完成度自检（每阶段末更新）

| 阶段 | 状态 | 实测变化 |
|---|---|---|
| A | ⬜ | ruff 275→0 / mypy 43→≤5 |
| B | ⬜ | cov 76%→≥85% / 测试 30→≥36 |
| C | ⬜ | 昇腾 文档→半实证 |
| D | ⬜ | 前端静态→实时可视化 |
| E | ⬜ | 样例 1→2（含行业级） |
| F | ⬜ | 路演 演练留痕 |
| G | ⬜ | 提交闭环 |
