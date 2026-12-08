# Manual research retraining
The delayed-label monitor requests review, not automatic deployment. A human can explicitly prepare a new four-partition research plan with dates after December 1, including the width benchmark test date.
From a clean checkout with PYTHONPATH=src and ingestion/tracking dependencies installed:
```sh
python -m transitflow.retrain --days 2026-12-02 2026-12-03 2026-12-04 2026-12-05 --reason "review undercoverage" --output plan.json
python -m transitflow.fault_aware --research-plan plan.json --directory data/new-research --model-output data/new-candidate.txt > research-report.json
python -m transitflow.audit_candidate research-report.json --output data/new-decision.json
```
Example dates are illustrative and not newly evaluated here. Record each new consumed holdout before designing subsequent studies: static cutoff is only the initial historical baseline, not a global durable experiment ledger. Archive presence and license checked on acquisition. Strictly ordered completed dates, no test-driven threshold tuning, unchanged promotion policy. Candidate may be registered for research with the existing tracking CLI after artifact verification, but never promoted. No automated schedule, online retraining, rollback or production serving. No independent approval supplied.
The new cutoff protects all consumed days including the Nov 30 preflight rejection. Reproduce old experiments at their own pinned revision; do not use them as fresh evidence. Availability of later examples is not asserted.