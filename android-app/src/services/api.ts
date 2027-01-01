import type { Extracted, Language } from '../form.ts';

export type Session = { token: string; username: string };

export class ApiError extends Error {
  status: number;
  constructor(message: string, status = 0) {
    super(message);
    this.status = status;
  }
}

export type VoiceResult = { transcription: string; translation: string; fields: Extracted; warnings: string[] };

export function normaliseServer(input: string): string {
  const url = input.trim().replace(/\/+$/, '');
  if (/^https:\/\/[^\s/]+/.test(url) || /^http:\/\/(localhost|127\.0\.0\.1|10\.0\.2\.2)(:\d+)?$/.test(url)) return url;
  throw new ApiError('The server address must start with https://');
}

const authHeader = (session: Session | null): Record<string, string> =>
  session?.token ? { Authorization: `Bearer ${session.token}` } : {};

async function request(server: string, path: string, session: Session | null, body?: unknown) {
  const abort = new AbortController();
  const timer = setTimeout(() => abort.abort(), 20_000);
  let response: Response;
  try {
    response = await fetch(`${server}/api/v1${path}`, {
      method: body === undefined ? 'GET' : 'POST',
      headers: { 'Content-Type': 'application/json', ...authHeader(session) },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: abort.signal,
    });
  } catch {
    throw new ApiError('Cannot reach the server.');
  } finally {
    clearTimeout(timer);
  }
  const data = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(data?.error?.message ?? `Request failed (${response.status}).`, response.status);
  return data;
}

export const authRequired = async (server: string): Promise<boolean> =>
  (await request(server, '/auth/status', null)).auth_required;

export async function signIn(server: string, username: string, password: string): Promise<Session> {
  const data = await request(server, '/auth/login', null, { username, password });
  return { token: data.token, username: data.username };
}

export const signOut = (server: string, session: Session) => request(server, '/auth/logout', session, {});

export const history = (server: string, session: Session | null) => request(server, '/submissions?limit=50', session);

/** Uploads one recording and reports progress from newline-delimited JSON. */
export function processVoice(
  server: string,
  session: Session | null,
  uri: string,
  language: Language,
  onEvent: (event: { event: string; stage?: string; text?: string }) => void,
): Promise<VoiceResult> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    let read = 0;
    let settled = false;
    const consume = (finished: boolean) => {
      if (xhr.status !== 200 || settled) return;
      const end = finished ? xhr.responseText.length : xhr.responseText.lastIndexOf('\n') + 1;
      if (end <= read) return;
      const lines = xhr.responseText.slice(read, end).split('\n');
      read = end;
      for (const line of lines.filter((l) => l.trim())) {
        try {
          const event = JSON.parse(line);
          if (event.event === 'result') { settled = true; resolve(event.data); }
          else if (event.event === 'error') { settled = true; reject(new ApiError(event.error.message, 500)); }
          else onEvent(event);
        } catch {
          settled = true;
          reject(new ApiError('The server sent an unreadable reply.'));
        }
      }
    };
    xhr.open('POST', `${server}/api/v1/voice/process?stream=true`);
    for (const [name, value] of Object.entries(authHeader(session))) xhr.setRequestHeader(name, value);
    xhr.timeout = 10 * 60_000;
    xhr.onprogress = () => consume(false);
    xhr.onerror = () => reject(new ApiError('Cannot reach the server.'));
    xhr.ontimeout = () => reject(new ApiError('The server took too long to respond.'));
    xhr.onload = () => {
      if (xhr.status !== 200) {
        let message = `Request failed (${xhr.status}).`;
        try { message = JSON.parse(xhr.responseText).error.message; } catch {}
        reject(new ApiError(message, xhr.status));
        return;
      }
      consume(true);
      if (!settled) reject(new ApiError('The server stopped before finishing.'));
    };
    const form = new FormData();
    form.append('audio', { uri, name: 'recording.wav', type: 'audio/wav' } as unknown as Blob);
    form.append('language', language);
    xhr.send(form);
  });
}
