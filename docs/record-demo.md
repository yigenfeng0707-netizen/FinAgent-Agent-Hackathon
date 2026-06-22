# 录屏脚本（3 分钟 Demo 视频）

## 录制工具
- Windows：OBS Studio / Windows Game Bar（Win+G）/ ffmpeg 抓屏
- ffmpeg 抓屏示例（PowerShell）：
  ```powershell
  ffmpeg -f gdigrab -framerate 15 -i desktop -t 180 -pix_fmt yuv420p demo.mp4
  ```

## 录制大纲（3 分钟）

| 时段 | 画面 | 口播/字幕 |
|---|---|---|
| 0:00-0:15 | 标题页 + Logo | "FinAgent — 金融投研多智能体助理，昇腾 × AtomGit Agent Hackathon 参赛作品" |
| 0:15-0:45 | 痛点图示 | "分析师日读 50+ 财报，60% 工时耗于重复劳动，决策时间被压缩" |
| 0:45-1:15 | 7-Agent 流水线动画 | "我们的方案：规划→抓取→清洗→抽取→计算→生成→复核，多 Agent 协作" |
| 1:15-2:30 | **现场 Demo** | 输入"宁德时代" → 点击生成 → 展示指标表 + 研报 + 复核通过 |
| 2:30-2:50 | Token 看板 | "赛事 100M Token 预算，内置用量监控与告警" |
| 2:50-3:00 | 收尾 | "代码创造价值，Agent 成为行业生产力。FinAgent" |

## Demo 操作步骤（1:15-2:30）
1. 浏览器打开 http://localhost:3000
2. 输入框输入"宁德时代"
3. 点击"生成研报"按钮
4. 等待流水线执行（界面显示"规划→抓取→清洗→抽取→计算→生成→复核"进度）
5. 展示生成的：指标表（含置信度）、复核结果（数字一致性通过）、研报 Markdown
6. 滚动研报展示完整内容

## 备用方案（若现场 Demo 失败）
- 预录视频 demo.mp4 放 U 盘
- 展示 samples/sample_report.md 静态研报

## 录制后处理
- 导出 1080p MP4
- 命名：`FinAgent-demo.mp4`
- 上传至 AtomGit 仓库 releases 或附件
