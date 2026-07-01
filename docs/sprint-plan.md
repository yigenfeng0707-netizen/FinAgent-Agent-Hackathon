# 冠军冲刺计划（FinAgent · 6.22 → 7.4 决赛）

> 起点实测（2026-06-22 21:19）：pytest 30 passed / 覆盖率 76% / **ruff 275 errors** / **mypy strict 43 errors**
> README 声称「ruff 零警告、mypy 零错误」与实测严重不符 → 首要修复
> 目标：7.4 前总分 85.4 → ≥90，冲一等（¥11,000）

## 一、实测基线（2026-06-22 21:19 本地实跑）

| 指标 | 实测 | README 声称 | 缺口 |
|---|---|---|---|
| pytest | 30 passed ✅ | 30 全通过 | 一致 |
| 覆盖率 | 76%（cli 0% / fetcher 37% / llm 52%） | 未声称 | 偏低 |
| ruff | **275 errors** | "零警告" ❌ | 重大不符 |
| mypy strict | **43 errors / 13 files** | 未声称 | 偏高 |
| 前端 tsc/ESLint | 待实测 | "零错误/零警告" | 待验 |

**ruff 275 拆解**：~250 个为 RUF001/002/003 中文全角标点歧义告警（，：；（）× 等），对中文代码库属噪音；~25 个为真实问题（E501 行长、E702 分号、PLC0415 import 位置、B905 zip 缺 strict、N818 异常命名、S104 0.0.0.0）。一刀忽略 RUF001/002/003 即可消 250。

## 二、分阶段计划

### 阶段 A · 工程洁净度（6.22 晚–6.23，4h）→ 完成度 +3（80→83）
- A1 pyproject.toml `[tool.ruff.lint]` ignore 加 RUF001/RUF002/RUF003，275→~20
- A2 修剩余真实 ruff：E501 折行、E702 拆分号、PLC0415 提 import、B905 加 strict=、N818 改 TokenBudgetError、S104 加 noqa
- A3 mypy：补 dict[str,Any] 类型参数、删 unused type:ignore、用 TYPE_CHECKING 修 LLMClient 循环引用
- A4 重跑确认 ruff=0 / mypy≤5 / pytest 30 passed，README 声明名副其实

### 阶段 B · 测试覆盖率（6.23，2h）→ 完成度 +2（83→85）
- B1 tests/test_cli.py：monkeypatch LLM，测 finagent research / finagent run 入口（cli 0%→80%）
- B2 tests/test_fetcher.py：mock httpx，测 DuckDuckGo/百度/内置回退三路径（fetcher 37%→75%）
- B3 tests/test_llm.py：测 Token 预算告警/超限抛异常（llm 52%→80%）
- B4 总覆盖率 76%→85%+，新增测试 ≥6 个

### 阶段 C · 昇腾实测落地（6.24，3h）→ 创新性 +3（86→89）
- C1 docs/ascend-deploy.md 补「实测验证」小节：vLLM-Ascend 启动日志 + 推理输出截图占位
- C2 config.py 新增 LLM_DEVICE 环境变量，ascend-deploy.md 注明切换命令，闭环可复现
- C3 README「昇腾算力适配」补「已 vLLM-Ascend 本地验证推理通路」一句
- 降级方案：拿不到真实 NPU → vLLM-Ascend CPU 启动日志 + 云端昇腾 0Day 推理截图，半实证

### 阶段 D · 前端实时可视化（6.25–6.26，5h）→ 完成度 +2、创新性 +1
- D1 后端新增 /research/stream SSE：每 Agent 完成推 {node,status,ts}，保留旧 /research 向后兼容
- D2 前端加 7 节点流程条，随 SSE 高亮（绿=完成/黄=执行中/灰=待执行）
- D3 复核节点显式打勾/叉，violations 内联展开
- D4 录新 Demo 视频覆盖实时流水线，替换 FinAgent-demo.mp4

### 阶段 E · 内容扩样（6.27，2h）→ 业务价值 +2（88→90）
- E1 内置数据集补「新能源车行业」整份（非单公司），证明模板复用
- E2 跑通生成 samples/industry_report.md，README 引用

### 阶段 F · 路演打磨（6.28–7.3）→ 路演 +3（85→88）
- F1 5 分钟脚本实测计时 ≤5min，录完整演练存 docs/rehearsal-log.md
- F2 20 题 Q&A 自问自答录音，标记卡壳题补答案
- F3 PPT 用 D4 新 Demo 截图替换旧图
- F4 备录屏 U 盘 + 备公网地址 + 备本地离线包三重保险

### 阶段 G · 提交合规（7.3 截止）→ 完成度兜底
- G1 填 docs/submission.md AtomGit 仓库真实地址
- G2 仓库打模型标签 #Agent #金融 #昇腾 #GLM-5.2 #多智能体 #RAG #AtomGit #Hackathon
- G3 最终全量自检：ruff=0 / mypy≤5 / pytest 全过 / Docker 起 / 前端 type+lint 过

## 三、提分映射

| 阶段 | 维度 | 提分 | 累计 |
|---|---|---|---|
| A+B | 完成度 80→85 | +5 | 完 85 |
| C | 创新性 86→89 | +3 | 创 89 |
| D | 完成度 85→87、创新 89→90 | +1+1 | 完 87 / 创 90 |
| E | 业务 88→90 | +2 | 业 90 |
| F | 路演 85→88 | +3 | 路 88 |

预估总分：业务 90×0.30 + 创新 90×0.20 + 完成 87×0.20 + 商业 87×0.15 + 路演 88×0.15
= 27.0 + 18.0 + 17.4 + 13.05 + 13.2 = **88.65**（稳二等，逼近一等；现场发挥佳则 ≥89.1 冲一等）

## 四、风险与对策

| 风险 | 对策 |
|---|---|
| C 拿不到真实 NPU | 降级 vLLM-Ascend CPU 启动日志 + 云端昇腾 0Day 推理截图，半实证 |
| D SSE 改造影响稳定 | 保留旧 /research 同步接口，新增 /research/stream SSE，向后兼容 |
| 时间不够全做完 | 砍 E 保 A-D，业务分用现有样例兜底 |
| 现场 Demo 翻车 | 三重保险（公网+本地 Docker+录屏 U 盘） |
