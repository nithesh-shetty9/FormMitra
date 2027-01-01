import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Switch, Text, View } from 'react-native';
import { useApp } from '../context.ts';
import { emptyValues, ERROR_SPOKEN, FIELDS, maskAadhaar, mergeExtraction, readBackText, validate, type Language, type Values } from '../form.ts';
import { processVoice } from '../services/api.ts';
import { native, requestMicrophone } from '../services/native.ts';
import { Button, Input, Note, Screen, styles } from '../ui.tsx';

const MAX_SECONDS = 120;
const STAGES: Record<string, string> = { transcribing: 'Writing down your words…', translating: 'Translating to English…', extracting: 'Filling the form…' };

export default function FormScreen({ draftId, initial }: { draftId: string; initial?: Values }) {
  const { go, outbox, language, server, session, online, sync } = useApp();
  const [values, setValues] = useState<Values>(() => ({ ...emptyValues(language), ...initial }));
  const [phase, setPhase] = useState<'idle' | 'recording' | 'processing' | 'saving'>('idle');
  const [seconds, setSeconds] = useState(0);
  const [status, setStatus] = useState('');
  const [notes, setNotes] = useState<Record<string, string>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [message, setMessage] = useState<{ text: string; tone: 'error' | 'warn' | 'ok' } | null>(null);
  const [confirmed, setConfirmed] = useState(false);
  const edited = useRef(new Set<string>());
  const dirty = useRef(false);
  const closed = useRef(false);
  const latest = useRef(values);
  const saving = useRef<Promise<unknown>>(Promise.resolve());
  latest.current = values;
  // A draft keeps the language it was started in.
  const spoken = (values.original_language || language) as Language;

  const save = useCallback(() => {
    if (!dirty.current || closed.current) return saving.current;
    dirty.current = false;
    saving.current = saving.current.then(() => outbox.saveDraft(latest.current, draftId))
      .catch(() => setMessage({ text: 'Could not save on this phone.', tone: 'error' }));
    return saving.current;
  }, [outbox, draftId]);

  useEffect(() => {
    const timer = setTimeout(save, 500);
    return () => clearTimeout(timer);
  }, [values, save]);

  useEffect(() => () => { save(); native().stopSpeaking(); native().purgeAudio(); }, [save]);

  const change = (name: string, value: string) => {
    edited.current.add(name);
    dirty.current = true;
    setConfirmed(false);
    setValues((current) => ({ ...current, [name]: value }));
  };

  const fail = (text: string) => {
    setMessage({ text, tone: 'error' });
    native().speak(ERROR_SPOKEN[spoken], spoken).catch(() => {});
  };

  const start = async () => {
    setMessage(null);
    const permission = await requestMicrophone();
    if (permission !== 'granted') {
      fail(permission === 'blocked' ? 'Allow the microphone in the phone settings for this app.' : 'Microphone permission is needed to record.');
      return;
    }
    try {
      native().stopSpeaking();
      await native().startRecording();
      setSeconds(0);
      setPhase('recording');
    } catch {
      fail('The microphone could not be started.');
    }
  };

  const stop = useCallback(async () => {
    setPhase('processing');
    setStatus('Sending your recording…');
    try {
      const recording = await native().stopRecording();
      const result = await processVoice(server, session, recording.uri, spoken, (event) => {
        if (event.event === 'stage') setStatus(STAGES[event.stage ?? ''] ?? '');
        if (event.event === 'transcription') setValues((v) => ({ ...v, original_transcription: event.text ?? '' }));
      });
      dirty.current = true;
      setConfirmed(false);
      setValues((current) => ({
        ...mergeExtraction(current, edited.current, result.fields),
        original_transcription: result.transcription,
        english_translation: result.translation,
      }));
      setNotes(Object.fromEntries(Object.entries(result.fields).map(([k, f]) => [k, f.status === 'needs_review' ? f.note : ''])));
      if (result.warnings.length) setMessage({ text: result.warnings.join(' '), tone: 'warn' });
    } catch (e) {
      fail(e instanceof Error ? e.message : 'Processing failed.');
    } finally {
      await native().purgeAudio();
      setPhase('idle');
    }
  }, [server, session, spoken]);

  useEffect(() => {
    if (phase !== 'recording') return;
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, [phase]);
  useEffect(() => { if (phase === 'recording' && seconds >= MAX_SECONDS) stop(); }, [phase, seconds, stop]);

  const readBack = () => native().speak(readBackText(values, spoken), spoken)
    .catch(() => setMessage({ text: 'This phone has no voice for this language. Install it under Android text-to-speech settings.', tone: 'warn' }));

  const saveNow = async () => {
    dirty.current = true;
    await save();
    setMessage({ text: 'Draft saved on this phone.', tone: 'ok' });
  };

  const submit = async () => {
    const found = validate(values);
    setErrors(found);
    if (Object.keys(found).length) return fail('Please correct the fields marked in red.');
    if (!confirmed) return;
    setPhase('saving');
    try {
      dirty.current = true;
      await save();
      closed.current = true;
      await outbox.submit(draftId, { userConfirmed: confirmed });
    } catch {
      closed.current = false;
      setPhase('idle');
      return fail('Could not save on this phone.');
    }
    const sent = await sync().catch(() => false);
    go({ name: 'done', sent });
  };

  const busy = phase !== 'idle';
  return (
    <Screen title="Your form" onBack={() => { save(); go({ name: 'home' }); }}>
      {phase === 'recording' ? <>
        <Note tone="error" id="recording" text={`● Recording ${seconds}s of ${MAX_SECONDS}s`} />
        <Button id="stop" label="■ Stop" onPress={stop} />
      </> : (
        <Button id="record" label="🎤 Speak" busy={phase === 'processing'} disabled={busy || !online} onPress={start} />
      )}
      {phase === 'processing' && <Note id="processing" text={status} />}
      {message && <Note id="message" tone={message.tone} text={message.text} />}
      {!!values.original_transcription && <View style={styles.card}>
        <Text style={styles.label}>What you said</Text><Note text={maskAadhaar(values.original_transcription)} />
      </View>}
      {!!values.english_translation && <View style={styles.card}>
        <Text style={styles.label}>In English</Text><Note text={maskAadhaar(values.english_translation)} />
      </View>}
      {FIELDS.map((field) => field.options ? (
        <View key={field.name}>
          <Text style={styles.label}>{field.native[spoken]} · {field.label}</Text>
          <View style={{ gap: 6 }}>
            {field.options.map((option) => (
              <Button key={option} id={`${field.name}-${option}`} label={option} disabled={busy}
                secondary={values[field.name] !== option} onPress={() => change(field.name, option)} />
            ))}
          </View>
          {!!notes[field.name] && <Note tone="warn" text={notes[field.name]} />}
        </View>
      ) : (
        <View key={field.name}>
          <Input testID={field.name} label={`${field.native[spoken]} · ${field.label}`} value={values[field.name]}
            keyboardType={field.keyboard} editable={!busy} error={errors[field.name]}
            onChangeText={(text) => change(field.name, text)} />
          {!!notes[field.name] && <Note tone="warn" text={notes[field.name]} />}
        </View>
      ))}
      <Button id="read-back" label="🔊 Read back" secondary disabled={busy} onPress={readBack} />
      <Button id="stop-speaking" label="Stop reading" secondary onPress={() => native().stopSpeaking()} />
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
        <Switch testID="confirm" accessibilityLabel="I have checked these details" value={confirmed} onValueChange={setConfirmed} disabled={busy} />
        <Text style={[styles.label, { flex: 1 }]}>I have checked these details and they are correct.</Text>
      </View>
      <Button id="save-draft" label="Save draft" secondary disabled={busy} onPress={saveNow} />
      <Button id="submit" label="Send form" busy={phase === 'saving'} disabled={busy || !confirmed} onPress={submit} />
    </Screen>
  );
}
