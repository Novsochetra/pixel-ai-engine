import { cleanup, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { NO_JOB, RUNNING, fakeServer, renderApp } from './render-app';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const sidebarJob = async () =>
  (await screen.findAllByRole('button', { name: /Make a lava dragon/ }))[0]!;

describe('the job status', () => {
  it('shows nothing when no job ran yet', async () => {
    const server = fakeServer(NO_JOB);
    renderApp('/create', server);

    await vi.waitFor(() =>
      expect(server).toHaveBeenCalledWith('/api/jobs/current', expect.anything()),
    );

    expect(screen.queryByRole('progressbar', { name: 'Job progress' })).toBeNull();
  });

  it('shows a running job with its progress', async () => {
    renderApp('/create', fakeServer(RUNNING));

    const card = await sidebarJob();

    expect(within(card).getByText('42%')).toBeTruthy();
    expect(within(card).getByRole('progressbar').getAttribute('aria-valuenow')).toBe('42');
  });

  it("starts a new job's bar fresh, not slid back from the last job's", async () => {
    let current = RUNNING;
    const server = fakeServer(RUNNING);
    server.mockImplementation(async (url: string) =>
      url.startsWith('/api/jobs/')
        ? new Response(JSON.stringify(current), { headers: { 'Content-Type': 'application/json' } })
        : new Response('{}', { status: 404 }),
    );
    renderApp('/create', server);

    const first = within(await sidebarJob()).getByRole('progressbar');
    current = { ...RUNNING, job: { ...RUNNING.job!, id: '20261129-101500' }, progress: 0.1 };

    await vi.waitFor(() => expect(screen.getAllByText('10%').length).toBeGreaterThan(0), {
      timeout: 5000,
    });
    expect(within(await sidebarJob()).getByRole('progressbar')).not.toBe(first);
  });

  it('opens the log and stops the job only after asking', async () => {
    const server = fakeServer(RUNNING);
    renderApp('/create', server);

    await userEvent.click(await sidebarJob());
    const sheet = screen
      .getAllByRole('dialog', { hidden: true })
      .find((dialog) => dialog.hasAttribute('open'))!;

    expect(within(sheet).getByLabelText('Job log').textContent).toContain('turning 2 of 3');
    await userEvent.click(within(sheet).getByRole('button', { name: 'Stop job' }));
    expect(server).not.toHaveBeenCalledWith('/api/jobs/stop', expect.anything());

    await userEvent.click(within(sheet).getByRole('button', { name: 'Stop' }));

    await vi.waitFor(() =>
      expect(server).toHaveBeenCalledWith(
        '/api/jobs/stop',
        expect.objectContaining({ method: 'POST' }),
      ),
    );
  });
});
