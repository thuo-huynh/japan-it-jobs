import { useCallback, useEffect, useState } from 'react';

/** Personal state per job id, kept in this browser only. */
export type Mark = 'star' | 'applied' | 'hidden';
export type Marks = Record<string, Mark>;

const KEY = 'japan-it-jobs:marks:v1';

function load(): Marks {
  try {
    const parsed = JSON.parse(localStorage.getItem(KEY) ?? '{}');
    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
}

export function useMarks() {
  const [marks, setMarks] = useState<Marks>(load);

  useEffect(() => {
    localStorage.setItem(KEY, JSON.stringify(marks));
  }, [marks]);

  /** Clicking the active mark again clears it. */
  const toggle = useCallback((id: string, mark: Mark) => {
    setMarks((prev) => {
      const next = { ...prev };
      if (next[id] === mark) delete next[id];
      else next[id] = mark;
      return next;
    });
  }, []);

  const exportMarks = useCallback(() => {
    const blob = new Blob([JSON.stringify(marks, null, 1)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'japan-it-jobs-marks.json';
    a.click();
    URL.revokeObjectURL(a.href);
  }, [marks]);

  const importMarks = useCallback(async (file: File) => {
    const data = JSON.parse(await file.text());
    const clean: Marks = {};
    for (const [id, m] of Object.entries(data)) {
      if (m === 'star' || m === 'applied' || m === 'hidden') clean[id] = m;
    }
    setMarks((prev) => ({ ...prev, ...clean }));
  }, []);

  return { marks, toggle, exportMarks, importMarks };
}
