# TransitFlow ML

Research-driven public transit arrival prediction and streaming ML infrastructure. Independent portfolio project; not affiliated with MTA.

**Status: early development.** No live connection, trained production model, deployment, or benchmark claims yet.

## Objective
Predict stop-level arrival times from historical and near-real-time public vehicle observations, quantify uncertainty, and evaluate robustness to stale, missing and out-of-order events. Develop reproducible batch/stream features and controlled model promotion.

## Design
Historical GTFS and GPS archives + live GTFS-RT → validated event contracts → event-time processing → versioned features and labels → baseline models → calibrated predictions → monitoring and controlled retraining. Kafka/Spark/lakehouse integration follows a tested lightweight vertical slice, subject to hardware feasibility.

## Sources to validate
- [MTA developer resources](https://api.mta.info/)
- [MTA Bus Time developer guide](https://bustime-classic.mta.info/wiki/Developers/Index)
- [TransitLab historical vehicle positions](https://docs.transitlab.nyc/datasets/bus-vehicle-positions/)

Verify terms, archive availability, historical schedule alignment and credentials before using data. Do not commit credentials or raw datasets. Synthetic test fixtures are never live data.

## Workflow
See `PROJECT_STATUS.md` and `docs/engineering-council/phase-00.md` as these are added. Changes after bootstrap go through scoped branches and review. AI-assisted development; no claim of independent human reviewers.
