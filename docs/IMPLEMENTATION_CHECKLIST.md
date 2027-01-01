# FormMitra implementation checklist

Status meanings:

- **Completed and verified**: implemented and covered by passing tests
- **Implemented but not verified**: code exists, but environment evidence is missing
- **Partially implemented**: useful functionality exists but acceptance criteria remain unmet
- **Not implemented**: no implementation
- **Broken and requiring fixes**: identified defect in existing or new code

The attached PDF is primarily a Kannada voice-assistant project. The repository is a FastAPI/React
web application supporting Kannada, Telugu, Tamil and Malayalam. Android is not present, so native
2 GB phone/SQLite/Keystore/CTranslate2 acceptance cannot be claimed. The applicable web equivalents
are implemented below; native Android requirements remain outside this repository.

| Requirement | Status | Evidence / gap |
|---|---|---|
| React voice form workflow | Completed and verified | Existing frontend tests and production build pass |
| Kannada/Telugu/Tamil/Malayalam selection | Completed and verified | `frontend/src/utils/constants.js` |
| Microphone recording controls | Completed and verified | `frontend/src/hooks/useRecorder.js`; tests cover API utilities |
| Audio upload validation and decoding | Completed and verified | `backend/app/services/audio_service.py`; existing upload tests |
| Faster-Whisper integration | Implemented but not verified | Real weights/runtime unavailable in this environment |
| IndicTrans2 integration | Implemented but not verified | Real gated weights/runtime unavailable in this environment |
| Structured extraction | Completed and verified | Rule-based extraction tests pass |
| Field review/editing and confirmation | Completed and verified | Person form and review checkbox |
| PostgreSQL persistence | Implemented but not verified | API/schema/migration exist; database tests require external PostgreSQL |
| Submission history and delete | Completed and verified | Existing API and frontend tests cover available mocked paths |
| Kannada read-back/TTS confirmation | Implemented but not verified | Browser speech synthesis and language-tagged read-back are implemented; Indic-TTS is not installed |
| Offline on-device outbox | Implemented but not verified | Browser outbox persists forms and retries; native SQLite/Keystore and Android are not in this repository |
| Idempotent exactly-once submission | Implemented but not verified | Stable UUID, server lookup, unique database constraint and migration are implemented; PostgreSQL test is blocked |
| Duplicate prevention | Implemented but not verified | Server checks and unique constraint are implemented; concurrency needs PostgreSQL verification |
| Privacy masking and encryption | Not implemented | No Aadhaar field exists; at-rest encryption is database/operator responsibility |
| Native Android 2 GB optimization | Not implemented | No Android project or CTranslate2 runtime |
| React Native Android foundation | Implemented but not verified | Native project scaffold and TypeScript foundation exist; JDK/SDK/APK build blocked |
| Real 50-answer field accuracy study | Not implemented | Requires native recordings and human-checked reference labels |
| Real elder usability study | Not implemented | Requires consent and an external user study |
| Browser at-rest encryption | Not implemented | Browser outbox uses origin storage; native Android Keystore is unavailable |
| Deployment configuration | Partially implemented | Local setup exists; Docker/production reverse proxy are absent |

## Critical blockers

1. No real ML runtime or model weights are installed.
2. IndicTrans2 access is gated by Hugging Face credentials.
3. Native Windows lacks the documented WSL2/Linux runtime required by IndicTransToolkit.
4. PostgreSQL integration tests require a disposable database.
5. No real voice recordings or human reference labels are present.
6. Native Android and on-device model optimization are not in the repository scope.
7. Browser outbox persistence is not a substitute for the PDF's encrypted Android SQLite/Keystore design.
