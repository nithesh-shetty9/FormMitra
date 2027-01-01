/**
 * Drives the real screens with the real outbox and SQLite. The Android pieces
 * (microphone, speech, SQLCipher, Keystore) are replaced; CI tests those on a device.
 */
import React from 'react';
import { NativeModules, PermissionsAndroid } from 'react-native';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import App from '../src/App';
import { maskAadhaar, mergeExtraction, readBackText, emptyValues, validate } from '../src/form';
import { normaliseServer } from '../src/services/api';

jest.mock('react-native-safe-area-context', () => require('react-native-safe-area-context/jest/mock').default);
jest.mock('@op-engineering/op-sqlite', () => {
  const { DatabaseSync } = process.getBuiltinModule('node:sqlite');
  let sqlite: any;
  const execute = async (sql: string, params: any[] = []) => ({ rows: sqlite.prepare(sql).all(...params) });
  return {
    __reset: () => { sqlite = new DatabaseSync(':memory:'); },
    open: () => ({
      execute,
      transaction: async (work: any) => {
        sqlite.exec('BEGIN');
        try { await work({ execute }); sqlite.exec('COMMIT'); } catch (e) { sqlite.exec('ROLLBACK'); throw e; }
      },
    }),
  };
});
jest.mock('react-native-keychain', () => {
  const store = new Map<string, string>();
  return {
    __store: store,
    getGenericPassword: async ({ service }: any) => (store.has(service) ? { password: store.get(service) } : false),
    setGenericPassword: async (_: string, value: string, { service }: any) => { store.set(service, value); return true; },
    resetGenericPassword: async ({ service }: any) => store.delete(service),
  };
});

const posted: any[] = [];
let networkUp = true;
const reply = (status: number, body: unknown) => new Response(JSON.stringify(body), { status });

beforeEach(() => {
  jest.requireMock('@op-engineering/op-sqlite').__reset();
  jest.requireMock('react-native-keychain').__store.clear();
  posted.length = 0;
  networkUp = true;
  globalThis.crypto ??= require('node:crypto').webcrypto;
  NativeModules.FormMitra = {
    isOnline: async () => true, startRecording: jest.fn(async () => {}), purgeAudio: jest.fn(async () => {}),
    stopRecording: jest.fn(), speak: jest.fn(async () => {}), stopSpeaking: jest.fn(),
  };
  globalThis.fetch = jest.fn(async (url: any, init: any) => {
    if (String(url).endsWith('/auth/status')) return reply(200, { auth_required: true });
    if (String(url).endsWith('/auth/login')) return reply(200, { token: 't0ken', username: 'asha' });
    if (!networkUp) throw new TypeError('offline');
    posted.push({ body: JSON.parse(init.body), headers: init.headers });
    return reply(201, { id: 1 });
  }) as typeof fetch;
});

const press = async (id: string) => act(async () => { fireEvent.press(screen.getByTestId(id)); });

async function signIn() {
  render(<App />);
  await waitFor(() => screen.getByTestId('start'));
  await press('start');
  await press('language-kn');
  fireEvent.changeText(screen.getByTestId('username'), 'asha');
  fireEvent.changeText(screen.getByTestId('password'), 'a-long-password');
  await press('sign-in');
  await waitFor(() => screen.getByTestId('new-form'));
}

test('sends a form only after confirmation, with the sign-in token', async () => {
  await signIn();
  await press('new-form');
  fireEvent.changeText(screen.getByTestId('full_name'), 'Test Person');
  await press('submit');
  expect(posted).toHaveLength(0);
  await act(async () => { fireEvent(screen.getByTestId('confirm'), 'valueChange', true); });
  await press('submit');
  await waitFor(() => screen.getByTestId('done-status'));
  expect(posted).toHaveLength(1);
  expect(posted[0].body.full_name).toBe('Test Person');
  expect(posted[0].headers.Authorization).toBe('Bearer t0ken');
  screen.unmount();
});

test('editing after confirming requires confirming again', async () => {
  await signIn();
  await press('new-form');
  await act(async () => { fireEvent(screen.getByTestId('confirm'), 'valueChange', true); });
  fireEvent.changeText(screen.getByTestId('full_name'), 'Changed');
  expect(screen.getByTestId('confirm').props.value).toBe(false);
  screen.unmount();
});

test('keeps an unsent form while offline', async () => {
  await signIn();
  networkUp = false;
  await press('new-form');
  fireEvent.changeText(screen.getByTestId('full_name'), 'Offline Person');
  await act(async () => { fireEvent(screen.getByTestId('confirm'), 'valueChange', true); });
  await press('submit');
  await waitFor(() => screen.getByText(/Not sent yet/));
  await press('home');
  await press('drafts');
  await waitFor(() => screen.getByText('Offline Person'));
  screen.unmount();
});

test('explains a refused microphone permission', async () => {
  jest.spyOn(PermissionsAndroid, 'request').mockResolvedValue('denied');
  await signIn();
  await press('new-form');
  await press('record');
  expect(screen.getByText('Microphone permission is needed to record.')).toBeTruthy();
  expect(NativeModules.FormMitra.startRecording).not.toHaveBeenCalled();
  screen.unmount();
});

test('form rules', () => {
  const values = { ...emptyValues('kn'), full_name: 'Typed', phone_number: '9876543210' };
  const merged = mergeExtraction(values, new Set(['full_name']), {
    full_name: { value: 'Heard', status: 'confident', note: '' }, city: { value: '', status: 'missing', note: '' },
    crop: { value: 'Paddy', status: 'needs_review', note: '' },
  });
  expect([merged.full_name, merged.crop, merged.city]).toEqual(['Typed', 'Paddy', '']);
  expect(validate({ ...values, date_of_birth: '1999-02-30' })).toHaveProperty('date_of_birth');
  expect(validate(values)).toEqual({});
  expect(readBackText(values, 'kn')).toContain('9 8 7 6 5 4 3 2 1 0');
  expect(maskAadhaar('id 2345 6789 0123')).toBe('id XXXX XXXX 0123');
  expect(() => normaliseServer('http://example.com')).toThrow('https');
});
