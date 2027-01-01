# Requirement traceability

**Done**: implemented and tested. **Partial**: part of it works. **Not done**: no implementation.
**Blocked**: needs something listed in `BLOCKERS.md`.

## Project PDF

| # | Requirement | Status | Evidence / gap |
|---|---|---|---|
| P1 | Spoken Kannada fills an English form | Partial | Web pipeline exists; real models never run |
| P2 | Speech-to-text with IndicConformer | Not done | Backend uses faster-whisper |
| P3 | IndicTrans2 distilled 200M | Blocked | Integrated; weights never run |
| P4 | Numbers and units by rules (acres) | Partial | `test_farm_and_privacy.py`; works on English text only |
| P5 | Names and crops with a small classifier | Partial | Rules and word lists, no classifier |
| P6 | Read back with Indic-TTS, confirm before saving | Partial | Browser speech and confirm checkbox; no Indic-TTS |
| P7 | CTranslate2 INT8, lazy loading, 2 GB phone | Not done | |
| P8 | Outbox with exponential backoff | Partial | `mobile-core/`; not in an Android app |
| P9 | Idempotency key with unique constraint | Done | PostgreSQL concurrency test; lost-response test |
| P10 | SQLCipher with Keystore key | Blocked | Needs the Android project |
| P11 | Mask Aadhaar, never log it | Partial | Numerals masked in pipeline output and storage; number words are not; no Android screen |
| P12 | Delete local record on server confirmation | Partial | `mobile-core/` tests |
| P13 | Save form and outbox entry in one transaction | Partial | `mobile-core/` rollback test |
| P14 | 50 real answers, field accuracy | Blocked | Framework ready; no data |
| P15 | FP32 vs INT8 memory and cold start | Blocked | |
| P16 | Duplicates under a flaky network, with vs without keys | Partial | With keys tested; comparison and airplane-mode test not done |
| P17 | Time to fill a form with 5 elders | Blocked | Needs a consented study |
| P18 | Bank review screen (bonus) | Not done | |
| P19 | Keep model licence notices (play fair) | Not done | No notices file yet |

## Additional requirements from the implementation brief

| Requirement | Status | Evidence / gap |
|---|---|---|
| Web form, four languages, edit, history | Done | Frontend tests and build (models faked) |
| Native Android app and all its screens | Blocked | Foundation not in the repository |
| Authentication and authorization | Not done | Do not expose the API publicly |
| HTTPS | Partial | `mobile-core` refuses plain HTTP; server TLS not configured |
| Data retention, secure sessions | Not done | |
| Debug and release builds | Blocked | |
