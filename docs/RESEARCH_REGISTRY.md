# Durable local research registry
SQLite stores trusted native point artifacts, exact report bytes, hashes, a single research-selection pointer and transactionally appended selection history. Register blocked candidates for inspection; select only if current research policy passes. Compare-and-swap prevents stale pointer updates. Rollback is explicit and only to previously selected candidates still passing the gate. Reopen database to recover state. No API or model serving consumes this pointer. No actual historical candidate has been promoted. Unit tests use synthetic report/model bytes to exercise registry mechanics, not model parsing or accuracy. A checksum is not authentication; database administrators can tamper with all records. No independent approval, automatic production rollback or cloud registry. Local file permissions, backup and trusted input responsibility remain with operator.

CLI (trusted local generated artifacts only, PYTHONPATH=src):
```sh
python -m transitflow.research_registry --db data/research.sqlite register --model data/candidate.txt --report fault-aware-report.json
python -m transitflow.research_registry --db data/research.sqlite current
python -m transitflow.research_registry --db data/research.sqlite history
```
Selection and rollback require explicit candidate hash, expected current hash (NONE for empty pointer), and review reason. Existing research policy blocks undercoverage. This is a manual research registry, not automatic deployment or a replacement for MLflow.