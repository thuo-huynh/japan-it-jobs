import type { Category, Job, Remote, SourceId } from './types';
import { JAPANESE_RANK } from './types';
import type { Marks } from './marks';

export type MarkFilter = 'all' | 'star' | 'applied';
export type SortKey = 'newest' | 'salary' | 'company';

export interface Filters {
  q: string;
  cats: Category[];
  tech: string[];
  /** Highest Japanese level allowed, 0 (none) .. 4 (N1). 5 also allows "not stated". */
  jp: number;
  minSalary: number; // ¥M per year
  hideNoSalary: boolean;
  remote: Remote | 'any';
  abroad: boolean;
  visa: boolean;
  cities: string[];
  companies: string[];
  sources: SourceId[];
  newWithin: number; // days, 0 = any
  mark: MarkFilter;
  showHidden: boolean;
  showClosed: boolean;
  sort: SortKey;
}

export const DEFAULT_FILTERS: Filters = {
  q: '', cats: [], tech: [], jp: 5, minSalary: 0, hideNoSalary: false, remote: 'any',
  abroad: false, visa: false, cities: [], companies: [], sources: [], newWithin: 0, mark: 'all',
  showHidden: false, showClosed: false, sort: 'newest',
};

const LIST_KEYS = ['cats', 'tech', 'cities', 'companies', 'sources'] as const;

/** Filters live in the URL query so a filtered view can be bookmarked. */
export function filtersFromQuery(search: string): Filters {
  const p = new URLSearchParams(search);
  const f: Filters = { ...DEFAULT_FILTERS };
  for (const key of LIST_KEYS) {
    const v = p.get(key);
    if (v) (f[key] as string[]) = v.split(',').filter(Boolean);
  }
  f.q = p.get('q') ?? '';
  const num = (k: string, d: number) => (p.has(k) && !Number.isNaN(Number(p.get(k))) ? Number(p.get(k)) : d);
  f.jp = num('jp', f.jp);
  f.minSalary = num('salary', f.minSalary);
  f.newWithin = num('new', f.newWithin);
  f.hideNoSalary = p.get('nosalary') === 'hide';
  f.abroad = p.get('abroad') === '1';
  f.visa = p.get('visa') === '1';
  f.showHidden = p.get('hidden') === '1';
  f.showClosed = p.get('closed') === '1';
  const remote = p.get('remote');
  if (remote === 'full' || remote === 'partial' || remote === 'none') f.remote = remote;
  const mark = p.get('mark');
  if (mark === 'star' || mark === 'applied') f.mark = mark;
  const sort = p.get('sort');
  if (sort === 'salary' || sort === 'company') f.sort = sort;
  return f;
}

export function filtersToQuery(f: Filters): string {
  const p = new URLSearchParams();
  if (f.q) p.set('q', f.q);
  for (const key of LIST_KEYS) if (f[key].length) p.set(key, f[key].join(','));
  if (f.jp !== DEFAULT_FILTERS.jp) p.set('jp', String(f.jp));
  if (f.minSalary) p.set('salary', String(f.minSalary));
  if (f.hideNoSalary) p.set('nosalary', 'hide');
  if (f.remote !== 'any') p.set('remote', f.remote);
  if (f.abroad) p.set('abroad', '1');
  if (f.visa) p.set('visa', '1');
  if (f.newWithin) p.set('new', String(f.newWithin));
  if (f.mark !== 'all') p.set('mark', f.mark);
  if (f.showHidden) p.set('hidden', '1');
  if (f.showClosed) p.set('closed', '1');
  if (f.sort !== 'newest') p.set('sort', f.sort);
  const s = p.toString();
  return s ? `?${s}` : '';
}

export function daysSince(isoDate: string, today: Date): number {
  const d = new Date(`${isoDate}T00:00:00+09:00`);
  return Math.floor((today.getTime() - d.getTime()) / 86_400_000);
}

export function applyFilters(jobs: Job[], f: Filters, marks: Marks, today: Date): Job[] {
  const q = f.q.trim().toLowerCase();
  const out = jobs.filter((j) => {
    if (!f.showClosed && j.status !== 'open') return false;
    const m = marks[j.id];
    if (!f.showHidden && m === 'hidden') return false;
    if (f.mark === 'star' && m !== 'star') return false;
    if (f.mark === 'applied' && m !== 'applied') return false;
    if (q && !`${j.title} ${j.company} ${j.tech.join(' ')}`.toLowerCase().includes(q)) return false;
    if (f.cats.length && !f.cats.includes(j.category)) return false;
    if (f.tech.length && !f.tech.some((t) => j.tech.includes(t))) return false;
    if (JAPANESE_RANK[j.japanese] > f.jp) return false;
    if (j.salaryMax == null && j.salaryMin == null) {
      if (f.hideNoSalary) return false;
    } else if (f.minSalary && (j.salaryMax ?? j.salaryMin ?? 0) < f.minSalary * 1_000_000) {
      return false;
    }
    if (f.remote !== 'any' && j.remote !== f.remote) return false;
    if (f.abroad && j.applyFromAbroad !== true) return false;
    if (f.visa && j.visaSupport !== true) return false;
    if (f.cities.length && !(j.city && f.cities.includes(j.city))) return false;
    if (f.companies.length && !f.companies.includes(j.companySlug)) return false;
    if (f.sources.length && !j.sources.some((s) => f.sources.includes(s.source))) return false;
    if (f.newWithin && daysSince(j.firstSeen, today) >= f.newWithin) return false;
    return true;
  });
  const salary = (j: Job) => j.salaryMax ?? j.salaryMin ?? -1;
  out.sort((a, b) => {
    if (f.sort === 'salary') return salary(b) - salary(a);
    if (f.sort === 'company') return a.company.localeCompare(b.company) || a.title.localeCompare(b.title);
    return b.firstSeen.localeCompare(a.firstSeen) || a.company.localeCompare(b.company);
  });
  return out;
}

export function formatYen(min: number | null, max: number | null): string {
  const m = (v: number) => `¥${(v / 1_000_000).toFixed(v % 1_000_000 ? 1 : 0)}M`;
  if (min == null && max == null) return 'Not disclosed';
  if (min != null && max != null && min !== max) return `${m(min)} – ${m(max)}`;
  return m((min ?? max)!);
}
