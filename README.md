# TransitFlow ML

Research-driven streaming GPS analytics and movement prediction. Independent academic portfolio project, not affiliated with MTA.

**v1.0.0 Research Edition — local research lab.** Historical GPS displacement models and bounded authenticated live pipelines are verified. Stop ETA, continuous cloud operation and production model promotion are not validated.

## Architecture
Historical archive / MTA GPS → Kafka → Spark → Delta Lake → Redis → research features and monitoring. A separately tested local collector polls the authenticated feed directly into Redis and writes aggregate heartbeat reports for a FastAPI dashboard. MLflow tracks research candidates; local SQLite registry provides guarded research selection and rollback.

## Verified evidence

| Capability | Evidence |
|---|---|
| Authenticated GPS snapshot | [2,401 vehicles, 286 routes](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48099199578) |
| Historical Kafka/Spark/Delta | [1,000 observations](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48096873109) |
| Live-origin Kafka/Delta/Redis | [39 records, 19/20 ready groups at audit](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48100069162) |
| Sequential ML and TCN | [Fresh chronological benchmark](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48090308354) |
| Graph model ablation | [Fresh historical GNN experiment](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48102281698) |
| Local deployment and web recovery | [Compose crash recovery](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48101602588) |
| Unit and fixture tests | [159 passed on main](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48231369410) |
| Scoped automated security | [Dependency/source checks passed](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48213442847) |
| Pinned historical GTFS and GPS alignment | [Authenticated ZIP; 5,371/10,000 unique active trip candidates](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48220281825) |
| GPS stop-zone entry research | [765 candidates at 30 m; median bracket 30 s](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48220668872) |
| Multi-day stop-zone sensitivity | [0, 0, 14 candidates at 30 m on Oct 7–9; inconsistent yield](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48221312163) |
| Local research release candidate | [Docker health, evidence API and fresh-date preflight](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48221705044) |

## Run locally
From the main branch or research release tag, with Docker Compose installed:

```sh
docker compose up -d --build --wait redis web
```

Open http://127.0.0.1:8000. Default mode performs no live polling. For optional authenticated local collection, securely export MTA_BUS_API_KEY and run `docker compose --profile live up -d --build`. Never commit keys. Historical arrival evidence panel reports actual completed experiment counts, including zero-yield days. [Independent validation protocol](docs/INDEPENDENT_ARRIVAL_PROTOCOL.md). See [local deployment instructions](docs/LOCAL_DEPLOYMENT.md).

## Research boundaries
The tested target is GPS displacement, not stop ETA. Experiments use chronological single-route historical samples; retrospective eligibility limits generalization. GNN uses observed coarse GPS transition cells, not road or GTFS topology. Validation-selected LightGBM outperformed TCN/GNN in their respective experiments. Production promotion remains blocked; local registry selection is research-only. Fresh adaptive calibration completed: coverage exceeded 90% across all four tested scenarios, but prediction intervals exceeded the 600 m width gate. Signed normalized calibration on subsequent dates also failed quality gates. The subsequent multi-day study passed all width gates but missed pooled coverage thresholds; see [multi-day results](docs/MULTIDAY_CALIBRATION_RESULTS.md). Current GTFS trip/service-date alignment is verified; GTFS-RT stop-status metadata was absent in the observed snapshots. See [adaptive results](docs/ADAPTIVE_RESULTS.md) and [width results](docs/WIDTH_RESULTS.md). No public cloud service, independent security audit or certified reliability.

## Data
- [Transitland historical schedules](https://www.transit.land/) ([data terms](https://www.transit.land/terms)) — authenticated Academic access, pinned archive verified. Stop-zone entries are inferred proximity, not actual arrival labels.
- [MTA developer resources](https://api.mta.info/)
- [MTA Bus Time developer guide](https://bustime-classic.mta.info/wiki/Developers/Index)
- [TransitLab historical positions](https://docs.transitlab.nyc/datasets/bus-vehicle-positions/)

TransitLab processing license and upstream MTA terms both apply. No raw GPS records or credentials intentionally published. Review upstream terms before redistribution.

See [project status](PROJECT_STATUS.md), [GNN results](docs/GNN_RESULTS.md), and [research registry](docs/RESEARCH_REGISTRY.md). AI-assisted development; independent review remains pending.

## License and dependency scope
Original code and documentation: [MIT](LICENSE). External datasets, dependencies and artifacts retain their respective terms. The local Docker Python runtime uses [21 hash-locked Linux amd64 CPython 3.11 wheels](locks/runtime-linux-x86_64-py311.txt), verified in [clean install CI](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48226805357). Other platforms, ML/JVM dependencies and base images are not fully locked.

Research dependency locks: [ML](locks/ml-linux-x86_64-py311.txt) and [MLflow tracking](locks/tracking-linux-x86_64-py311.txt). Install the appropriate separate lock in a Linux amd64 CPython 3.11 venv using `python -m pip install --require-hashes --only-binary=:all: -r locks/tracking-linux-x86_64-py311.txt`. [Compatibility and audit evidence](https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48229191120).

See [v1.0.0 research release notes](RELEASE_NOTES.md) for the final main-branch evidence and limitations.
