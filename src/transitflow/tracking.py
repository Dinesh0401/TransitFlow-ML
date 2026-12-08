"""Local MLflow experiment and candidate registry; never assigns deployment aliases."""
import argparse
import hashlib
import json
from pathlib import Path
from .promotion import decide
from .artifact_contract import verify

EXPERIMENT="transitflow-movement-research"

def track(report_path,model_path,tracking_uri,*,git_sha):
    import mlflow
    from mlflow.tracking import MlflowClient
    from lightgbm import Booster
    import mlflow.lightgbm
    if len(git_sha)!=40 or any(c not in "0123456789abcdef" for c in git_sha):
        raise ValueError("full Git SHA required")
    report_raw=Path(report_path).read_bytes()
    model_raw=Path(model_path).read_bytes()
    if len(report_raw)>4*1024*1024 or len(model_raw)>32*1024*1024:
        raise ValueError("artifact budget exceeded")
    report=json.loads(report_raw)
    manifest=verify(model_raw,report)
    if report.get('native_roundtrip_verified') is not True:
        raise ValueError('missing native model round-trip evidence')
    decision=decide(report)
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_registry_uri(tracking_uri)
    mlflow.set_experiment(EXPERIMENT)
    booster=Booster(model_str=model_raw.decode("utf-8"))
    if booster.num_feature()!=6:
        raise ValueError("expected six movement features")
    name="transitflow-movement-research-candidate"
    with mlflow.start_run(run_name="historical-research-candidate") as run:
        mlflow.log_params({"git_sha":git_sha,"feature_version":"movement-v1","mode":"REPLAY",
            "report_sha256":hashlib.sha256(report_raw).hexdigest(),
            "model_sha256":manifest["sha256"]})
        mlflow.set_tags({"decision":decision["decision"],"production_promotion":"false",
                         "live_serving":"false","task":"movement_not_stop_eta"})
        for scenario,metrics in report.get("scenarios",{}).items():
            if "point" in metrics:
                mlflow.log_metric(scenario+"_mae_m",metrics["point"]["mae_m"])
                mlflow.log_metric(scenario+"_coverage",metrics["quantile_conformal"]["empirical_coverage"])
        mlflow.log_artifact(str(report_path),artifact_path="evidence")
        mlflow.log_dict(decision,"evidence/decision.json")
        info=mlflow.lightgbm.log_model(booster,artifact_path="candidate")
        version=mlflow.register_model(info.model_uri,name)
        client=MlflowClient()
        for key,value in {"decision":decision["decision"],"production_promotion":"false",
                          "live_serving":"false","feature_version":"movement-v1","model_sha256":manifest["sha256"]}.items():
            client.set_model_version_tag(name,version.version,key,value)
        return {"run_id":run.info.run_id,"registered_model":name,"version":str(version.version),
                "decision":decision["decision"],"production_promotion":False,"live_serving":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("report");p.add_argument("model");p.add_argument("--tracking-uri",required=True)
    p.add_argument("--git-sha",required=True)
    a=p.parse_args()
    print(json.dumps(track(a.report,a.model,a.tracking_uri,git_sha=a.git_sha),indent=2))

if __name__=="__main__":
    main()
