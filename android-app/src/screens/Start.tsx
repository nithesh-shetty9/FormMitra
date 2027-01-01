import React, { useState } from 'react';
import { useApp } from '../context.ts';
import { LANGUAGES } from '../form.ts';
import { Button, Input, Note, Screen } from '../ui.tsx';

export function Welcome() {
  const { go } = useApp();
  return (
    <Screen title="FormMitra">
      <Note text="Speak in your language. Check the English form. Then send it." />
      <Button id="start" label="Start / ಪ್ರಾರಂಭಿಸಿ" onPress={() => go({ name: 'language' })} />
    </Screen>
  );
}

export function LanguagePicker() {
  const { setLanguage, language, session, go } = useApp();
  return (
    <Screen title="Choose your language">
      {LANGUAGES.map((item) => (
        <Button key={item.code} id={`language-${item.code}`} label={`${item.native} · ${item.name}`}
          secondary={item.code !== language}
          onPress={async () => { await setLanguage(item.code); go({ name: session ? 'home' : 'signin' }); }} />
      ))}
    </Screen>
  );
}

export function SignIn() {
  const app = useApp();
  const [server, setServer] = useState(app.server);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const submit = async () => {
    setBusy(true);
    setError('');
    try {
      await app.signIn(server, username.trim(), password);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Sign-in failed.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <Screen title="Sign in">
      <Input testID="server" label="Server address" value={server} onChangeText={setServer} autoCapitalize="none" autoCorrect={false} />
      <Input testID="username" label="Username" value={username} onChangeText={setUsername} autoCapitalize="none" autoCorrect={false} />
      <Input testID="password" label="Password" value={password} onChangeText={setPassword} secureTextEntry />
      {!!error && <Note tone="error" text={error} />}
      <Button id="sign-in" label="Sign in" busy={busy} onPress={submit} />
    </Screen>
  );
}
