"""Select dates using catalog availability alone, never outcomes."""
from datetime import date,datetime
from .history import select_partition,partition_url

def select_days(info,start,end,count=4):
    if type(start) is not date or type(end) is not date or start>end or count!=4:
        raise ValueError("invalid research reservation")
    table=next((t for t in info["tables"] if t["name"]=="bus_vehicle_positions"),None)
    if table is None:
        raise ValueError("position table unavailable")
    available=set()
    for url in table["files"]:
        try:
            day=date.fromisoformat(url.rsplit("/",1)[1].removesuffix(".parquet"))
        except (ValueError,IndexError,AttributeError):
            continue
        if start<=day<=end and url==partition_url(day):
            available.add(day)
    dates=sorted(available)
    if len(dates)<count:
        raise ValueError(f"only {len(dates)} catalog dates in reserved window; need four")
    chosen=dates[:count]
    for d in chosen:
        select_partition(info,d)
    return tuple(d.isoformat() for d in chosen)
