# FormMitra: multilingual voice-assisted English form filler (Phase 1)

Speak Kannada, Telugu, Tamil or Malayalam; get an English personal-information form to review and save.

```
Browser (MediaRecorder) -> FastAPI -> faster-whisper (speech to text)
                                   -> IndicTrans2 (to English)
                                   -> rule-based extraction -> review -> PostgreSQL
```

## Verification status

| Part | Status |
|---|---|
| API, upload validation, PostgreSQL, migration | Tested against PostgreSQL 16 |
| Frontend: record, progress, edit, submit, saved list, mobile width | Tested in headless Chrome with a fake microphone, **with stand-ins for the two models** |
| Field extraction | Tested on English text |
| Browser read-back/TTS | Implemented with browser speech synthesis; native Indic-TTS not available |
| Offline submission outbox | Implemented in browser storage with exponential retry and idempotency keys |
| IndicProcessor pre/post-processing | Ran with the real library |
| IndicTrans2 model code on transformers 4.49.0 | `generate()` checked with tiny random weights using the GitHub copy of the model code |
| **faster-whisper transcription with real weights** | **Blocked in this environment** (ML dependencies absent; no model weights) |
| **IndicTrans2 translation with real weights** | **Blocked in this environment** (ML dependencies absent; no gated model weights) |
| **Accuracy in any of the four languages** | **Not measured** |

Phase 1 AI integration is therefore not complete until you have run the model checks in step 5.

The PDF's native Android, 2 GB-phone, CTranslate2 INT8, SQLite/Keystore encryption and
Indic-TTS requirements are outside this web repository. The web implementation provides
language-tagged browser speech synthesis and a browser outbox; it does not claim native Android
offline model execution or production-grade at-rest encryption.

## Requirements
- Linux, macOS, or **Windows with WSL2** (IndicTransToolkit does not support native Windows)
- Python 3.10+ (built with 3.13), Node 20.19+ or 22.12+, PostgreSQL 14+ (tested on 16)
- Roughly 10 GB free disk. A GPU is strongly recommended; `large-v3` on CPU is slow.

## 1. Database
```bash
sudo -u postgres createuser --pwprompt formuser
sudo -u postgres createdb -O formuser formfiller
sudo -u postgres createdb -O formuser formfiller_test   # for tests; its tables get dropped
```

## 2. Backend
```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-ml.txt -r requirements-dev.txt
cp .env.example .env        # set DATABASE_URL=postgresql+psycopg://formuser:PASSWORD@localhost:5432/formfiller
alembic upgrade head
```

## 3. Models
IndicTrans2 is gated. Create a Hugging Face account, accept the terms on the
[model page](https://huggingface.co/ai4bharat/indictrans2-indic-en-dist-200M), create a read token and put it in `.env` as `HF_TOKEN`.
```bash
python scripts/download_models.py
```
The translation model ships its own Python code, which runs on load (`trust_remote_code`). Review it, and pin what you reviewed with `--translation-revision <commit>`.

On a weak machine, try a smaller speech model (lower accuracy): set `WHISPER_MODEL_DIR=faster-whisper-medium` and run
`python scripts/download_models.py --only whisper --whisper-repo Systran/faster-whisper-medium`. On CPU also set `WHISPER_COMPUTE_TYPE=int8`.

## 4. Run
```bash
uvicorn app.main:app --port 8000            # in backend/
curl http://localhost:8000/health/ready     # expect "ready"

cd frontend && npm install && cp .env.example .env && npm run dev   # http://localhost:5173
```
Browsers allow the microphone only on `localhost` or HTTPS. The first recording is slow while models load.

## 5. Check the real models
1. Record one clip per language from `examples/language_examples.json` into `backend/tests/audio/{kn,te,ta,ml}.wav`.
2. Run `pytest -m models -rs` (in `backend/`). A skip means a model or clip is missing.
3. Try the same sentences in the app and compare with the expected fields. Also try your own wording, noisy rooms and different speakers.

The tests only check that speech produces text and that digits survive translation, so read the output yourself. If transcription is weak for a language, implement the `SpeechService` interface with an AI4Bharat ASR model and swap it in `app/api/routes/voice.py`.

## Tests
```bash
cd backend
TEST_DATABASE_URL=postgresql+psycopg://formuser:PASSWORD@localhost:5432/formfiller_test pytest -rs
cd ../frontend && npm test && npm run build
```
Without `TEST_DATABASE_URL`, database tests are skipped.

## Example input and expected output
[`examples/language_examples.json`](examples/language_examples.json) has a sentence per language, an English rendering and the expected fields. The renderings are hand-written, so these test extraction, not the models.

## Extraction behaviour
- Missing information stays empty. Age never becomes a date of birth, and state is never guessed from a city.
- Relatives' details are skipped.
- Names, addresses, inferred or conflicting values and odd numbers are marked **Verify**.
- Cities and occupations come from lists in `app/services/gazetteer.py`; anything unlisted may be missed.
- Rules depend on the translation's wording. Expect to extend them after trying real speech.

## Known limits
- **No authentication.** Anyone who can reach the API can read and delete submissions. Do not expose it publicly with real data.
- Saved records include transcripts, which may mention things beyond the form fields.
- One model instance per process; concurrent requests queue.
- Only Indian 10-digit mobile numbers are accepted.

## Troubleshooting
| Symptom | Fix |
|---|---|
| "model not found" | Run the download script; check `MODELS_DIR` |
| Translation model fails to load | Keep `transformers==4.49.0`; check the files downloaded fully |
| CUDA or memory errors | Set both devices to `cpu` and compute type to `int8` |
| Browser CORS error | Add the frontend origin to `CORS_ORIGINS` |

## Layout and Phase 2
`backend/app`: `api/routes` → `controllers` → `services` / `repositories` → `models`, with `schemas` and `core`.
`frontend/src`: `pages`, `components`, `hooks`, `services`, `utils`.

For Phase 2: offline sync and an outbox can wrap `services/api.js` (add a client-generated ID for safe retries); text-to-speech confirmation can consume the extracted fields; an Android app can use the same REST API.

See [`docs/API.md`](docs/API.md).

## Offline core and evaluation
```bash
cd mobile-core && npm ci && npm run typecheck && npm test   # Node 22.13+
```
See [offline design](docs/OFFLINE_ARCHITECTURE.md), [evaluation](evaluation/README.md),
[status by requirement](docs/IMPLEMENTATION_CHECKLIST.md) and [blockers](docs/BLOCKERS.md).
After pulling, run `alembic upgrade head` to add the farm fields.
