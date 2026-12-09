# Offline trained-model inspection
Run from a trusted local checkout with requirements-ml.txt installed and PYTHONPATH=src:
```sh
python -m transitflow.research_inference --model data/candidate.txt --report fault-aware-report.json --input pair.json --allow-blocked-research
```
The input is the same normalized previous/current observation pair and asof timestamp contract as the replay API. Only REPLAY/SYNTHETIC allowed; feature gates, report binding, native model feature count and finite output checked. Default rejects blocked candidates; the explicit opt-in permits local inspection only, not approval or serving. No network listener, model upload, interval model, stop ETA or live data. Never load untrusted artifacts: SHA-256 matching is not provenance authentication. Fixture integration trains a small synthetic LightGBM to test prediction parity and rejection; not historical model accuracy. Actual historical artifact CLI invocation pending.