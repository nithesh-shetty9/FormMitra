# Environment and asset audit

Audit date: 2027-01-01

This report records observed local state only. It does not infer, fabricate, or manufacture
paths, model availability, sample counts, or validation results.

## Executive result

The native Android implementation cannot yet be built or validated on this host.

| Area | Observed state |
|---|---|
| Android SDK | Missing: `C:\Users\Administrator\AppData\Local\Android\Sdk` absent |
| Android Studio | No `studio64` executable found |
| JDK/Java | No `java` command; no `C:\Program Files\Java`; `JAVA_HOME` unset |
| Gradle | No `gradle` or project `gradlew` found |
| Android Platform Tools | No `adb` or `emulator` found |
| Node.js | `C:\Program Files\nodejs\node.exe`, version 24.15.0 |
| npm/npx | npm and npx are available |
| React Native CLI | No `react-native` executable found |
| WSL2 | Ubuntu 2 is registered but stopped; the host reports WSL 1 is unsupported with the current configuration |
| IndicConformer assets | No repository directory or model files found |
| IndicTrans2 assets | No repository directory or model files found |
| IndicTrans2 CTranslate2 assets | No repository directory or model files found |
| Indic-TTS assets | No repository directory or model files found |
| Whisper assets | No `backend/models_store` or model weights found |
| Real voice samples | No WAV/MP3/M4A/OGG/FLAC files found in the repository |
| Human-verified 50-answer set | Not found |

## Exact toolchain locations

The following locations were checked:

- `C:\Program Files\Java`
- `C:\Program Files\Android`
- `C:\Users\Administrator\AppData\Local\Android\Sdk`
- `ANDROID_HOME`
- `ANDROID_SDK_ROOT`
- `JAVA_HOME`
- `C:\Users\Administrator\Desktop\FormMitra\backend\models`
- `C:\Users\Administrator\Desktop\FormMitra\backend\models_store`
- `C:\Users\Administrator\Desktop\FormMitra\backend\tests\audio`
- `C:\Users\Administrator\Desktop\FormMitra\backend\tests\fixtures`

All listed Android/JDK/model/sample locations were absent or empty. Node.js is installed at
`C:\Program Files\nodejs\node.exe`, but it is not sufficient for native Android development.

## Model directories and files

The claimed directory `backend/models/` does not exist in the repository. Searches for common
model artifacts also found no:

- `config.json`
- `model.bin`
- `model.safetensors`
- `pytorch_model.bin`
- `tokenizer.json`
- `tokenizer.model`
- `sentencepiece.bpe.model`

Therefore exact model directories, versions, sizes, and download status cannot be reported
because no model assets are present. The previous model setup was never downloaded or verified.

## Voice samples and reference answers

No real or synthetic audio files were found under the repository. No reference-answer,
ground-truth, label, or manifest files were found.

Observed count: **0 real Kannada recordings** and **0 human-verified Kannada form-answer pairs**.
This is not evidence that no assets exist elsewhere on the user's machine; it means they are not
present in the repository or its checked paths.

The existing `examples/language_examples.json` contains manually written example text and English
renderings. It is test/example data, not a set of recorded real speech or human-verified model
outputs.

## PDF acceptance-criteria comparison

| PDF requirement | Audit result |
|---|---|
| Native Android app on a cheap 2 GB phone | Not implemented; no Android project/toolchain |
| Offline Kannada microphone to field-filling workflow | Not implemented as native Android; web prototype exists |
| IndicConformer speech recognition | No assets/runtime |
| IndicTrans2 Kannada-to-English | No assets/runtime |
| CTranslate2 INT8 model | No assets/runtime |
| Indic-TTS Kannada read-back | No assets/runtime |
| Encrypted SQLite/SQLCipher outbox | Not implemented |
| Android Keystore key protection | Not implemented |
| Mask Aadhaar digits on screen | No Aadhaar field or Android UI |
| Never log Aadhaar | No Aadhaar handling in the Android app |
| Delete local record after server confirmation | Not implemented |
| Exactly-once sync with idempotency | Web server has a UUID/unique-key implementation; native Android outbox does not |
| 50 real Kannada form answers | 0 found |
| 50-answer field accuracy | Cannot measure |
| FP32 vs CTranslate2 INT8 memory/cold-start | Cannot measure |
| Duplicate submission tests under flaky network | Cannot run native Android tests |
| Five-elder timed usability study | Not performed |
| Bank-side review dashboard | Not implemented |

## Required resolution

To proceed from audit to implementation, provide:

1. A working JDK 17+ and Android SDK/Platform Tools path.
2. Android Studio or a project Gradle wrapper.
3. Actual model asset directories and verified licenses/credentials.
4. 50 consent-backed real Kannada voice recordings with human-verified reference answers.
5. An installed WSL2/Linux environment if model conversion or IndicTransToolkit setup is required.

No native Android project, model, sample, or accuracy claim should be made until these items exist
and are exercised locally.
