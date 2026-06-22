'use client';
import { useState } from 'react';
import useSWR from 'swr';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

const fetcher = (u: string) => fetch(u).then((r) => r.json());

type Indicator = { name: string; value: number | string; unit?: string; period?: string; confidence?: number };
type ResearchResp = {
  task_id: string;
  report: string;
  indicators: Indicator[];
  review: { consistent: boolean; violations: any[]; indicator_count: number };
  token_used: number;
  errors: string[];
};

export default function Home() {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState<ResearchResp | null>(null);
  const [err, setErr] = useState('');
  const { data: usage } = useSWR('/api/usage', fetcher, { refreshInterval: 5000 });

  async function run() {
    if (!query.trim()) return;
    setLoading(true); setErr(''); setData(null);
    try {
      const r = await fetch('/api/research', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query }),
      });
      if (!r.ok) throw new Error(await r.text());
      setData(await r.json());
    } catch (e: any) {
      setErr(e.message || '请求失败');
    } finally { setLoading(false); }
  }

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
            onKeyDown={(e) => e.key === 'Enter' && run()} />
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

      {loading && <div className="panel load">多 Agent 流水线执行中：规划 → 抓取 → 清洗 → 抽取 → 计算 → 生成 → 复核 …</div>}

      {data && (
        <>
          <div className="panel">
            <h2 style={{ marginBottom: 8 }}>关键财务指标（{data.indicators.length}）</h2>
            <div className="indicators">
              <table>
                <thead><tr><th>指标</th><th>数值</th><th>单位</th><th>周期</th><th>置信度</th></tr></thead>
                <tbody>
                  {data.indicators.map((it, i) => (
                    <tr key={i}>
                      <td>{it.name}</td><td>{it.value}</td><td>{it.unit || ''}</td>
                      <td>{it.period || ''}</td>
                      <td className={(it.confidence || 1) < 0.6 ? 'warn' : 'ok'}>
                        {((it.confidence || 1) * 100).toFixed(0)}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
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
