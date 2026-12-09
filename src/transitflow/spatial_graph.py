"""Training-only observed GPS cell graph, not a road or stop network."""
from collections import Counter
from math import floor,isfinite

CELL_DEGREES=.002

def cell(features):
    lat,lon=features[:2]
    if not isfinite(lat) or not isfinite(lon) or not -90<=lat<=90 or not -180<=lon<=180:
        raise ValueError("invalid coordinates")
    return (floor(lat/CELL_DEGREES),floor(lon/CELL_DEGREES))

def build_graph(examples):
    nodes=set()
    edges=Counter()
    for example in examples:
        if len(example.sequence)!=4:
            raise ValueError("four causal transitions required")
        cells=[cell(x) for x in example.sequence]
        nodes.update(cells)
        for a,b in zip(cells,cells[1:]):
            if a!=b:
                edges[tuple(sorted((a,b)))]+=1
    if not nodes or len(nodes)>2048:
        raise ValueError("graph size outside pilot budget")
    ids={node:i+1 for i,node in enumerate(sorted(nodes))}
    weighted=[(ids[a],ids[b],count) for (a,b),count in sorted(edges.items())]
    return ids,weighted

def node_id(example,ids):
    return ids.get(cell(example.sequence[-1]),0)
