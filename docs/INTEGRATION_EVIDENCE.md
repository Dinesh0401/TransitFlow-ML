# Verified local integration evidence
- Browser run https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48088939454 passed at 3aa9f55 on Chromium desktop 1280x800 and mobile 390x844. Baseline, live rejection, stale rejection, malformed JSON and reset/recovery tested. No full accessibility/security audit.
- Delta run https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48090432379 passed at 40e109c. Synthetic file input: final Bronze 4, Silver 2, quarantine 1; restart and historical version read passed. No real Kafka-to-Delta test yet.
- Offline research inference run https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48090651274 passed at c32c8ef. Synthetic trained LightGBM fixture: prediction parity, explicit blocked-model opt-in, live/stale/tamper rejection passed. Not a serving endpoint; actual historical artifact CLI not tested.
- Unit CI https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48090650678: 84 tests passed.
All local/CI, not a production deployment. All PRs draft; independent review and security audit pending.
