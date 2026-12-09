"""Tiny synthetic compatibility checks; not real-data model evaluation."""
import sys
import tempfile
from pathlib import Path

def main(profile):
    if profile not in ("ml","tracking"):
        raise ValueError("unknown profile")
    import numpy as np
    import pyarrow as pa
    import lightgbm as lgb
    from sklearn.metrics import mean_absolute_error
    from google.transit import gtfs_realtime_pb2
    x=np.arange(128,dtype=float).reshape(-1,1)
    y=x[:,0]*2
    model=lgb.LGBMRegressor(n_estimators=12,min_child_samples=4,n_jobs=2,verbosity=-1,random_state=42)
    model.fit(x,y)
    pred=model.predict(x)
    assert np.isfinite(pred).all() and mean_absolute_error(y,pred)<mean_absolute_error(y,np.full_like(y,np.median(y)))
    assert pa.table({"x":x[:,0]}).num_rows==128
    assert gtfs_realtime_pb2.FeedMessage() is not None
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/"model.txt"
        model.booster_.save_model(str(path))
        assert np.allclose(lgb.Booster(model_file=str(path)).predict(x),pred)
        if profile=="tracking":
            import mlflow
            uri="sqlite:///"+str(Path(folder)/"tracking.db")
            mlflow.set_tracking_uri(uri)
            mlflow.set_experiment("synthetic-lock-smoke")
            with mlflow.start_run() as run:
                mlflow.log_metric("mae",float(mean_absolute_error(y,pred)))
                run_id=run.info.run_id
            assert "mae" in mlflow.get_run(run_id).data.metrics
    print("PASS "+profile+": synthetic fit, native roundtrip, Arrow and GTFS imports; tracking checked when selected")

if __name__=="__main__":
    main(sys.argv[1])
