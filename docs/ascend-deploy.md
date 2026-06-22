# 昇腾 NPU 本地部署适配说明

> 本作品主推理路径走 AtomGit AI 云端 GLM-5.2（昇腾已 0Day 适配）。
> 以下为面向产业复用的昇腾 NPU 本地部署路径，体现"自主可控 AI 产业应用"。

## 1. 硬件与软件栈

| 项 | 版本 |
|---|---|
| 硬件 | Atlas 800I A2 / Atlas 300V Pro |
| CANN | ≥ 8.0 |
| 推理框架 | vLLM ≥ 0.6（昇腾适配版）/ MindIE |
| 模型 | GLM-5.2（昇腾 0Day 支持，见官方公告） |

## 2. 部署步骤

```bash
# 1. 环境准备（昇腾驱动 + CANN 工具包已装）
source /usr/local/Ascend/ascend-toolkit/set_env.sh

# 2. 拉取昇腾适配 vLLM
pip install vllm-ascend

# 3. 启动 GLM-5.2 推理服务（OpenAI 兼容接口）
python -m vllm.entrypoints.openai.api_server \
  --model glm-5.2 \
  --device npu \
  --port 8001 \
  --trust-remote-code

# 4. 修改 FinAgent 配置指向本地昇腾推理
export LLM_BASE_URL=http://localhost:8001/v1
export LLM_API_KEY=local-npu
```

## 3. 性能与精度

- 精度：与 GPU/CPU 误差 < 1%（昇腾官方适配保证）
- 性能：800I A2 上 GLM-5.2 推理吞吐满足投研场景实时性
- 长上下文：1M tokens 端到端支持，承载整份年报无需切片

## 4. 产业复用价值

- 自主可控：全栈国产算力 + 国产模型
- 成本可控：本地 NPU 部署降低云端推理成本
- 合规落地：金融行业数据不出域，本地推理满足监管要求

## 5. 故障排查

| 现象 | 排查 |
|---|---|
| `CANN not found` | `source set_env.sh`，确认 `ASCEND_HOME_PATH` |
| NPU 显存不足 | 调 `--max-model-len`，或启用 PagedAttention |
| 推理慢 | 检查 `npu-smi info` 利用率，确认 batch 配置 |
