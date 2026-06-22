# 赛事提交模板（提交至 AtomGit AI 社区官方赛事仓库时填写）

## 作品信息
- **作品名称**：FinAgent — 金融投研多智能体助理
- **赛事**：昇腾 × AtomGit Agent Hackathon（ID 2063801385096237058）
- **参赛形式**：团队
- **一句话介绍**：多 Agent 协作流水线，输入公司/行业，自动生成可决策的每日投研简报，替代分析师 55%+ 重复劳动。

## 仓库地址
（提交后在 AtomGit AI 创建赛事仓库后填入）
- AtomGit 仓库：https://ai.atomgit.com/____/FinAgent
- Demo 地址（可选）：

## 技术栈
- 大模型：GLM-5.2（AtomGit AI，昇腾 0Day 支持，1M 长上下文）
- Agent 框架：LangGraph 多智能体状态图
- 后端：FastAPI + Python 3.11
- 前端：Next.js 15 + React 18
- 部署：Docker Compose 一键启动
- 算力：云端推理 + 昇腾 NPU 本地部署适配

## 解决的行业痛点
金融分析师日读 50+ 财报资讯，60% 工时耗于重复摘要/提指标/套模板，决策时间被严重压缩。

## 解决方案
7-Agent 流水线：规划 → 抓取 → 清洗 → 结构化抽取 → 指标计算 → 研报生成 → 数字复核（双层一致性校验），辅以 RAG 财务知识库。

## 昇腾算力应用
- 主推理走 AtomGit AI 云端 GLM-5.2（昇腾已 0Day 适配）
- 提供 Atlas 800I A2 / 300V Pro 本地 NPU 部署路径（docs/ascend-deploy.md）
- 1M 长上下文一次性承载整份年报，避免切片丢上下文

## 合规声明
所有数据来源于公开披露信息（财报、公告、公开资讯），不涉及内幕信息，引用来源在研报末尾标注。仅作投研辅助，不构成投资建议。

## 运行方式
```bash
cp .env.example .env  # 填入 AtomGit AI API Key
docker compose up -d
# API: http://localhost:8000  Web: http://localhost:3000
```

## 测试与质量
- 12 个单元测试全通过
- TypeScript tsc --noEmit 零错误
- ESLint 零警告
- AST 解析 28 个源文件全通过

## 评分维度自检
| 维度 | 自检 |
|---|---|
| 业务落地价值 | 真实投研流程，替代率 ≥55% 工时可量化 |
| 技术创新性 | 多Agent + 昇腾算力 + 1M长上下文 + 数字双层复核 |
| 完成度 | 一键Docker + 在线Demo + 12单测 + 部署文档 |
| 商业化潜力 | ROI 6.5×，SaaS+私有化双模式（docs/business.md） |
| 路演表现 | 5分钟脚本 + Demo + 20题Q&A（docs/pitch.md） |

## 模型标签
#Agent #金融 #投研 #昇腾 #GLM-5.2 #多智能体 #RAG #AtomGit #Hackathon
