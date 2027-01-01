// Secrets live in the Android Keystore (through react-native-keychain) and
// forms live in a SQLCipher database whose random key never leaves the device.
import { open } from '@op-engineering/op-sqlite';
import * as Keychain from 'react-native-keychain';
import type { Database, Row, Tx } from '../../../mobile-core/src/outbox.ts';

export async function readSecret(name: string): Promise<string | null> {
  const found = await Keychain.getGenericPassword({ service: `formmitra.${name}` });
  return found ? found.password : null;
}

export async function writeSecret(name: string, value: string | null): Promise<void> {
  const service = `formmitra.${name}`;
  if (value === null) await Keychain.resetGenericPassword({ service });
  else if (!(await Keychain.setGenericPassword(name, value, { service }))) throw new Error('Secure storage failed.');
}

export function randomHex(bytes: number): string {
  return Array.from(crypto.getRandomValues(new Uint8Array(bytes)), (b) => b.toString(16).padStart(2, '0')).join('');
}

export function uuid(): string {
  const hex = randomHex(16).split('');
  hex[12] = '4';
  hex[16] = '89ab'[parseInt(hex[16], 16) % 4];
  const s = hex.join('');
  return `${s.slice(0, 8)}-${s.slice(8, 12)}-${s.slice(12, 16)}-${s.slice(16, 20)}-${s.slice(20)}`;
}

export async function openEncryptedDatabase(): Promise<Database> {
  let key = await readSecret('database-key');
  if (!key) {
    key = randomHex(32);
    await writeSecret('database-key', key);
  }
  const sqlite = open({ name: 'formmitra.db', encryptionKey: key });

  // One operation at a time, so nothing can slip into an open transaction.
  let queue: Promise<unknown> = Promise.resolve();
  const exclusive = <T>(work: () => Promise<T>): Promise<T> => {
    const next = queue.then(work, work);
    queue = next.catch(() => {});
    return next;
  };
  const wrap = (execute: typeof sqlite.execute): Tx => ({
    async run(sql, params = []) { await execute(sql, params); },
    async all(sql, params = []) { return (await execute(sql, params)).rows as Row[]; },
  });
  const direct = wrap(sqlite.execute);
  return {
    run: (sql, params) => exclusive(() => direct.run(sql, params)),
    all: (sql, params) => exclusive(() => direct.all(sql, params)),
    transaction: <T>(work: (tx: Tx) => Promise<T>) => exclusive(async () => {
      let result!: T;
      await sqlite.transaction(async (tx) => { result = await work(wrap(tx.execute)); });
      return result;
    }),
  };
}
