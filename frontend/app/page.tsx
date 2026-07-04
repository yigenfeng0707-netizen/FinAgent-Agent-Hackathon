'use client';
import { useCallback, useEffect, useState } from 'react';
import useSWR from 'swr';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

const fetcher = (u: string) => fetch(u).then((r) => r.json());

const AGENTS = [
  { id: 'planner', label: '规划 Agent' },
  { id: 'fetcher', label: '抓取 Agent' },
  { id: 'cleaner', label: '清洗 Agent' },
  { id: 'extractor', label: '抽取 Agent' },
  { id: 'calculator', label: '计算 Agent' },
  { id: 'writer', label: '生成 Agent' },
  { id: 'reviewer', label: '复核 Agent' },
] as const;

type AgentStatus = 'pending' | 'running' | 'done';
type Indicator = { name: string; value: number | string; unit?: string; period?: string; confidence?: number };
type ResearchResp = {
  task_id: string;
  report: string;
  indicators: Indicator[];
  review: { consistent: boolean; violations: any[]; indicator_count: number };
  token_used: number;
  errors: string[];
};
type ChartImage = { id: string; title: string; png_base64: string };

function initialPipeline(): Record<string, AgentStatus> {
  return Object.fromEntries(AGENTS.map((a) => [a.id, 'pending']));
}

function parseSSEChunk(
  buffer: string,
  flush = false,
): { events: { event: string; data: string }[]; rest: string } {
  const normalized = buffer.replace(/\r\n/g, '\n');
  const events: { event: string; data: string }[] = [];
  const parts = normalized.split('\n\n');
  const rest = flush ? '' : (parts.pop() ?? '');
  for (const block of parts) {
    if (!block.trim()) continue;
    let event = 'message';
    let data = '';
    for (const line of block.split('\n')) {
      if (line.startsWith('event:')) event = line.slice(6).trim();
      else if (line.startsWith('data:')) data += line.slice(5).trim();
    }
    if (data) events.push({ event, data });
  }
  return { events, rest: flush ? '' : rest };
}

async function fetchResearchSync(query: string): Promise<ResearchResp> {
  const r = await fetch('/api/research', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query }),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export default function Home() {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [data, setData] = useState<ResearchResp | null>(null);
  const [charts, setCharts] = useState<ChartImage[]>([]);
  const [chartsLoading, setChartsLoading] = useState(false);
  const [err, setErr] = useState('');
  const [pipeline, setPipeline] = useState<Record<string, AgentStatus>>(initialPipeline);
  const { data: usage } = useSWR('/api/usage', fetcher, { refreshInterval: 5000 });

  const updateAgent = useCallback((node: string, status: AgentStatus) => {
    setPipeline((prev) => ({ ...prev, [node]: status }));
  }, []);

  useEffect(() => {
    if (!data?.indicators?.length) {
      setCharts([]);
      return;
    }
    let cancelled = false;
    setChartsLoading(true);
    fetch('/api/research/preview/charts', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ indicators: data.indicators }),
    })
      .then(async (r) => {
        if (!r.ok) throw new Error(await r.text());
        return r.json() as Promise<{ charts: ChartImage[] }>;
      })
      .then((j) => {
        if (!cancelled) setCharts(j.charts ?? []);
      })
      .catch(() => {
        if (!cancelled) setCharts([]);
      })
      .finally(() => {
        if (!cancelled) setChartsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [data]);

  async function run() {
    if (!query.trim()) return;
    setLoading(true);
    setErr('');
    setData(null);
    setCharts([]);
    setPipeline(initialPipeline());
    let gotComplete = false;
    try {
      const r = await fetch('/api/research/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
        body: JSON.stringify({ query }),
      });
      if (!r.ok) throw new Error(await r.text());
      const reader = r.body?.getReader();
      if (!reader) throw new Error('浏览器不支持流式响应');
      const decoder = new TextDecoder();
      let buf = '';
      while (true) {
        const { done, value } = await reader.read();
        if (value) buf += decoder.decode(value, { stream: true });
        const { events, rest } = parseSSEChunk(buf, done);
        buf = rest;
        for (const ev of events) {
          if (ev.event === 'progress') {
            const p = JSON.parse(ev.data) as { node: string; status: AgentStatus };
            updateAgent(p.node, p.status);
          } else if (ev.event === 'complete') {
            setData(JSON.parse(ev.data) as ResearchResp);
            setPipeline(Object.fromEntries(AGENTS.map((a) => [a.id, 'done'])));
            gotComplete = true;
          } else if (ev.event === 'error') {
            const e = JSON.parse(ev.data) as { detail: string };
            throw new Error(e.detail);
          }
        }
        if (done) break;
      }
      if (!gotComplete) {
        const fallback = await fetchResearchSync(query);
        setData(fallback);
        setPipeline(Object.fromEntries(AGENTS.map((a) => [a.id, 'done'])));
      }
    } catch (e: any) {
      setErr(e.message || '请求失败');
    } finally {
      setLoading(false);
    }
  }

  async function downloadWord() {
    if (!data) return;
    setDownloading(true);
    try {
      const r = await fetch('/api/research/export/docx', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query,
          task_id: data.task_id,
          report: data.report,
          indicators: data.indicators,
          review: data.review,
        }),
      });
      if (!r.ok) throw new Error(await r.text());
      const blob = await r.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `FinAgent_${query.replace(/[\\/:*?"<>|]/g, '_')}.docx`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e: any) {
      setErr(e.message || '下载失败');
    } finally {
      setDownloading(false);
    }
  }

  const doneCount = AGENTS.filter((a) => pipeline[a.id] === 'done').length;
  const progressPct = loading ? Math.round((doneCount / AGENTS.length) * 100) : data ? 100 : 0;

  return (
    <main className="app">
      <header>
        <h1>FinAgent</h1>
        <span className="badge">金融投研多智能体助理</span>
        <span className="badge" style={{ background: '#6366f1' }}>昇腾 × AtomGit Hackathon</span>
      </header>

      <div className="panel">
        <div className="input-row">
          <input type="text" value={query} placeholder="输入公司或行业，如：宁德时代 / 新能源车"
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && !loading && run()} />
          <button onClick={run} disabled={loading || !query.trim()}>
            {loading ? '生成中…' : '生成研报'}
          </button>
        </div>
        {usage && (
          <div className="metrics">
            <div className="metric"><div className="v">{usage.total.toLocaleString()}</div><div className="l">Token 用量</div></div>
            <div className="metric"><div className="v">{usage.budget.toLocaleString()}</div><div className="l">Token 预算</div></div>
            <div className="metric"><div className="v">{(usage.ratio * 100).toFixed(1)}%</div><div className="l">占用率</div></div>
            <div className="metric"><div className={`v ${usage.total > usage.warn_threshold ? 'warn' : 'ok'}`}>{usage.total > usage.warn_threshold ? '告警' : '正常'}</div><div className="l">预算状态</div></div>
          </div>
        )}
        {err && <p className="errors">错误：{err}</p>}
      </div>

      {(loading || data) && (
        <div className="panel pipeline-panel">
          <div className="pipeline-header">
            <h2>Agent 流水线</h2>
            <span className="pipeline-pct">{progressPct}%</span>
          </div>
          <div className="progress-bar">
            <div className="progress-fill" style={{ width: `${progressPct}%` }} />
          </div>
          <div className="pipeline-steps">
            {AGENTS.map((a, i) => {
              const st = pipeline[a.id];
              return (
                <div key={a.id} className={`pipeline-step ${st}`}>
                  <div className="step-icon">
                    {st === 'done' ? '✓' : st === 'running' ? '●' : i + 1}
                  </div>
                  <div className="step-label">{a.label}</div>
                  <div className="step-status">
                    {st === 'done' ? '已完成' : st === 'running' ? '执行中…' : '等待中'}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {data && (
        <>
          <div className="panel">
            <div className="panel-toolbar">
              <h2 style={{ marginBottom: 0 }}>关键财务指标（{data.indicators.length}）</h2>
              <button className="btn-secondary" onClick={downloadWord} disabled={downloading}>
                {downloading ? '导出中…' : '⬇ 下载 Word 研报'}
              </button>
            </div>
            <div className="indicators pro-table">
              <table>
                <thead><tr><th>指标</th><th>数值</th><th>单位</th><th>周期</th><th>置信度</th></tr></thead>
                <tbody>
                  {data.indicators.map((it, i) => (
                    <tr key={i} className={i % 2 === 1 ? 'alt' : ''}>
                      <td>{it.name}</td><td className="num">{it.value}</td><td>{it.unit || ''}</td>
                      <td>{it.period || ''}</td>
                      <td className={(it.confidence || 1) < 0.6 ? 'warn' : 'ok'}
                        title={(it as Indicator & { confidence_basis?: string }).confidence_basis || ''}>
                        {((it.confidence || 1) * 100).toFixed(0)}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {(chartsLoading || charts.length > 0) && (
              <div className="charts-section">
                <h3>专业图表</h3>
                {chartsLoading && charts.length === 0 && (
                  <p className="charts-loading">图表渲染中…</p>
                )}
                <div className="charts-grid">
                  {charts.map((c) => (
                    <figure key={c.id} className="chart-card">
                      <figcaption>{c.title}</figcaption>
                      <img
                        src={`data:image/png;base64,${c.png_base64}`}
                        alt={c.title}
                        loading="lazy"
                      />
                      <p className="chart-caption">数据来源：FinAgent 自动抽取 · 公开披露信息</p>
                    </figure>
                  ))}
                </div>
              </div>
            )}
            <div style={{ marginTop: 12 }}>
              <strong>复核：</strong>
              <span className={data.review.consistent ? 'ok' : 'err'}>
                {data.review.consistent ? '✓ 数字一致性通过' : `✗ 发现 ${data.review.violations.length} 处不一致`}
              </span>
              {data.errors.length > 0 && <div className="errors" style={{ marginTop: 8 }}>{data.errors.map((e, i) => <div key={i}>· {e}</div>)}</div>}
            </div>
          </div>

          <div className="panel">
            <div className="report">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{data.report}</ReactMarkdown>
            </div>
          </div>
        </>
      )}
    </main>
  );
}
