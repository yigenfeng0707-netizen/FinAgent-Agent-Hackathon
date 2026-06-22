# 部署与使用手册

> 本手册确保任何人可按步骤完整复现部署 FinAgent。

## 一、环境要求

| 组件 | 版本要求 | 说明 |
|---|---|---|
| 操作系统 | Linux / macOS / Windows | 推荐 Linux |
| Python | ≥ 3.11 | 后端运行时 |
| Node.js | ≥ 22 | 前端运行时 |
| Docker | ≥ 24（可选） | 一键部署推荐 |
| Docker Compose | ≥ v2 | 一键编排 |
| 内存 | ≥ 4 GB | LLM 调用需稳定网络 |

## 二、获取代码

```bash
git clone https://gitcode.com/Rober-Feng/FinAgent-Agent-Hackathon.git
cd FinAgent-Agent-Hackathon
```

## 三、配置 API Key

```bash
cp .env.example .env
```

编辑该文件，填入赛事方下发的凭证：LLM_BASE_URL、LLM_API_KEY、LLM_MODEL、TOKEN_BUDGET。

## 四、部署方式

### 方式 A：Docker 一键启动（推荐）

```bash
docker compose up -d --build
```

- 后端 API：本机 8000 端口
- 前端 Web：本机 3000 端口
- API 文档：/docs 路径

健康检查：

```bash
curl http://localhost:8000/health
```

### 方式 B：本地开发部署

后端：

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate        # Linux/macOS
pip install -e ".[dev,vec]"
uvicorn finagent.api.app:app --reload --host 0.0.0.0 --port 8000
```

前端：

```bash
cd frontend
npm install
npm run dev
```

### 方式 C：昇腾 NPU 本地部署

详见 ascend-deploy.md。核心：安装 vllm-ascend，启动 GLM-5.2 NPU 推理服务，将配置指向本地推理端口。

## 五、使用方式

### 5.1 Web 界面
1. 浏览器打开本机 3000 端口
2. 输入框填公司或行业（如"宁德时代"）
3. 点击"生成研报"
4. 查看：指标表（含置信度）+ 复核结果 + Markdown 研报

### 5.2 命令行
```bash
finagent research "宁德时代"
```

### 5.3 API 调用
POST /research，入参 JSON 为 query 字段，返回 task_id、report、indicators、review、token_used、errors。

### 5.4 Token 用量监控
GET /usage 返回 total、budget、ratio、warn_threshold。

## 六、测试与质量校验

```bash
pytest                    # 单元测试
ruff check src tests      # 代码规范
mypy src                  # 类型检查
cd frontend && npm run type && npm run lint
```

预期：14 单测全通过，tsc 与 lint 零错误。

## 七、常见问题

| 问题 | 解决 |
|---|---|
| LLM 调用超时 | 检查 API Key 与网络；调大 LLM_TIMEOUT |
| 抓取无数据 | 自动回退内置合规数据集（宁德时代/比亚迪） |
| Docker 构建慢 | 用 --build 强制重建；或改本地开发部署 |
| 前端连不上后端 | 确认后端 8000 已起；检查 NEXT_PUBLIC_API_URL |
| Token 超预算 | /usage 看占比；调 TOKEN_BUDGET 或申请追加额度 |

## 八、卸载

```bash
docker compose down -v
deactivate && rm -rf .venv
```
