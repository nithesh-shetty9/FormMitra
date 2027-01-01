# 50-answer Kannada evaluation

**Status: BLOCKED.** No recordings or verified labels exist in this repository.

## Collecting the data
1. Get each speaker's consent and note the date. Explain what is recorded and when it will be deleted.
2. Record real form answers (name, village, land area, crop, survey number, phone).
3. A Kannada speaker writes the exact transcription, the English translation and the expected fields.
4. Put recordings and `manifest.jsonl` in `evaluation/data/` (ignored by Git). Never commit them.
5. Do not record real Aadhaar numbers. Delete the recordings after the study.

## Manifest
One JSON object per line. The values below are placeholders, not data:

```json
{"id": "<unique>", "language": "kn", "audio": "<file>.wav", "transcription": "<verified Kannada>", "translation": "<expected English>", "fields": {"<field_name>": "<expected value>"}, "verified_by": "<reviewer>", "consent": {"given": true, "date": "<YYYY-MM-DD>"}}
```

## Run
```bash
cd backend
python scripts/evaluate.py ../evaluation/data/manifest.jsonl
```
Needs the ML requirements, model weights and the backend `.env`. Exit codes: 0 complete, 1 invalid
dataset, 2 no data, 3 scored but fewer than 50 answers.

Reported: word error rate, character n-gram F2 for translation (a rough score, so also review
translations by hand), field accuracy, invented fields, and name, number and date preservation.

Not yet covered: the PDF's "translation only vs filler plus read-back" comparison, and peak memory.
