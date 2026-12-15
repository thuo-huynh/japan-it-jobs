import type { Job } from './types';
import { CATEGORY_NAMES, JAPANESE_NAMES, REMOTE_NAMES, SOURCE_NAMES } from './types';
import { daysSince, formatYen, type Filters, type SortKey } from './filters';
import type { Mark, Marks } from './marks';

interface Props {
  jobs: Job[];
  marks: Marks;
  toggle: (id: string, mark: Mark) => void;
  today: Date;
  filters: Filters;
  setFilters: (f: Filters) => void;
  onCompany: (slug: string) => void;
}

const PAGE = 100;

export function JobsTable({ jobs, marks, toggle, today, filters, setFilters, onCompany }: Props) {
  const shown = jobs.slice(0, PAGE);
  return (
    <>
      <div className="content-head">
        <h2>{jobs.length.toLocaleString()} jobs</h2>
        <label className="sort">
          Sort by{' '}
          <select value={filters.sort} onChange={(e) => setFilters({ ...filters, sort: e.target.value as SortKey })}>
            <option value="newest">Newest</option>
            <option value="salary">Highest salary</option>
            <option value="company">Company</option>
          </select>
        </label>
      </div>
      <div className="table-box">
        <table className="t jobs">
          <thead>
            <tr>
              <th scope="col" style={{ width: '32%' }}>Job</th>
              <th scope="col" style={{ width: '20%' }}>Tech</th>
              <th scope="col" style={{ width: '9%' }}>Japanese</th>
              <th scope="col" className="num" style={{ width: '13%' }}>Salary / yr</th>
              <th scope="col" style={{ width: '14%' }}>Work</th>
              <th scope="col" className="num" style={{ width: '12%' }}>Track</th>
            </tr>
          </thead>
          <tbody>
            {shown.map((j) => {
              const age = daysSince(j.firstSeen, today);
              const mark = marks[j.id];
              return (
                <tr key={j.id} className={j.status === 'closed' || mark === 'hidden' ? 'dim' : undefined}>
                  <td>
                    <div className="job-title">
                      <a href={j.sources[0]?.url} target="_blank" rel="noreferrer">{j.title}</a>
                      {age <= 0 && j.status === 'open' && <span className="badge">NEW</span>}
                      {j.status === 'closed' && <span className="badge closed">CLOSED</span>}
                    </div>
                    <div className="job-sub">
                      <button className="link inline" onClick={() => onCompany(j.companySlug)}>{j.company}</button>
                      {' · '}{CATEGORY_NAMES[j.category]}{' · '}
                      {age <= 0 ? 'first seen today' : `first seen ${age}d ago`}
                    </div>
                    <div className="job-src">
                      via{' '}
                      {j.sources.map((s, i) => (
                        <span key={s.url}>{i > 0 && ', '}<a href={s.url} target="_blank" rel="noreferrer">{SOURCE_NAMES[s.source]}</a></span>
                      ))}
                    </div>
                  </td>
                  <td>
                    <div className="tags">{j.tech.map((t) => <span key={t} className="tag">{t}</span>)}</div>
                  </td>
                  <td className="strong">{JAPANESE_NAMES[j.japanese]}</td>
                  <td className="num">{formatYen(j.salaryMin, j.salaryMax)}</td>
                  <td>
                    <div className="work">
                      {j.city ?? 'Japan'}
                      <span>{REMOTE_NAMES[j.remote]}</span>
                      {j.applyFromAbroad != null && <span>{j.applyFromAbroad ? 'Apply from abroad' : 'Japan residents only'}</span>}
                      {j.visaSupport === true && <span className="visa">Visa sponsor</span>}
                      {j.visaSupport === false && <span>No visa sponsorship</span>}
                    </div>
                  </td>
                  <td className="num">
                    <div className="track">
                      <button className={mark === 'star' ? 'icon on' : 'icon'} aria-label="Star" aria-pressed={mark === 'star'} onClick={() => toggle(j.id, 'star')}>
                        <svg width="18" height="18" viewBox="0 0 24 24" fill={mark === 'star' ? '#D7402B' : 'none'} stroke="#B3301B" strokeWidth="2" aria-hidden="true">
                          <path d="M12 3l2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3 6.4 20.2l1.1-6.2L3 9.6l6.2-.9z" />
                        </svg>
                      </button>
                      <button className={mark === 'applied' ? 'pill on' : 'pill'} aria-pressed={mark === 'applied'} onClick={() => toggle(j.id, 'applied')}>
                        {mark === 'applied' ? 'Applied' : 'Apply?'}
                      </button>
                      <button className="icon" aria-label={mark === 'hidden' ? 'Unhide' : 'Hide'} title={mark === 'hidden' ? 'Unhide' : 'Hide'} onClick={() => toggle(j.id, 'hidden')}>
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#5B5F69" strokeWidth="2" aria-hidden="true">
                          {mark === 'hidden'
                            ? <><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" /></>
                            : <><path d="M3 3l18 18" /><path d="M10.6 5.1A10 10 0 0 1 12 5c6.5 0 10 7 10 7a17 17 0 0 1-3.2 4.1M6.6 6.6C3.8 8.4 2 12 2 12s3.5 7 10 7a9.8 9.8 0 0 0 5.4-1.6" /></>}
                        </svg>
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {jobs.length === 0 && <div className="empty">No jobs match these filters.</div>}
        {jobs.length > PAGE && <div className="empty">Showing the first {PAGE}. Narrow the filters to see the rest.</div>}
      </div>
    </>
  );
}
