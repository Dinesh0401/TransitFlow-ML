# Historical schedule alignment gate
The GPS sample is the October 6 2026 UTC partition. Transitland's Manhattan feed history lists a schedule fetched September 3, 2026, SHA1 44b9897f35b3b0a4a167f3f53f9ff4e5774e0d01, with service dates September 6 2026–January 2 2027. The more recent October 17 version starts October 12 and is unsuitable for this sample.
Candidate: https://www.transit.land/data/feeds/f-dr5r-mtanyctbusmanhattan/versions/44b9897f35b3b0a4a167f3f53f9ff4e5774e0d01
Download through the provider's archived feed interface after account/access and terms review. No archive ZIP obtained in this session. Keep it in ignored data/; do not commit raw data or credentials.

Set PYTHONPATH=src and use:
```sh
python -m transitflow.gtfs_static --schedule data/manhattan-20260903.zip --sha1 44b9897f35b3b0a4a167f3f53f9ff4e5774e0d01 --archive data/historical/2026-10-06.parquet --route M15 --route-short-name M15
```
Audit checks exact schedule hash, validity span, route short name, exact trip ID, calendar exceptions and NYC service-date candidates. Previous day included because GTFS times may exceed 24 hours. This deliberately conservative audit does not resolve overnight trip identity or MTA prefix mappings; it does not read stop_times, map-match or generate labels. Even a high match rate is not enough to authorize labels. Next: inspect actual unmatched IDs, derive explicit reversible mapping only if documented, align stop sequences and service dates, and audit stop-crossing intervals. Fixture tests not real-data proof.