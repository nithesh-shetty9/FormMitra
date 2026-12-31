# API

Base URL `http://localhost:8000`. Interactive docs are at `/docs` while the server runs.
There is **no authentication**: keep the server on localhost or behind an authenticating proxy.

Errors always look like this:

```json
{"error": {"code": "validation_error", "message": "Some values are invalid.",
           "details": [{"field": "pin_code", "message": "PIN code must be 6 digits and cannot start with 0."}]}}
```

## GET /health, GET /health/ready
`/health` is liveness. `/health/ready` returns 200 only if the database is migrated and both model folders hold files, else 503 with per-check messages. It does not load the models.

## POST /api/v1/voice/process
`multipart/form-data`

| Part | Value |
|---|---|
| `audio` | WebM, Ogg, WAV, MP4 or MP3; up to 10 MB and 120 s |
| `language` | `kn`, `te`, `ta`, `ml` |
| `form_type` | `personal_information` (default) |

```bash
curl -F audio=@clip.wav\;type=audio/wav -F language=kn http://localhost:8000/api/v1/voice/process
```

Response 200 (shortened):

```json
{"selected_language": "kn", "detected_language": "kn", "detected_language_probability": 0.97,
 "transcription": "...", "translation": "My name is Ravi Kumar. ...",
 "fields": {"full_name": {"value": "Ravi Kumar", "status": "needs_review", "note": "Check the spelling of the name."},
            "city": {"value": "Mangalore", "status": "confident", "note": ""},
            "gender": {"value": "", "status": "missing", "note": ""}},
 "warnings": []}
```

`?stream=true` returns `application/x-ndjson`, one event per line: `stage` (`transcribing`, `translating`, `extracting`), `transcription`, `translation`, then `result` (`data` = the object above) or `error`. Once streaming starts the HTTP status is 200, so check for `error` events.

Status codes: 400 empty, 411 no Content-Length, 413 too large or long, 415 format, 422 invalid input / corrupt, silent or too short audio / no speech, 500 processing failure, 503 model not ready.

## Submissions
| Method and path | Result |
|---|---|
| `POST /api/v1/submissions` | 201 with the saved record; 422 on invalid values |
| `GET /api/v1/submissions?limit=20&offset=0` | `{items, total, limit, offset}`, newest first |
| `GET /api/v1/submissions/{id}` | the record, or 404 |
| `DELETE /api/v1/submissions/{id}` | 204; 404; 403 if `ALLOW_SUBMISSION_DELETE=false` |

POST body: `original_language` and `full_name` are required. Optional: `original_transcription`, `english_translation`, `date_of_birth` (`YYYY-MM-DD`), `gender` (`Male`, `Female`, `Other`), `phone_number` (10-digit Indian mobile, `+91` allowed), `email`, `address`, `city`, `state`, `pin_code`, `occupation`. Unknown keys are rejected. Database errors return 503.
