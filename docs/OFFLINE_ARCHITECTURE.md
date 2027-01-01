# Offline drafts and submission

`mobile-core/src/outbox.ts` is portable TypeScript for the Android app. It is **not yet connected to
an Android project**, and no encryption is implemented.

- Confirming a form moves it from `drafts` to `outbox` in one transaction, with a new idempotency key.
- Every retry reuses that key; the server's unique constraint prevents a second application.
- Network errors, 408, 425, 429 and 5xx retry with exponential backoff (5 s to 15 min, with jitter).
- 401/403 stops the run and keeps items pending. Other 4xx mark the item failed for correction.
- The local copy is deleted after the server confirms, as the PDF requires. History comes from the server.

## Wiring it into the app
1. Implement the `Database` interface over SQLCipher. Make `transaction` exclusive, so that unrelated
   writes cannot join it.
2. Generate the database key randomly and protect it with Android Keystore. Never hard-code it.
3. Pass a cryptographically secure `uuid` function.
4. Call `init()` at start, and `sync()` on app start, on reconnect and from a background worker.

Tests use Node's unencrypted SQLite. This is offline form handling, not offline AI: speech and
translation still run on the server.
