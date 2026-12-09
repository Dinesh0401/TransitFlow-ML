# TransitFlow ML v1.0.0 — Research Edition

First integrated local research release. Independent academic portfolio project; not affiliated with MTA. This is a research prerelease, not an operational stop ETA or production forecasting service.

## Validated capabilities
- Historical GPS replay via Kafka, Spark and Delta Lake; Redis feature store, authenticated bounded live GPS ingestion and optional local collector.
- Chronological GPS displacement experiments using LightGBM, TCN and GNN, fault-aware calibration, abstention and fail-closed model promotion.
- Local FastAPI dashboard, Docker Compose with pinned Python/Redis images, private cache and loopback-only web, crash recovery, MLflow 3.18.0 research tracking and hash-verified native artifacts.
- Separate hash-locked Python environments: 21 runtime, 11 ML and 92 tracking packages. MIT license for original software and documentation only.

## Main branch evidence (8768316)
- [159 tests](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48231369410)
- [Runtime lock and audit](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48231369460)
- [ML and MLflow registry compatibility and audit](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48231369491)
- [Scoped source and dependency audit](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48231369422)
- [Docker health and catalog preflight](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48231369485)
- [Desktop and mobile browser checks](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48231369564)

## Run
```sh
docker compose up -d --build --wait redis web
```
Open http://127.0.0.1:8000 locally. Replay mode is default; no API credentials needed. Do not expose this unauthenticated local API publicly.

## Limitations
No verified stop-arrival accuracy, approved live model, independent security audit, permanent cloud deployment, or fully locked JVM/PyTorch environment. The last fresh multi-day calibration failed coverage thresholds despite passing width limits; fresh catalog preflight found zero completed dates after December 8, 2026. Historical GPS stop-zone candidates are not verified arrivals. External datasets retain separate licensing restrictions; raw data and API secrets are not distributed. The local research release does not change any production promotion policy.
