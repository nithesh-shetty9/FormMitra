# AI pipeline test report

## Result

Real-model and real-voice validation is **blocked** on the current Windows host. No accuracy or
success claim is made.

| Language | Original spoken sentence | Transcription | English translation | Extracted fields | Incorrect or missing information | Processing time |
|---|---|---|---|---|---|---|
| Kannada | Not recorded | Not run | Not run | Not run | Model/voice test blocked | Not measured |
| Telugu | Not recorded | Not run | Not run | Not run | Model/voice test blocked | Not measured |
| Tamil | Not recorded | Not run | Not run | Not run | Model/voice test blocked | Not measured |
| Malayalam | Not recorded | Not run | Not run | Not run | Model/voice test blocked | Not measured |

## Exact limitations

- Python 3.13.2 is installed, but `torch`, `transformers`, `faster_whisper`,
  `IndicTransToolkit`, `huggingface_hub`, and `av` are absent.
- No model weights are present under `backend/models_store`.
- The IndicTrans2 repository is gated and no `HF_TOKEN` is configured.
- The current native Windows host cannot provide WSL2; the project README requires WSL2 or
  Linux/macOS because `IndicTransToolkit` is unsupported on native Windows.
- No real Kannada, Telugu, Tamil, or Malayalam voice samples were supplied or recorded.

These limitations prevent a real `Audio -> speech-to-text -> translation -> extraction -> form`
run and prevent a factual accuracy measurement.

## Executed checks

- Backend compilation completed.
- Existing backend suite: **54 passed, 12 skipped**. Skips include all real ML model tests,
  database tests requiring `TEST_DATABASE_URL`, and the real audio tests.
- Frontend suite: **9 passed**.
- Frontend production build completed.
- Real model tests were not executed because the ML runtime, model weights, gated-model
  credentials, and real recordings are unavailable.

## Reproduce locally

On Linux/macOS or a working WSL2 environment:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-ml.txt -r requirements-dev.txt
cp .env.example .env
```

Set `DATABASE_URL`, and set `HF_TOKEN` after accepting the terms for
`ai4bharat/indictrans2-indic-en-dist-200M`. Optionally pin the reviewed translation revision:

```bash
python scripts/download_models.py --translation-revision <reviewed-commit>
```

Record native WAV files and place one real sample per language at:

```text
backend/tests/audio/kn.wav
backend/tests/audio/te.wav
backend/tests/audio/ta.wav
backend/tests/audio/ml.wav
```

Run the model tests:

```bash
pytest -m models -rs
```

For a complete end-to-end evidence run, use the application with each real recording and record
the original sentence, transcription, English translation, extracted fields, differences,
and per-stage processing time. Do not substitute a hand-written English rendering for model
translation output.

The existing tests are still required after model setup:

```bash
pytest -rs
cd ../frontend
npm test
npm run build
```
