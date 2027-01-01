# Blockers (as of 2027-01-01)

| Blocker | What it stops | Needed from the owner |
|---|---|---|
| React Native foundation is not in this repository | Screens, recording, SQLCipher, Keystore, APK | Commit and push it (without secrets or models) |
| Build workspace cannot reach Google Maven, Maven Central, Gradle or an Android SDK | Building any APK here | Build on your PC or in CI, and accept the SDK licences yourself |
| Build workspace cannot reach Hugging Face; IndicTrans2 is gated | All real model runs | On your machine: accept the model terms and keep `HF_TOKEN` in `backend/.env` |
| No consented recordings or verified labels | 50-answer evaluation | Record them; see `evaluation/README.md` |
| No physical 2 GB Android phone | RAM, latency, battery, install checks | A test device |
