// Needs a running backend on a disposable database: FORMMITRA_URL=http://127.0.0.1:8000
import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import { test } from 'node:test';
import { Outbox } from '../src/outbox.ts';
import { openDatabase } from './db.ts';

const url = process.env.FORMMITRA_URL;

test('a lost response does not create a second application', { skip: !url }, async () => {
  const total = async () => (await (await fetch(`${url}/api/v1/submissions`)).json()).total as number;
  const before = await total();
  const statuses: number[] = [];
  let now = 0;
  const outbox = new Outbox(openDatabase(':memory:'), {
    baseUrl: url!, uuid: randomUUID, allowInsecureLocalhost: true, now: () => now,
    fetch: (async (input, init) => {
      const response = await fetch(input, init);
      statuses.push(response.status);
      if (statuses.length === 1) throw new TypeError('connection dropped after the server saved');
      return response;
    }) as typeof fetch,
  });
  await outbox.init();
  const draft = await outbox.saveDraft({ original_language: 'kn', full_name: 'Test Person', land_area_acres: '2.5' });
  await outbox.submit(draft, { userConfirmed: true });
  assert.equal((await outbox.sync()).retrying, 1);
  now = 60_000;
  assert.equal((await outbox.sync()).sent, 1);
  assert.deepEqual(statuses, [201, 200]);
  assert.equal(await total(), before + 1);
});
