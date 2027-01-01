// Test adapter over Node's SQLite. This is NOT encrypted; the app must use SQLCipher.
import { DatabaseSync } from 'node:sqlite';
import type { Database, Row, Tx } from '../src/outbox.ts';

export function openDatabase(path: string): Database & { close(): void } {
  const sqlite = new DatabaseSync(path);
  const db: Database & { close(): void } = {
    async run(sql: string, params: (string | number | null)[] = []) { sqlite.prepare(sql).run(...params); },
    async all(sql: string, params: (string | number | null)[] = []) { return sqlite.prepare(sql).all(...params) as Row[]; },
    async transaction<T>(work: (tx: Tx) => Promise<T>) {
      sqlite.exec('BEGIN IMMEDIATE');
      try {
        const value = await work(db);
        sqlite.exec('COMMIT');
        return value;
      } catch (error) {
        sqlite.exec('ROLLBACK');
        throw error;
      }
    },
    close() { sqlite.close(); },
  };
  return db;
}
