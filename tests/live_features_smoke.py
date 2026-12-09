"""Materialize actual live-origin Silver records in isolated Redis."""
import json
import uuid
from pathlib import Path
from datetime import datetime,timezone
from transitflow.streaming import session
from transitflow.live_features import materialize

def main():
    import redis
    spark=session("delta")
    try:
        cols=["schema_version","source","vehicle_id","route_id","trip_id","observed_at","available_at",
              "latitude","longitude","event_id","mode"]
        records=[r.asDict() for r in spark.read.format("delta").load("data/live-delta/silver").select(*cols).limit(10001).collect()]
        client=redis.Redis(host="127.0.0.1",port=6379,socket_timeout=2)
        assert client.ping()
        report=materialize(client,uuid.uuid4().hex,records,datetime.now(timezone.utc))
        assert report["records"]==len(records)
        assert sum(report["materialization_counts"].values())==len(records)
        assert sum(report["capture_status_counts"].values())==report["trip_groups"]
        assert sum(report["audit_status_counts"].values())==report["trip_groups"]
        assert not report["continuous_service"]
        Path("live-features-report.json").write_text(json.dumps(report,indent=2)+"\n")
        print(json.dumps(report,indent=2))
    finally:
        spark.stop()
if __name__=="__main__":
    main()
