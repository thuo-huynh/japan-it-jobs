import { useMemo } from 'react';
import type { Company, Job } from './types';
import { CATEGORY_NAMES } from './types';
import { formatYen } from './filters';

/** Companies with at least one job that passes the current filters. */
export function CompaniesTable({ jobs, companies, onPick }: { jobs: Job[]; companies: Company[]; onPick: (slug: string) => void }) {
  const rows = useMemo(() => {
    const bySlug = new Map<string, Job[]>();
    jobs.forEach((j) => bySlug.set(j.companySlug, [...(bySlug.get(j.companySlug) ?? []), j]));
    const info = new Map(companies.map((c) => [c.slug, c]));
    return [...bySlug.entries()]
      .map(([slug, js]) => {
        const salaried = js.filter((j) => j.salaryMin != null || j.salaryMax != null);
        const techCount: Record<string, number> = {};
        js.forEach((j) => j.tech.forEach((t) => (techCount[t] = (techCount[t] ?? 0) + 1)));
        return {
          slug,
          name: info.get(slug)?.name ?? js[0].company,
          n: js.length,
          roles: [...new Set(js.map((j) => CATEGORY_NAMES[j.category]))].join(', '),
          tech: Object.keys(techCount).sort((a, b) => techCount[b] - techCount[a]).slice(0, 5).join(', '),
          cities: [...new Set(js.flatMap((j) => (j.city ? [j.city] : [])))].join(', '),
          lo: salaried.length ? Math.min(...salaried.map((j) => j.salaryMin ?? j.salaryMax!)) : null,
          hi: salaried.length ? Math.max(...salaried.map((j) => j.salaryMax ?? j.salaryMin!)) : null,
        };
      })
      .sort((a, b) => b.n - a.n || a.name.localeCompare(b.name));
  }, [jobs, companies]);

  return (
    <>
      <div className="content-head"><h2>{rows.length.toLocaleString()} companies hiring</h2></div>
      <div className="table-box">
        <table className="t">
          <thead>
            <tr>
              <th scope="col" style={{ width: '26%' }}>Company</th>
              <th scope="col" className="num" style={{ width: '10%' }}>Open jobs</th>
              <th scope="col" style={{ width: '22%' }}>Roles</th>
              <th scope="col" style={{ width: '24%' }}>Tech</th>
              <th scope="col" className="num" style={{ width: '18%' }}>Salary range</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((c) => (
              <tr key={c.slug}>
                <th scope="row">
                  <button className="link inline strong" onClick={() => onPick(c.slug)}>{c.name}</button>
                  <div className="job-src">{c.cities}</div>
                </th>
                <td className="num strong">{c.n}</td>
                <td className="small">{c.roles}</td>
                <td className="small muted">{c.tech}</td>
                <td className="num">{formatYen(c.lo, c.hi)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {rows.length === 0 && <div className="empty">No companies match these filters.</div>}
      </div>
      <p className="note">Click a company to see its jobs. The filters on the left apply here too.</p>
    </>
  );
}
