import React from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, TextInput, TextInputProps, View } from 'react-native';

export const colors = { primary: '#3730a3', text: '#0f172a', muted: '#475569', border: '#cbd5e1', bg: '#f8fafc', error: '#b91c1c', warn: '#92400e', ok: '#166534' };

export function Screen({ title, onBack, children }: { title: string; onBack?: () => void; children: React.ReactNode }) {
  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
      {onBack && <Button id="back" label="← Back" secondary onPress={onBack} />}
      <Text style={styles.title} accessibilityRole="header">{title}</Text>
      {children}
    </ScrollView>
  );
}

export function Button({ id, label, onPress, secondary, disabled, busy }: {
  id: string; label: string; onPress: () => void; secondary?: boolean; disabled?: boolean; busy?: boolean;
}) {
  const off = disabled || busy;
  return (
    <Pressable testID={id} accessibilityRole="button" accessibilityState={{ disabled: !!off }} disabled={off} onPress={onPress}
      style={({ pressed }) => [styles.button, secondary && styles.secondary, (off || pressed) && styles.dim]}>
      {busy ? <ActivityIndicator color={secondary ? colors.primary : '#fff'} /> :
        <Text style={[styles.buttonText, secondary && { color: colors.primary }]}>{label}</Text>}
    </Pressable>
  );
}

export function Input({ label, error, ...props }: TextInputProps & { label: string; error?: string }) {
  return (
    <View>
      <Text style={styles.label}>{label}</Text>
      <TextInput accessibilityLabel={label} placeholderTextColor={colors.muted} {...props}
        style={[styles.input, !!error && { borderColor: colors.error }]} />
      {!!error && <Text style={styles.error}>{error}</Text>}
    </View>
  );
}

export function Note({ text, tone = 'muted', id }: { text: string; tone?: 'muted' | 'error' | 'warn' | 'ok'; id?: string }) {
  return <Text testID={id} accessibilityLiveRegion="polite" style={[styles.note, { color: colors[tone] }]}>{text}</Text>;
}

export const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.bg },
  content: { padding: 20, gap: 14, paddingBottom: 60 },
  title: { fontSize: 26, fontWeight: '700', color: colors.text },
  button: { minHeight: 56, borderRadius: 14, backgroundColor: colors.primary, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 16, paddingVertical: 10 },
  secondary: { backgroundColor: '#fff', borderWidth: 2, borderColor: colors.primary },
  dim: { opacity: 0.5 },
  buttonText: { color: '#fff', fontSize: 18, fontWeight: '600', textAlign: 'center' },
  label: { fontSize: 16, fontWeight: '600', color: colors.text, marginBottom: 4 },
  input: { minHeight: 52, borderWidth: 1, borderColor: colors.border, borderRadius: 10, backgroundColor: '#fff', paddingHorizontal: 12, fontSize: 18, color: colors.text },
  error: { color: colors.error, fontSize: 15, marginTop: 4 },
  note: { fontSize: 16, lineHeight: 23 },
  card: { backgroundColor: '#fff', borderRadius: 14, borderWidth: 1, borderColor: colors.border, padding: 14, gap: 8 },
});
