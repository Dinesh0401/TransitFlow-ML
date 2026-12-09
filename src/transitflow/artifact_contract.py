"""Integrity contract for locally generated research candidates, not authenticity."""
import hashlib
import re
from .features import FEATURE_NAMES,FEATURE_VERSION

MAX_MODEL_BYTES=32*1024*1024

def describe(raw):
    if not isinstance(raw,bytes) or not 0<len(raw)<=MAX_MODEL_BYTES:
        raise ValueError("invalid candidate size")
    return {"format":"lightgbm-native-text","sha256":hashlib.sha256(raw).hexdigest(),
            "bytes":len(raw),"feature_version":FEATURE_VERSION,"feature_names":list(FEATURE_NAMES),
            "scope":"RESEARCH_ONLY"}

def verify(raw,report):
    expected=describe(raw)
    if not isinstance(report,dict) or report.get("candidate_artifact")!=expected:
        raise ValueError("candidate artifact and report mismatch")
    if report.get("mode")!="REPLAY" or report.get("task")!="retrospective GPS displacement, NOT stop ETA":
        raise ValueError("unsupported candidate scope")
    return expected
