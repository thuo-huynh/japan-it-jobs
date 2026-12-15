import { useMemo, useRef, useState, type ReactNode } from 'react';
import type { Category, Company, Job, Remote, SourceId } from './types';
import { CATEGORY_NAMES, SOURCE_NAMES } from './types';
import { DEFAULT_FILTERS, type Filters, type MarkFilter } from './filters';

interface Props {
  jobs: Job[];
  companies: Company[];
  filters: Filters;
  setFilters: (f: Filters) => void;
  onExport: () => void;
  onImport: (file: File) => Promise<void>;
}

function toggleIn<T>(list: T[], v: T): T[] {
  return list.includes(v) ? list.filter((x) => x !== v) : [...list, v];
}

export function FiltersPanel({ jobs, companies, filters: f, setFilters, onExport, onImport }: Props) {
  const set = (patch: Partial<Filters>) => setFilters({ ...f, ...patch });
  const [techQuery, setTechQuery] = useState('');
  const [companyQuery, setCompanyQuery] = useState('');
  const fileRef = useRef<HTMLInputElement>(null);

  // Options come from the data, most common first.
  const { techs, cities, cats, sources } = useMemo(() => {
    const count = (vals: string[]) => {
      const c: Record<string, number> = {};
      vals.forEach((v) => (c[v] = (c[v] ?? 0) + 1));
      return Object.keys(c).sort((a, b) => c[b] - c[a]);
    };
    const open = jobs.filter((j) => j.status === 'open');
    return {
      techs: count(open.flatMap((j) => j.tech)),
      cities: count(open.flatMap((j) => (j.city ? [j.city] : []))),
      cats: count(open.map((j) => j.category)) as Category[],
      sources: count(open.flatMap((j) => j.sources.map((s) => s.source))) as SourceId[],
    };
  }, [jobs]);

  const techShown = techQuery
    ? techs.filter((t) => t.toLowerCase().includes(techQuery.toLowerCase()))
    : techs.slice(0, 16);
  const companyShown = companyQuery
    ? companies.filter((c) => c.name.toLowerCase().includes(companyQuery.toLowerCase())).slice(0, 12)
    : [];
  const selectedCompanies = companies.filter((c) => f.companies.includes(c.slug));

  return (
    <aside className="panel" aria-label="Filters">
      <div className="panel-head">
        <h2>Filters</h2>
        <button className="link" onClick={() => setFilters({ ...DEFAULT_FILTERS, sort: f.sort })}>Reset</button>
      </div>

      <div className="preset">
        <div className="preset-title">Moving from Vietnam?</div>
        <p>Jobs you can apply to from abroad where the company sponsors your visa (COE) and helps you relocate.</p>
        {f.abroad && f.visa ? (
          <button className="chip on" onClick={() => set({ abroad: false, visa: false })}>Showing these jobs ×</button>
        ) : (
          <button className="chip" onClick={() => set({ abroad: true, visa: true })}>Show only these jobs</button>
        )}
      </div>

      <Group label="Search" htmlFor="q">
        <input id="q" className="input" value={f.q} onChange={(e) => set({ q: e.target.value })} placeholder="Title, company, tech" />
      </Group>

      <Group label="Role">
        <div className="chips">
          {cats.map((c) => (
            <Chip key={c} on={f.cats.includes(c)} onClick={() => set({ cats: toggleIn(f.cats, c) })}>{CATEGORY_NAMES[c]}</Chip>
          ))}
        </div>
      </Group>

      <Group label="Tech stack">
        <input className="input small" value={techQuery} onChange={(e) => setTechQuery(e.target.value)} placeholder="Find a technology" aria-label="Find a technology" />
        <div className="chips">
          {[...new Set([...f.tech, ...techShown])].map((t) => (
            <Chip key={t} square on={f.tech.includes(t)} onClick={() => set({ tech: toggleIn(f.tech, t) })}>{t}</Chip>
          ))}
        </div>
      </Group>

      <Group label="Japanese required, at most" htmlFor="jp">
        <select id="jp" className="input" value={f.jp} onChange={(e) => set({ jp: Number(e.target.value) })}>
          <option value={5}>Any, including not stated</option>
          <option value={4}>Up to N1</option>
          <option value={3}>Up to N2</option>
          <option value={2}>Up to N3</option>
          <option value={1}>Basic only</option>
          <option value={0}>No Japanese</option>
        </select>
      </Group>

      <Group label={`Min salary: ${f.minSalary ? `¥${f.minSalary}M+` : 'any'}`} htmlFor="salary">
        <input id="salary" type="range" min={0} max={20} step={1} value={f.minSalary} onChange={(e) => set({ minSalary: Number(e.target.value) })} />
        <Check checked={f.hideNoSalary} onChange={(v) => set({ hideNoSalary: v })}>Hide jobs without salary</Check>
      </Group>

      <Group label="Remote">
        <div className="chips">
          {(['any', 'full', 'partial', 'none'] as (Remote | 'any')[]).map((r) => (
            <Chip key={r} on={f.remote === r} onClick={() => set({ remote: r })}>
              {r === 'any' ? 'Any' : r === 'full' ? 'Full' : r === 'partial' ? 'Partial' : 'Onsite'}
            </Chip>
          ))}
        </div>
        <Check checked={f.abroad} onChange={(v) => set({ abroad: v })}>Apply from abroad only</Check>
        <Check checked={f.visa} onChange={(v) => set({ visa: v })}>Visa sponsorship / relocation</Check>
      </Group>

      {cities.length > 0 && (
        <Group label="City">
          <div className="chips">
            {cities.map((c) => (
              <Chip key={c} on={f.cities.includes(c)} onClick={() => set({ cities: toggleIn(f.cities, c) })}>{c}</Chip>
            ))}
          </div>
        </Group>
      )}

      <Group label="Company" htmlFor="company">
        <input id="company" className="input small" value={companyQuery} onChange={(e) => setCompanyQuery(e.target.value)} placeholder="Find a company" />
        <div className="chips">
          {selectedCompanies.map((c) => (
            <Chip key={c.slug} on onClick={() => set({ companies: toggleIn(f.companies, c.slug) })}>{c.name} ×</Chip>
          ))}
          {companyShown.filter((c) => !f.companies.includes(c.slug)).map((c) => (
            <Chip key={c.slug} on={false} onClick={() => { set({ companies: [...f.companies, c.slug] }); setCompanyQuery(''); }}>
              {c.name} ({c.openJobs})
            </Chip>
          ))}
        </div>
      </Group>

      <Group label="First seen">
        <div className="chips">
          {[[0, 'Any time'], [1, 'Today'], [7, '7 days'], [30, '30 days']].map(([d, l]) => (
            <Chip key={d} on={f.newWithin === d} onClick={() => set({ newWithin: d as number })}>{l}</Chip>
          ))}
        </div>
      </Group>

      <Group label="Source">
        <div className="chips">
          {sources.map((s) => (
            <Chip key={s} on={f.sources.includes(s)} onClick={() => set({ sources: toggleIn(f.sources, s) })}>{SOURCE_NAMES[s]}</Chip>
          ))}
        </div>
      </Group>

      <Group label="My list">
        <div className="chips">
          {([['all', 'All'], ['star', 'Starred'], ['applied', 'Applied']] as [MarkFilter, string][]).map(([m, l]) => (
            <Chip key={m} on={f.mark === m} onClick={() => set({ mark: m })}>{l}</Chip>
          ))}
        </div>
        <Check checked={f.showHidden} onChange={(v) => set({ showHidden: v })}>Show hidden jobs</Check>
        <Check checked={f.showClosed} onChange={(v) => set({ showClosed: v })}>Show closed jobs</Check>
        <div className="row-buttons">
          <button className="link" onClick={onExport}>Export my list</button>
          <button className="link" onClick={() => fileRef.current?.click()}>Import</button>
          <input
            ref={fileRef} type="file" accept="application/json" hidden
            onChange={(e) => { const file = e.target.files?.[0]; if (file) onImport(file).catch(() => alert('Not a valid export file')); e.target.value = ''; }}
          />
        </div>
      </Group>
    </aside>
  );
}

function Group({ label, htmlFor, children }: { label: string; htmlFor?: string; children: ReactNode }) {
  return (
    <div className="group">
      {htmlFor ? <label className="group-label" htmlFor={htmlFor}>{label}</label> : <div className="group-label">{label}</div>}
      {children}
    </div>
  );
}

function Chip({ on, square, onClick, children }: { on: boolean; square?: boolean; onClick: () => void; children: ReactNode }) {
  return (
    <button className={`chip${square ? ' square' : ''}${on ? ' on' : ''}`} aria-pressed={on} onClick={onClick}>
      {children}
    </button>
  );
}

function Check({ checked, onChange, children }: { checked: boolean; onChange: (v: boolean) => void; children: ReactNode }) {
  return (
    <label className="check">
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} /> {children}
    </label>
  );
}
