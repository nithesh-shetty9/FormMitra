import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { ActivityIndicator, Alert, AppState, BackHandler, StatusBar, View } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { Outbox, type Database } from '../../mobile-core/src/outbox.ts';
import { AppContext, type App as AppApi, type Route } from './context.ts';
import { openEncryptedDatabase, readSecret, uuid, writeSecret } from './data/storage.ts';
import type { Language } from './form.ts';
import FormScreen from './screens/FormScreen.tsx';
import { Done, Drafts, History, Home, Settings } from './screens/Main.tsx';
import { LanguagePicker, SignIn, Welcome } from './screens/Start.tsx';
import * as api from './services/api.ts';
import { native, onConnectivity } from './services/native.ts';
import { colors, Note, Screen } from './ui.tsx';

const DEFAULT_SERVER = 'http://127.0.0.1:8000';
const DRAFT_RETENTION_MS = 30 * 24 * 60 * 60 * 1000;

type Boot = { db: Database; server: string; language: Language; session: api.Session | null; first: boolean };

export default function App() {
  const [boot, setBoot] = useState<Boot | null>(null);
  const [failed, setFailed] = useState(false);
  const [route, setRoute] = useState<Route>({ name: 'welcome' });
  const [online, setOnline] = useState(true);
  const [needsSignIn, setNeedsSignIn] = useState(false);
  const sessionRef = useRef<api.Session | null>(null);

  useEffect(() => {
    (async () => {
      await native().purgeAudio();
      const db = await openEncryptedDatabase();
      const server = (await readSecret('server')) ?? DEFAULT_SERVER;
      const language = (await readSecret('language')) as Language | null;
      const stored = await readSecret('session');
      const session: api.Session | null = stored ? JSON.parse(stored) : null;
      const outbox = new Outbox(db, { baseUrl: server, uuid, fetch, allowInsecureLocalhost: true });
      await outbox.init();
      await outbox.purgeDrafts(DRAFT_RETENTION_MS);
      sessionRef.current = session;
      setBoot({ db, server, language: language ?? 'kn', session, first: !language });
      setRoute({ name: !language ? 'welcome' : session ? 'home' : 'signin' });
      setOnline(await native().isOnline());
      console.log('FormMitra: secure storage ready');
    })().catch(() => setFailed(true));
    const subscription = onConnectivity(setOnline);
    return () => subscription.remove();
  }, []);

  const outbox = useMemo(() => boot && new Outbox(boot.db, {
    baseUrl: boot.server,
    uuid,
    fetch,
    allowInsecureLocalhost: true,
    headers: async (): Promise<Record<string, string>> =>
      sessionRef.current?.token ? { Authorization: `Bearer ${sessionRef.current.token}` } : {},
  }), [boot?.db, boot?.server]);

  const sync = useCallback(async () => {
    if (!outbox || !sessionRef.current) return false;
    const result = await outbox.sync();
    if (result.needsSignIn) setNeedsSignIn(true);
    return result.sent > 0 && result.retrying === 0 && result.failed === 0;
  }, [outbox]);

  // Send queued forms on start, on reconnect, on return to the app and periodically.
  useEffect(() => {
    sync().catch(() => {});
    const timer = setInterval(() => sync().catch(() => {}), 30_000);
    const subscription = AppState.addEventListener('change', (state) => {
      if (state === 'active') sync().catch(() => {});
    });
    return () => { clearInterval(timer); subscription.remove(); };
  }, [sync, online, boot?.session]);

  useEffect(() => {
    const subscription = BackHandler.addEventListener('hardwareBackPress', () => {
      if (['home', 'welcome', 'signin'].includes(route.name)) return false;
      setRoute({ name: boot?.session ? 'home' : 'signin' });
      return true;
    });
    return () => subscription.remove();
  }, [route.name, boot?.session]);

  if (failed) {
    return <Screen title="FormMitra"><Note tone="error" text="Secure storage could not be opened. Restart the app. Your saved forms have not been deleted." /></Screen>;
  }
  if (!boot || !outbox) return <View style={{ flex: 1, justifyContent: 'center' }}><ActivityIndicator size="large" color={colors.primary} /></View>;

  const value: AppApi = {
    go: setRoute,
    outbox,
    server: boot.server,
    language: boot.language,
    session: boot.session,
    online,
    needsSignIn,
    sync,
    async setLanguage(language) {
      await writeSecret('language', language);
      setBoot({ ...boot, language, first: false });
    },
    async signIn(serverInput, username, password) {
      const server = api.normaliseServer(serverInput);
      const required = await api.authRequired(server);
      const session = required ? await api.signIn(server, username, password) : { token: '', username: 'local' };
      // Forms queued by one account or server must never be sent under another.
      const owner = `${server}|${session.username}`;
      const previous = await readSecret('owner');
      const held = (await outbox.drafts()).length + (await outbox.pending()).length;
      if (previous && previous !== owner && held) {
        const remove = await new Promise<boolean>((resolve) => Alert.alert(
          'Forms from another account', `Delete ${held} unsent form(s) belonging to the previous account?`,
          [{ text: 'Cancel', onPress: () => resolve(false) }, { text: 'Delete', style: 'destructive', onPress: () => resolve(true) }],
          { cancelable: false }));
        if (!remove) return;
        await outbox.wipe();
      }
      await writeSecret('owner', owner);
      await writeSecret('server', server);
      await writeSecret('session', JSON.stringify(session));
      sessionRef.current = session;
      setNeedsSignIn(false);
      setBoot({ ...boot, server, session });
      setRoute({ name: 'home' });
    },
    async signOut() {
      const session = sessionRef.current;
      if (session?.token) await api.signOut(boot.server, session).catch(() => {});
      await writeSecret('session', null);
      sessionRef.current = null;
      setBoot({ ...boot, session: null });
      setRoute({ name: 'signin' });
    },
  };

  const screen = {
    welcome: <Welcome />,
    language: <LanguagePicker />,
    signin: <SignIn />,
    home: <Home />,
    form: route.name === 'form' ? <FormScreen key={route.draftId} draftId={route.draftId} initial={route.values} /> : null,
    drafts: <Drafts />,
    history: <History />,
    settings: <Settings />,
    done: route.name === 'done' ? <Done sent={route.sent} /> : null,
  }[route.name];

  return (
    <AppContext.Provider value={value}>
      <SafeAreaProvider>
        <StatusBar barStyle="dark-content" />
        <SafeAreaView style={{ flex: 1, backgroundColor: colors.bg }}>{screen}</SafeAreaView>
      </SafeAreaProvider>
    </AppContext.Provider>
  );
}
