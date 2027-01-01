// Offline drafts and an exactly-once submission outbox. No React Native or Node
// imports: the app supplies the database (SQLCipher) and the network (fetch).

export type Row = Record<string, unknown>;

export interface Tx {
  run(sql: string, params?: (string | number | null)[]): Promise<void>;
  all(sql: string, params?: (string | number | null)[]): Promise<Row[]>;
}

export interface Database extends Tx {
  /** Commits if work resolves and rolls back if it rejects. */
  transaction<T>(work: (tx: Tx) => Promise<T>): Promise<T>;
}

export type Values = Record<string, string>;

export interface Pending {
  key: string;
  values: Values;
  state: 'pending' | 'failed';
  attempts: number;
  lastError: string | null;
}

export interface SyncResult {
  sent: number;
  retrying: number;
  failed: number;
  needsSignIn: boolean;
}

export interface Options {
  baseUrl: string;
  fetch: typeof fetch;
  /** Must be cryptographically random UUIDs. */
  uuid: () => string;
  now?: () => number;
  random?: () => number;
  timeoutMs?: number;
  /** Adds the sign-in header to every request. */
  headers?: () => Promise<Record<string, string>>;
  /** For development only: permits http://localhost and the Android emulator host. */
  allowInsecureLocalhost?: boolean;
}

const BASE_DELAY_MS = 5_000;
const MAX_DELAY_MS = 15 * 60_000;

export function retryDelay(attempts: number, random: number): number {
  const ceiling = Math.min(BASE_DELAY_MS * 2 ** (attempts - 1), MAX_DELAY_MS);
  return Math.round(ceiling / 2 + (ceiling / 2) * random);
}

export class Outbox {
  private db: Database;
  private options: Options;
  private running: Promise<SyncResult> | null = null;

  constructor(db: Database, options: Options) {
    const secure = options.baseUrl.startsWith('https://');
    const local = /^http:\/\/(localhost|127\.0\.0\.1|10\.0\.2\.2)(:\d+)?(\/|$)/.test(options.baseUrl);
    if (!secure && !(options.allowInsecureLocalhost && local)) {
      throw new Error('The server address must use HTTPS.');
    }
    this.db = db;
    this.options = options;
  }

  async init(): Promise<void> {
    await this.db.run(
      'CREATE TABLE IF NOT EXISTS drafts (id TEXT PRIMARY KEY, payload TEXT NOT NULL, updated_at INTEGER NOT NULL)');
    await this.db.run(
      `CREATE TABLE IF NOT EXISTS outbox (idempotency_key TEXT PRIMARY KEY, payload TEXT NOT NULL,
        state TEXT NOT NULL DEFAULT 'pending', attempts INTEGER NOT NULL DEFAULT 0,
        next_attempt_at INTEGER NOT NULL DEFAULT 0, last_error TEXT, created_at INTEGER NOT NULL)`);
  }

  private now(): number {
    return (this.options.now ?? Date.now)();
  }

  async saveDraft(values: Values, id: string = this.options.uuid()): Promise<string> {
    await this.db.run(
      `INSERT INTO drafts (id, payload, updated_at) VALUES (?, ?, ?)
       ON CONFLICT(id) DO UPDATE SET payload = excluded.payload, updated_at = excluded.updated_at`,
      [id, JSON.stringify(values), this.now()]);
    return id;
  }

  async drafts(): Promise<{ id: string; values: Values }[]> {
    const rows = await this.db.all('SELECT id, payload FROM drafts ORDER BY updated_at DESC');
    return rows.map((r) => ({ id: String(r.id), values: JSON.parse(String(r.payload)) }));
  }

  async deleteDraft(id: string): Promise<void> {
    await this.db.run('DELETE FROM drafts WHERE id = ?', [id]);
  }

  /** Deletes drafts untouched for longer than maxAgeMs. Queued forms are kept. */
  async purgeDrafts(maxAgeMs: number): Promise<void> {
    await this.db.run('DELETE FROM drafts WHERE updated_at < ?', [this.now() - maxAgeMs]);
  }

  /** Removes all local personal data. */
  async wipe(): Promise<void> {
    await this.db.transaction(async (tx) => {
      await tx.run('DELETE FROM drafts');
      await tx.run('DELETE FROM outbox');
    });
  }

  /** Moves a draft to the outbox in one transaction. Call only after the user confirms. */
  async submit(draftId: string, confirmation: { userConfirmed: boolean }): Promise<string> {
    if (confirmation.userConfirmed !== true) throw new Error('The user must confirm before submitting.');
    return this.db.transaction(async (tx) => {
      const [draft] = await tx.all('SELECT payload FROM drafts WHERE id = ?', [draftId]);
      if (!draft) throw new Error('Draft not found.');
      const key = this.options.uuid();
      await tx.run('INSERT INTO outbox (idempotency_key, payload, created_at) VALUES (?, ?, ?)',
        [key, String(draft.payload), this.now()]);
      await tx.run('DELETE FROM drafts WHERE id = ?', [draftId]);
      return key;
    });
  }

  async pending(): Promise<Pending[]> {
    const rows = await this.db.all('SELECT * FROM outbox ORDER BY created_at');
    return rows.map((r) => ({
      key: String(r.idempotency_key),
      values: JSON.parse(String(r.payload)),
      state: r.state as Pending['state'],
      attempts: Number(r.attempts),
      lastError: r.last_error === null ? null : String(r.last_error),
    }));
  }

  /** A rejected form goes back to drafts so the user can correct it. */
  async reopenFailed(key: string): Promise<string> {
    return this.db.transaction(async (tx) => {
      const [row] = await tx.all("SELECT payload FROM outbox WHERE idempotency_key = ? AND state = 'failed'", [key]);
      if (!row) throw new Error('Failed submission not found.');
      const id = this.options.uuid();
      await tx.run('INSERT INTO drafts (id, payload, updated_at) VALUES (?, ?, ?)',
        [id, String(row.payload), this.now()]);
      await tx.run('DELETE FROM outbox WHERE idempotency_key = ?', [key]);
      return id;
    });
  }

  /** Sends every due item. Overlapping calls share one run. */
  sync(): Promise<SyncResult> {
    this.running ??= this.sendDue().finally(() => { this.running = null; });
    return this.running;
  }

  private async sendDue(): Promise<SyncResult> {
    const result: SyncResult = { sent: 0, retrying: 0, failed: 0, needsSignIn: false };
    const due = await this.db.all(
      "SELECT * FROM outbox WHERE state = 'pending' AND next_attempt_at <= ? ORDER BY created_at", [this.now()]);
    for (const row of due) {
      const key = String(row.idempotency_key);
      const status = await this.post(key, JSON.parse(String(row.payload)));
      if (status === 200 || status === 201) {
        // Confirmed by the server, so personal data leaves the device.
        await this.db.run('DELETE FROM outbox WHERE idempotency_key = ?', [key]);
        result.sent += 1;
      } else if (status === 401 || status === 403) {
        result.needsSignIn = true;
        break;
      } else if (status >= 400 && status < 500 && status !== 408 && status !== 425 && status !== 429) {
        // Only the status is kept: error bodies could repeat personal data.
        await this.db.run("UPDATE outbox SET state = 'failed', last_error = ? WHERE idempotency_key = ?",
          [`HTTP ${status}`, key]);
        result.failed += 1;
      } else {
        const attempts = Number(row.attempts) + 1;
        const next = this.now() + retryDelay(attempts, (this.options.random ?? Math.random)());
        await this.db.run(
          'UPDATE outbox SET attempts = ?, next_attempt_at = ?, last_error = ? WHERE idempotency_key = ?',
          [attempts, next, status ? `HTTP ${status}` : 'network', key]);
        result.retrying += 1;
      }
    }
    return result;
  }

  /** Returns the HTTP status, or 0 when no response arrived. */
  private async post(key: string, values: Values): Promise<number> {
    const abort = new AbortController();
    const timer = setTimeout(() => abort.abort(), this.options.timeoutMs ?? 20_000);
    try {
      const response = await this.options.fetch(`${this.options.baseUrl.replace(/\/$/, '')}/api/v1/submissions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...(await this.options.headers?.()) },
        body: JSON.stringify({ ...values, idempotency_key: key }),
        signal: abort.signal,
      });
      return response.status;
    } catch {
      return 0;
    } finally {
      clearTimeout(timer);
    }
  }
}
