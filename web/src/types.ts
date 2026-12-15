// Mirrors crawler/models.py. Keep the two in sync.

export type SourceId = 'tokyodev' | 'japandev' | 'gaijinpot';
export type Category =
  | 'backend' | 'frontend' | 'fullstack' | 'mobile' | 'ml' | 'data'
  | 'devops' | 'qa' | 'security' | 'em' | 'product' | 'embedded' | 'other';
export type JapaneseLevel = 'none' | 'basic' | 'N3' | 'N2' | 'N1' | 'unknown';
export type Remote = 'full' | 'partial' | 'none' | 'unknown';

export interface Job {
  id: string;
  title: string;
  company: string;
  companySlug: string;
  category: Category;
  tech: string[];
  japanese: JapaneseLevel;
  salaryMin: number | null;
  salaryMax: number | null;
  remote: Remote;
  applyFromAbroad: boolean | null;
  /** Employer sponsors the work visa (COE) and helps with relocation. */
  visaSupport?: boolean | null;
  city: string | null;
  country: 'JP' | 'VN';
  sources: { source: SourceId; url: string }[];
  postedAt: string | null;
  firstSeen: string;
  lastSeen: string;
  status: 'open' | 'closed';
  closedAt: string | null;
}

export interface Company {
  slug: string;
  name: string;
  logoUrl: string | null;
  openJobs: number;
  categories: Category[];
  tech: string[];
  cities: string[];
  salaryMin: number | null;
  salaryMax: number | null;
}

export interface SourceStatus {
  id: SourceId;
  ok: boolean;
  lastRun: string;
  lastSuccess: string | null;
  jobCount: number;
  consecutiveFailures: number;
  error: string | null;
}

export interface Meta {
  updatedAt: string;
  sources: SourceStatus[];
  history: { date: string; open: number; new: number; closed: number }[];
}

export const SOURCE_NAMES: Record<SourceId, string> = {
  tokyodev: 'TokyoDev',
  japandev: 'Japan Dev',
  gaijinpot: 'GaijinPot',
};

export const CATEGORY_NAMES: Record<Category, string> = {
  backend: 'Backend', frontend: 'Frontend', fullstack: 'Fullstack', mobile: 'Mobile',
  ml: 'ML / AI', data: 'Data', devops: 'DevOps / SRE', qa: 'QA', security: 'Security',
  em: 'Manager', product: 'Product / Design', embedded: 'Robotics / Embedded', other: 'Other',
};

export const JAPANESE_NAMES: Record<JapaneseLevel, string> = {
  none: 'None', basic: 'Basic', N3: 'N3', N2: 'N2', N1: 'N1', unknown: 'Not stated',
};

export const JAPANESE_RANK: Record<JapaneseLevel, number> = {
  none: 0, basic: 1, N3: 2, N2: 3, N1: 4, unknown: 5,
};

export const REMOTE_NAMES: Record<Remote, string> = {
  full: 'Fully remote', partial: 'Partly remote', none: 'Onsite', unknown: 'Remote: not stated',
};
