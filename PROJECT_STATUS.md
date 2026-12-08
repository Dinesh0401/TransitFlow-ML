# TransitFlow ML — status
Updated 2026-12-08.

| Phase | Status | Evidence / blocker |
|---|---|---|
| 00 Research and feasibility | IN_PROGRESS | Historical archive verified; schedule alignment, upstream terms and live key pending |
| 01 Engineering foundation | CI_PASSED_REVIEW_PENDING | 23 tests passed in run 48075941872; PR #1 draft |
| 02 Historical and live ingestion | IN_PROGRESS | Real historical acquisition and trajectory audit passed run 48075941992; authenticated live request pending |
| 03 Streaming/lakehouse | IN_PROGRESS | Spark file fixture and checkpoint restart passed run 48078021555; real archive Kafka integration workflow added, validation pending |
| 04 Geospatial labels | IN_PROGRESS | 9,792 real GPS segments audited; pinned GTFS candidate and fixture audit CI success run 48078194222; real schedule ZIP and stop labels pending |
| 05 Baseline ML | NOT_STARTED | Validated labels required |
| 06 Advanced ML | NOT_STARTED | Baseline comparison required |
| 07 Features and inference | NOT_STARTED | Model validation required |
| 08 MLOps | NOT_STARTED | Model and runtime required |
| 09 Live product | NOT_STARTED | Live data required |
| 10 Verification | NOT_STARTED | Independent evaluation required |
| 11 Portfolio release | NOT_STARTED | Verified evidence required |

No production metrics, live deployment or independently reviewed model results. Work remains on stacked draft PRs. See docs/VALIDATION.md.
