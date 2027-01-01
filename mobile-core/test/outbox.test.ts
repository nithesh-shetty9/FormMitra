import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { Outbox, retryDelay } from '../src/outbox.ts';
import { openDatabase } from './db.ts';

const values = { original_language: 'kn', full_name: 'Test Person' };
const path = () => join(mkdtempSync(join(tmpdir(), 'outbox-')), 'forms.db');

async function setup(statuses: number[], file = path()) {
  const clock = { now: 1_000 };
  const keys: string[] = [];
  const db = openDatabase(file);
  const outbox = new Outbox(db, {
    baseUrl: 'https://example.test',
    uuid: randomUUID,
    now: () => clock.now,
    random: () => 1,
    fetch: (async (_url, init) => {
      keys.push(JSON.parse(String(init?.body)).idempotency_key);
      const status = statuses.shift() ?? 201;
      if (status === 0) throw new TypeError('offline');
      return new Response(null, { status });
    }) as typeof fetch,
  });
  await outbox.init();
  return { outbox, db, clock, keys, file };
}

const queue = async (outbox: Outbox) => outbox.submit(await outbox.saveDraft(values), { userConfirmed: true });

test('requires HTTPS', () => {
  const db = openDatabase(path());
  const options = { uuid: randomUUID, fetch };
  assert.throws(() => new Outbox(db, { ...options, baseUrl: 'http://example.test' }), /HTTPS/);
  assert.throws(() => new Outbox(db, { ...options, baseUrl: 'http://localhost.evil.test', allowInsecureLocalhost: true }));
});

test('never submits without confirmation', async () => {
  const { outbox } = await setup([]);
  const id = await outbox.saveDraft(values);
  await assert.rejects(outbox.submit(id, { userConfirmed: false }));
  assert.equal((await outbox.pending()).length, 0);
  assert.equal((await outbox.drafts()).length, 1);
});

test('a failed move to the outbox keeps the draft', async () => {
  const { outbox, db } = await setup([]);
  const id = await outbox.saveDraft(values);
  await db.run("CREATE TRIGGER fail BEFORE DELETE ON drafts BEGIN SELECT RAISE(ABORT, 'crash'); END");
  await assert.rejects(outbox.submit(id, { userConfirmed: true }), /crash/);
  assert.equal((await outbox.pending()).length, 0);
  assert.equal((await outbox.drafts()).length, 1);
});

test('drafts and pending forms survive a restart', async () => {
  const first = await setup([]);
  await first.outbox.saveDraft(values);
  await queue(first.outbox);
  first.db.close();
  const second = await setup([], first.file);
  assert.equal((await second.outbox.drafts()).length, 1);
  assert.equal((await second.outbox.pending()).length, 1);
});

test('retries with backoff using the same key, then deletes the local copy', async () => {
  const { outbox, clock, keys } = await setup([0, 503, 201]);
  const key = await queue(outbox);
  assert.equal((await outbox.sync()).retrying, 1);
  assert.equal((await outbox.sync()).retrying, 0); // not due yet
  clock.now += 5_000;
  assert.equal((await outbox.sync()).retrying, 1);
  clock.now += 9_999;
  assert.equal((await outbox.sync()).sent, 0);
  clock.now += 1;
  assert.equal((await outbox.sync()).sent, 1);
  assert.deepEqual(keys, [key, key, key]);
  assert.equal((await outbox.pending()).length, 0);
});

test('overlapping syncs send once', async () => {
  const { outbox, keys } = await setup([]);
  await queue(outbox);
  await Promise.all([outbox.sync(), outbox.sync()]);
  assert.equal(keys.length, 1);
});

test('a rejected form is kept and can be corrected', async () => {
  const { outbox } = await setup([422]);
  const key = await queue(outbox);
  assert.equal((await outbox.sync()).failed, 1);
  assert.equal((await outbox.pending())[0].lastError, 'HTTP 422');
  await outbox.reopenFailed(key);
  assert.equal((await outbox.pending()).length, 0);
  assert.deepEqual((await outbox.drafts())[0].values, values);
});

test('an expired session keeps everything pending', async () => {
  const { outbox, keys } = await setup([401]);
  await queue(outbox);
  await queue(outbox);
  assert.equal((await outbox.sync()).needsSignIn, true);
  assert.equal(keys.length, 1);
  assert.equal((await outbox.pending()).filter((p) => p.state === 'pending').length, 2);
});

test('backoff is capped', () => {
  assert.equal(retryDelay(1, 1), 5_000);
  assert.equal(retryDelay(40, 1), 900_000);
  assert.equal(retryDelay(40, 0), 450_000);
});
