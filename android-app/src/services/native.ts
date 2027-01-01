import { DeviceEventEmitter, NativeModules, PermissionsAndroid } from 'react-native';

type FormMitraNative = {
  isOnline(): Promise<boolean>;
  startRecording(): Promise<void>;
  stopRecording(): Promise<{ uri: string; seconds: number }>;
  purgeAudio(): Promise<void>;
  speak(text: string, language: string): Promise<void>;
  stopSpeaking(): void;
};

export const native = (): FormMitraNative => NativeModules.FormMitra;

export async function requestMicrophone(): Promise<'granted' | 'denied' | 'blocked'> {
  const result = await PermissionsAndroid.request(PermissionsAndroid.PERMISSIONS.RECORD_AUDIO);
  if (result === PermissionsAndroid.RESULTS.GRANTED) return 'granted';
  return result === PermissionsAndroid.RESULTS.NEVER_ASK_AGAIN ? 'blocked' : 'denied';
}

export const onConnectivity = (listener: (online: boolean) => void) =>
  DeviceEventEmitter.addListener('formmitraOnline', listener);
