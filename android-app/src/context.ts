import { createContext, useContext } from 'react';
import type { Outbox } from '../../mobile-core/src/outbox.ts';
import type { Language } from './form.ts';
import type { Session } from './services/api.ts';

export type Route =
  | { name: 'welcome' | 'language' | 'signin' | 'home' | 'drafts' | 'history' | 'settings' }
  | { name: 'form'; draftId: string; values?: Record<string, string> }
  | { name: 'done'; sent: boolean };

export type App = {
  go: (route: Route) => void;
  outbox: Outbox;
  server: string;
  language: Language;
  session: Session | null;
  online: boolean;
  needsSignIn: boolean;
  setLanguage: (language: Language) => Promise<void>;
  signIn: (server: string, username: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
  sync: () => Promise<boolean>;
};

export const AppContext = createContext<App>(null as unknown as App);
export const useApp = () => useContext(AppContext);
