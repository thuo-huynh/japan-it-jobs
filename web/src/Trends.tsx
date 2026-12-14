import { useMemo } from 'react';
import type { Category, Job, Meta } from './types';
import { CATEGORY_NAMES } from './types';

function median(values: number[]): number | null {
  if (!values.length) return null;
  const v = [...values].sort((a, b) => a - b);
  const mid = Math.floor(v.length / 2);
  return v.length % 2 ? v[mid] : (v[mid - 1] + v[mid]) / 2;
}

export function Trends({ jobs, meta }: { jobs: Job[]; meta: Meta }) {
  const { techBars, catBars } = useMemo(() => {
    const tc: Record<string, number> = {};
    jobs.forEach((j) => j.tech.forEach((t) => (tc[t] = (tc[t] ?? 0) + 1)));
    const techTop = Object.keys(tc).sort((a, b) => tc[b] - tc[a]).slice(0, 12);
    const cc: Partial<Record<Category, Job[]>> = {};
    jobs.forEach((j) => (cc[j.category] = [...(cc[j.category] ?? []), j]));
    const cats = (Object.keys(cc) as Category[]).sort((a, b) => cc[b]!.length - cc[a]!.length);
    return {
      techBars: techTop.map((t) => ({ label: t, n: tc[t] })),
      catBars: cats.map((c) => {
        const js = cc[c]!;
        const mids = js.filter((j) => j.salaryMin != null && j.salaryMax != null).map((j) => (j.salaryMin! + j.salaryMax!) / 2);
        const med = median(mids);
        return { label: CATEGORY_NAMES[c], n: js.length, med: med == null ? '–' : `¥${(med / 1e6).toFixed(1)}M` };
      }),
    };
  }, [jobs]);

  return (
    <div className="trends">
      <div className="card">
        <h2>Most requested tech</h2>
        <p className="muted small">Jobs mentioning each technology, current filters</p>
        <Bars rows={techBars} color="#D7402B" />
      </div>
      <div className="card">
        <h2>Jobs by role</h2>
        <p className="muted small">Count, and median of salary midpoints where disclosed</p>
        <Bars rows={catBars} color="#16181D" extra />
      </div>
      <div className="card wide">
        <h2>Open and new jobs per day</h2>
        <p className="muted small">All sources, last {meta.history.length} day{meta.history.length === 1 ? '' : 's'} (filters do not apply)</p>
        <HistoryChart history={meta.history} />
      </div>
    </div>
  );
}

function Bars({ rows, color, extra }: { rows: { label: string; n: number; med?: string }[]; color: string; extra?: boolean }) {
  const max = Math.max(1, ...rows.map((r) => r.n));
  if (!rows.length) return <div className="empty">No data for these filters.</div>;
  return (
    <div className="bars">
      {rows.map((r) => (
        <div key={r.label} className="bar-row">
          <span className="bar-label">{r.label}</span>
          <div className="bar-track"><div className="bar" style={{ width: `${(r.n / max) * 100}%`, background: color }} /></div>
          <span className="bar-n">{r.n}</span>
          {extra && <span className="bar-extra">{r.med}</span>}
        </div>
      ))}
    </div>
  );
}

function HistoryChart({ history }: { history: Meta['history'] }) {
  if (history.length < 2) {
    return <div className="empty">The chart fills in after the daily bot has run for a few days.</div>;
  }
  const W = 760, H = 220, L = 44, R = 16, T = 28, B = 28;
  const maxY = Math.max(...history.map((h) => h.open), 1);
  const x = (i: number) => L + (i / (history.length - 1)) * (W - L - R);
  const y = (v: number) => T + (1 - v / maxY) * (H - T - B);
  const line = (key: 'open' | 'new') => history.map((h, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(h[key]).toFixed(1)}`).join(' ');
  const ticks = [0, 0.5, 1].map((p) => Math.round(maxY * p));
  const last = history[history.length - 1];
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="chart" role="img" aria-label={`Open jobs per day, now ${last.open}`}>
      {ticks.map((t) => (
        <g key={t}>
          <line x1={L} x2={W - R} y1={y(t)} y2={y(t)} stroke="#EEEBE3" />
          <text x={L - 8} y={y(t) + 4} textAnchor="end" fontSize="11" fill="#5B5F69">{t}</text>
        </g>
      ))}
      <text x={L} y={H - 8} fontSize="11" fill="#5B5F69">{history[0].date}</text>
      <text x={W - R} y={H - 8} fontSize="11" fill="#5B5F69" textAnchor="end">{last.date}</text>
      <path d={line('open')} fill="none" stroke="#16181D" strokeWidth="2" />
      <path d={line('new')} fill="none" stroke="#D7402B" strokeWidth="2" />
      <text x={W - R} y={y(last.open) - 8} textAnchor="end" fontSize="12" fontWeight="600" fill="#16181D">open {last.open}</text>
      <text x={W - R} y={y(last.new) - 8} textAnchor="end" fontSize="12" fontWeight="600" fill="#B3301B">new {last.new}</text>
    </svg>
  );
}
