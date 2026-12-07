"""Tlocrti zgrada iz Overture Maps (OSM + Microsoft/Esri ML tlocrti, ODbL) za područje Grada Trilja → ovt.geojsonseq."""
import json, subprocess, sys, duckdb
W, S, E, N = 16.64, 43.51, 16.99, 43.70
try:
    rel = sorted(l.split()[-1].strip('/') for l in subprocess.run(
        ["aws", "s3", "ls", "--no-sign-request", "s3://overturemaps-us-west-2/release/"], capture_output=True, text=True, check=True).stdout.splitlines() if l.strip())[-1]
except Exception as e:
    print("popis izdanja nije dostupan:", e); rel = "2026-11-18.0"
print("Overture izdanje", rel)
con = duckdb.connect()
for x in ("INSTALL spatial", "LOAD spatial", "INSTALL httpfs", "LOAD httpfs", "SET s3_region='us-west-2'"): con.execute(x)
rows = con.execute(f"""
  SELECT id, names.primary, class, subtype, height, num_floors, sources[1].dataset, ST_AsGeoJSON(geometry)
  FROM read_parquet('s3://overturemaps-us-west-2/release/{rel}/theme=buildings/type=building/*', hive_partitioning=1)
  WHERE bbox.xmin > {W} AND bbox.xmax < {E} AND bbox.ymin > {S} AND bbox.ymax < {N}""").fetchall()
with open(sys.argv[1] if len(sys.argv) > 1 else "ovt.geojsonseq", "w") as f:
    for i, name, cls, sub, h, nf, ds, g in rows:
        f.write(json.dumps({"type": "Feature", "geometry": json.loads(g), "properties": {"id": i, "name": name, "class": cls, "subtype": sub, "height": h, "num_floors": nf, "dataset": ds, "release": rel}}) + "\n")
from collections import Counter
print(len(rows), Counter(r[6] for r in rows))
