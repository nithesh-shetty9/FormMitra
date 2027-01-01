import React, { useCallback, useEffect, useState } from 'react';
import { Alert, Text, View } from 'react-native';
import type { Pending } from '../../../mobile-core/src/outbox.ts';
import { useApp } from '../context.ts';
import { uuid } from '../data/storage.ts';
import { LANGUAGES, maskAadhaar } from '../form.ts';
import { history } from '../services/api.ts';
import { Button, Note, Screen, styles } from '../ui.tsx';

export function Home() {
  const { go, online, needsSignIn, session, language } = useApp();
  return (
    <Screen title="FormMitra">
      <Note id="network" tone={online ? 'ok' : 'warn'}
        text={online ? 'Online' : 'Offline. You can fill forms by typing; they will be sent later. Voice needs the network.'} />
      {needsSignIn && <>
        <Note tone="warn" text="Please sign in again to send your saved forms." />
        <Button id="sign-in-again" label="Sign in again" onPress={() => go({ name: 'signin' })} />
      </>}
      <Button id="new-form" label="＋ New form" onPress={() => go({ name: 'form', draftId: uuid() })} />
      <Button id="drafts" label="Drafts and unsent" secondary onPress={() => go({ name: 'drafts' })} />
      <Button id="history" label="Submitted forms" secondary onPress={() => go({ name: 'history' })} />
      <Button id="settings" label="Settings" secondary onPress={() => go({ name: 'settings' })} />
      <Note text={`Signed in: ${session?.username}. Language: ${LANGUAGES.find((l) => l.code === language)?.name}.`} />
    </Screen>
  );
}

export function Done({ sent }: { sent: boolean }) {
  const { go } = useApp();
  return (
    <Screen title={sent ? 'Form sent ✓' : 'Form saved ✓'}>
      <Note id="done-status" tone={sent ? 'ok' : 'warn'}
        text={sent ? 'The server has received your form.' : 'Not sent yet. It is kept safely on this phone and will be sent automatically.'} />
      <Button id="home" label="Home" onPress={() => go({ name: 'home' })} />
    </Screen>
  );
}

export function Drafts() {
  const { go, outbox, sync } = useApp();
  const [drafts, setDrafts] = useState<{ id: string; values: Record<string, string> }[]>([]);
  const [pending, setPending] = useState<Pending[]>([]);
  const load = useCallback(async () => {
    setDrafts(await outbox.drafts());
    setPending(await outbox.pending());
  }, [outbox]);
  useEffect(() => { load(); }, [load]);

  const remove = (id: string) => Alert.alert('Delete draft?', 'This cannot be undone.', [
    { text: 'Cancel' },
    { text: 'Delete', style: 'destructive', onPress: () => outbox.deleteDraft(id).then(load) },
  ]);

  return (
    <Screen title="Drafts and unsent" onBack={() => go({ name: 'home' })}>
      {!drafts.length && !pending.length && <Note text="Nothing waiting." />}
      {pending.map((item) => (
        <View key={item.key} style={styles.card}>
          <Text style={styles.label}>{item.values.full_name}</Text>
          <Note tone={item.state === 'failed' ? 'error' : 'warn'}
            text={item.state === 'failed' ? `Rejected by the server (${item.lastError}).` : 'Waiting to be sent.'} />
          {item.state === 'failed' && <Button id="fix" label="Correct it" onPress={async () => {
            const id = await outbox.reopenFailed(item.key);
            const draft = (await outbox.drafts()).find((d) => d.id === id);
            go({ name: 'form', draftId: id, values: draft?.values });
          }} />}
        </View>
      ))}
      {!!pending.length && <Button id="sync-now" label="Send now" onPress={() => sync().catch(() => {}).then(load)} />}
      {drafts.map((draft) => (
        <View key={draft.id} style={styles.card}>
          <Text style={styles.label}>{draft.values.full_name || 'Unnamed draft'}</Text>
          <Button id="open-draft" label="Continue" onPress={() => go({ name: 'form', draftId: draft.id, values: draft.values })} />
          <Button id="delete-draft" label="Delete" secondary onPress={() => remove(draft.id)} />
        </View>
      ))}
    </Screen>
  );
}

type Item = { id: number; full_name: string; created_at: string; address: string | null; english_translation: string };

export function History() {
  const { go, server, session } = useApp();
  const [items, setItems] = useState<Item[] | null>(null);
  const [error, setError] = useState('');
  useEffect(() => {
    history(server, session).then((data) => setItems(data.items), (e) => setError(e.message));
  }, [server, session]);
  return (
    <Screen title="Submitted forms" onBack={() => go({ name: 'home' })}>
      {!!error && <Note tone="error" text={error} />}
      {!items && !error && <Note text="Loading…" />}
      {items?.length === 0 && <Note text="No forms yet." />}
      {items?.map((item) => (
        <View key={item.id} style={styles.card}>
          <Text style={styles.label}>#{item.id} · {maskAadhaar(item.full_name)}</Text>
          <Note text={new Date(item.created_at).toLocaleString()} />
        </View>
      ))}
    </Screen>
  );
}

export function Settings() {
  const { go, signOut, outbox, server } = useApp();
  const [message, setMessage] = useState('');
  const wipe = () => Alert.alert('Delete all forms on this phone?', 'Unsent forms will be lost.', [
    { text: 'Cancel' },
    { text: 'Delete', style: 'destructive', onPress: () => outbox.wipe().then(() => setMessage('Deleted.')) },
  ]);
  return (
    <Screen title="Settings" onBack={() => go({ name: 'home' })}>
      <Note text={`Server: ${server}. Sign out to change it.`} />
      <Note text="Drafts not changed for 30 days are deleted. Sent forms are removed from this phone once the server confirms." />
      <Button id="change-language" label="Change language" onPress={() => go({ name: 'language' })} />
      <Button id="wipe" label="Delete forms on this phone" secondary onPress={wipe} />
      <Button id="sign-out" label="Sign out" secondary onPress={signOut} />
      {!!message && <Note tone="ok" text={message} />}
    </Screen>
  );
}
