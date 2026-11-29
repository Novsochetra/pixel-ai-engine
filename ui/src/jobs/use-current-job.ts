import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { fetchCurrentJob, stopJob, type JobView } from './jobs-client';

export const CURRENT_JOB = ['jobs', 'current'];
const RUNNING_POLL_MS = 2000;
const IDLE_POLL_MS = 10000;

// A running job is asked about often, so its progress moves; an idle server rarely, to see a job
// started from the terminal.
export function useCurrentJob() {
  return useQuery({
    queryKey: CURRENT_JOB,
    queryFn: fetchCurrentJob,

    refetchInterval: (query) =>
      query.state.data?.job?.status === 'running' ? RUNNING_POLL_MS : IDLE_POLL_MS,
  });
}

// A poll sent just before a job started can answer after it, with the job before; it is cancelled,
// so the job a POST answered with stays on screen until the next poll.
export function useShowJob() {
  const client = useQueryClient();

  return async (view: JobView) => {
    await client.cancelQueries({ queryKey: CURRENT_JOB });
    client.setQueryData(CURRENT_JOB, view);
  };
}

export function useStopJob() {
  const showJob = useShowJob();

  return useMutation({ mutationFn: stopJob, onSuccess: showJob });
}
