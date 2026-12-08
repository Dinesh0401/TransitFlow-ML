# Initial runnable slice
Requires Python 3.11+. From repository root:
```sh
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m transitflow.replay fixtures/synthetic.jsonl
```
PowerShell: set $env:PYTHONPATH = "src" before running the commands without the prefix.
The fixture is synthetic and all output is explicitly REPLAY. The CLI processes input order, deduplicates exact observations within one process, and exits nonzero on malformed records; output before an error is partial. No watermarks, durable deduplication, timing simulation, live data, trained ML or external services yet. Use small files only; the seen set is unbounded. Corrections with different coordinates remain separate observations. CI is configured; check the actual workflow result before claiming test success.
