import { useEffect, useMemo, useState } from 'react';
import type { Company, Job, Meta } from './types';
import { SOURCE_NAMES } from './types';
import { applyFilters, filtersFromQuery, filtersToQuery, type Filters } from './filters';
import { useMarks } from './marks';
import { FiltersPanel } from './FiltersPanel';
import { JobsTable } from './JobsTable';
import { CompaniesTable } from './CompaniesTable';
import { Trends } from './Trends';

type Tab = 'jobs' | 'companies' | 'trends';

interface Data {
  jobs: Job[];
  companies: Company[];
  meta: Meta;
}

async function loadData(): Promise<Data> {
  const get = async <T,>(name: string): Promise<T> => {
    const res = await fetch(`./data/${name}`, { cache: 'no-cache' });
    if (!res.ok) throw new Error(`${name}: HTTP ${res.status}`);
    return res.json();
  };
  const [jobs, companies, meta] = await Promise.all([
    get<Job[]>('jobs.json'), get<Company[]>('companies.json'), get<Meta>('meta.json'),
  ]);
  return { jobs, companies, meta };
}

function tabFromHash(): Tab {
  const h = window.location.hash.slice(1);
  return h === 'companies' || h === 'trends' ? h : 'jobs';
}

export function App() {
  const [data, setData] = useState<Data | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [filters, setFilters] = useState<Filters>(() => filtersFromQuery(window.location.search));
  const [tab, setTab] = useState<Tab>(tabFromHash);
  const { marks, toggle, exportMarks, importMarks } = useMarks();
  const today = useMemo(() => new Date(), []);

  useEffect(() => {
    loadData().then(setData, (e: Error) => setError(e.message));
  }, []);

  useEffect(() => {
    const url = `${window.location.pathname}${filtersToQuery(filters)}${tab === 'jobs' ? '' : `#${tab}`}`;
    window.history.replaceState(null, '', url);
  }, [filters, tab]);

  const filtered = useMemo(
    () => (data ? applyFilters(data.jobs, filters, marks, today) : []),
    [data, filters, marks, today],
  );

  if (error) return <div className="state">Could not load data: {error}</div>;
  if (!data) return <div className="state">Loading jobs…</div>;

  const open = data.jobs.filter((j) => j.status === 'open');
  const newToday = open.filter((j) => j.firstSeen === data.meta.history.at(-1)?.date).length;
  const stale = data.meta.sources.filter((s) => !s.ok);

  const pickCompany = (slug: string) => {
    setFilters({ ...filters, companies: [slug] });
    setTab('jobs');
  };

  return (
    <div className="app">
      <header className="top">
        <div className="top-inner">
          <div className="brand">
            <div className="logo" aria-hidden="true">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="2">
                <rect x="3" y="7" width="18" height="13" rx="2" />
                <path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
              </svg>
            </div>
            <div>
              <h1>Japan IT Jobs</h1>
              <div className="sub">
                {data.meta.updatedAt ? `Updated ${formatUpdated(data.meta.updatedAt)}` : 'Waiting for the first crawl'} · daily at 06:00 ICT
              </div>
            </div>
          </div>
          <div className="stats">
            <Stat value={open.length} label="open jobs" />
            <Stat value={newToday} label="new today" accent />
            <Stat value={data.companies.length} label="companies hiring" />
          </div>
        </div>
      </header>

      <div className="container">
        {stale.length > 0 && (
          <div className="banner" role="status">
            {stale.map((s) => (
              <span key={s.id}>
                {SOURCE_NAMES[s.id]} is stale: last good crawl {s.lastSuccess ?? 'never'}. Its {s.jobCount} jobs are kept from that run.
              </span>
            ))}
          </div>
        )}
        <nav className="tabs" aria-label="Views">
          {(['jobs', 'companies', 'trends'] as const).map((t) => (
            <button key={t} className={tab === t ? 'tab on' : 'tab'} onClick={() => setTab(t)} aria-current={tab === t}>
              {t === 'jobs' ? 'Jobs' : t === 'companies' ? 'Companies' : 'Trends'}
            </button>
          ))}
        </nav>
      </div>

      <main className="container layout">
        <FiltersPanel
          jobs={data.jobs}
          companies={data.companies}
          filters={filters}
          setFilters={setFilters}
          onExport={exportMarks}
          onImport={importMarks}
        />
        <section className="content">
          {tab === 'jobs' && (
            <JobsTable jobs={filtered} marks={marks} toggle={toggle} today={today} filters={filters} setFilters={setFilters} onCompany={pickCompany} />
          )}
          {tab === 'companies' && <CompaniesTable jobs={filtered} companies={data.companies} onPick={pickCompany} />}
          {tab === 'trends' && <Trends jobs={filtered} meta={data.meta} />}
        </section>
      </main>
    </div>
  );
}

function Stat({ value, label, accent }: { value: number; label: string; accent?: boolean }) {
  return (
    <div>
      <div className={accent ? 'stat-value accent' : 'stat-value'}>{value.toLocaleString()}</div>
      <div className="stat-label">{label}</div>
    </div>
  );
}

function formatUpdated(iso: string): string {
  const d = new Date(iso);
  return Number.isNaN(d.getTime())
    ? iso
    : d.toLocaleString(undefined, { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
}
