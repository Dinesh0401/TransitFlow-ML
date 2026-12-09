# Phase 05 pilot design review
Single AI session, six perspectives; no actual independent subagent review.
Architecture: separate movement pilot from stop ETA.
Software: bounded, deterministic dataset builder.
Data: use availability time for feature state, explicit source/trip grouping, do not assume service-date identity.
ML: fixed median, constant velocity and histogram gradient boosting; chronological holdout and label-availability purge; no claim of novelty.
MLOps: actual public archive CI, no paid services.
QA: test future-arriving data cannot alter earlier features; report retrospective eligibility and no schedule-based labels.
Prior Kafka/Spark real archive integration passed run 48078475835, with 1,000 unique Kafka offsets, 1,000 Bronze, 1,000 Silver, zero quarantined and unchanged restart counts. No crash recovery or exactly-once proof.
