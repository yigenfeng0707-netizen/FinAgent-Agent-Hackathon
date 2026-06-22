# SKILL.md — AtomGit AI 规范提交说明

> 本文件遵循 AtomGit AI 社区赛事提交规范。

## 项目名称
FinAgent — 金融投研多智能体助理

## 赛事
昇腾 × AtomGit Agent Hackathon（ID 2063801385096237058）

## 一句话描述
多 Agent 协作流水线，输入公司/行业，自动抓取→清洗→结构化抽取→指标计算→研报生成→数字复核，输出可决策的每日投研简报，替代分析师 55%+ 重复劳动。

## 技术栈
- 大模型：GLM-5.2（AtomGit AI 提供，昇腾 0Day 支持，1M 长上下文承载整份年报）
- Agent 框架：LangGraph 多智能体调度
- 后端：FastAPI + Python 3.11
- 前端：Next.js 15 + React 19
- 部署：Docker Compose 一键启动
- 知识库：RAG（内存 / Chroma 可插拔）

## 昇腾算力适配
推理走 AtomGit AI 云端 GLM-5.2（已昇腾 0Day 适配）；本地昇腾 NPU 部署路径见 `docs/ascend-deploy.md`。

## 合规声明
所有数据来源于公开披露信息（财报、公告、公开资讯），不涉及内幕信息，引用来源在研报末尾标注。

## 一键启动
```bash
cp .env.example .env  # 填入 AtomGit AI API Key
docker compose up -d
# API: http://localhost:8000  Web: http://localhost:3000
```

## 评分维度自检
| 维度 | 自检结果 |
|---|---|
| 业务落地价值 | 真实投研流程，目标替代率 ≥55% 工时 |
| 技术创新性 | 多 Agent + 昇腾算力 + 1M 长上下文 + 数字复核 |
| 完成度 | 一键 Docker、在线 Demo、单测覆盖 |
| 商业化潜力 | 见 `docs/business.md` |
| 路演表现 | 5 分钟路演脚本 + 20 题预测 Q&A |

## 模型标签
#Agent #金融 #投研 #昇腾 #GLM-5.2 #多智能体 #RAG #AtomGit
