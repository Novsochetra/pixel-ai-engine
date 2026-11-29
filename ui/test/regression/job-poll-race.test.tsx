import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { renderHook } from '@testing-library/react';
import type { ReactNode } from 'react';
import { describe, expect, it } from 'vitest';
import type { JobView } from '@/jobs/jobs-client';
import { CURRENT_JOB, useShowJob } from '@/jobs/use-current-job';
import { RUNNING } from '../integration/render-app';

const OLD: JobView = {
  ...RUNNING,
  job: { ...RUNNING.job!, id: '20261128-133756', status: 'done', endedAt: '2026-11-28T06:57:37Z' },
  progress: null,
};

const NEW: JobView = {
  ...RUNNING,
  job: { ...RUNNING.job!, id: '20261129-101500' },
  progress: null,
};

// A poll sent just before Generate answered after it, with the job before. The sidebar went back
// to "Done" and Generate was offered again while the new job ran.
describe('a new job', () => {
  it('stays on screen when a poll sent before it answers late', async () => {
    const client = new QueryClient();
    const wrapper = ({ children }: { children: ReactNode }) => (
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    );
    let answer: (view: JobView) => void = () => {};
    const poll = client
      .fetchQuery({
        queryKey: CURRENT_JOB,
        queryFn: () => new Promise<JobView>((resolve) => (answer = resolve)),
      })
      .catch(() => null);

    const { result } = renderHook(() => useShowJob(), { wrapper });
    await result.current(NEW);
    answer(OLD);
    await poll;

    expect(client.getQueryData(CURRENT_JOB)).toEqual(NEW);
  });
});
