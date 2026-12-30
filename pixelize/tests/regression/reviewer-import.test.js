import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { test } from 'node:test';
import { runCommand } from '../../src/pixelize/app/static/js/claude/commands.js';
import { reviewerModule } from '../unit/reviewer-page.js';

const installed = existsSync(new URL('../../src/pixelize/reviewer/static/', import.meta.url));

test('the optional reviewer loads and resolves pictures through the agent commands', { skip: !installed }, async () => {
  const reviewer = await reviewerModule('from-agent');
  reviewer.listenToAgentReviews();

  await assert.rejects(runCommand({ do: 'reviewed', picture: -1 }), /No open picture/);
});
