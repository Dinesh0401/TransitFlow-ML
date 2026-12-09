"""Versioned aggregate evidence from completed historical CI; no live claim."""
def evidence():
    return {"mode":"HISTORICAL_RESEARCH_EVIDENCE","route":"M15","radius_m":30,
            "schedule_sha1":"44b9897f35b3b0a4a167f3f53f9ff4e5774e0d01",
            "single_day_run":48220668872,"multiday_run":48221312163,
            "days":[{"date":"2026-10-06","candidates":765,"median_seconds":30},
                    {"date":"2026-10-07","candidates":0,"segments":9788,"median_seconds":None},
                    {"date":"2026-10-08","candidates":0,"segments":9773,"median_seconds":None},
                    {"date":"2026-10-09","candidates":14,"segments":9825,"median_seconds":40}],
            "multiday_sensitivity":[{"radius_m":20,"sum_daily_candidates":7},
                                    {"radius_m":30,"sum_daily_candidates":14},
                                    {"radius_m":40,"sum_daily_candidates":17}],
            "status":"INCONSISTENT_CANDIDATE_YIELD","verified_arrival_labels":False,
            "fresh_calibration":False,"production_promotion":False}
