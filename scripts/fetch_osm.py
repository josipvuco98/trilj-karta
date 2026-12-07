"""Pretvara izvadak OSM podataka za područje Grada Trilja (GeoJSONSeq iz osmium export) u kompaktni data/osm.json."""
import json, sys

src = sys.argv[1]
R = lambda v: round(v, 5)
def ring(c): return [[R(p[1]), R(p[0])] for p in c]

MAJOR = {"motorway", "trunk", "primary", "secondary", "tertiary", "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link"}
MINOR = {"unclassified", "residential", "service", "living_street", "road"}
PATH = {"path", "footway", "bridleway", "steps", "cycleway"}
LAND = {"forest": "forest", "wood": "forest", "scrub": "scrub", "heath": "scrub", "grassland": "grass", "meadow": "grass",
        "residential": "res", "industrial": "res", "farmland": "farm", "orchard": "farm", "vineyard": "farm",
        "quarry": "rock", "bare_rock": "rock", "cemetery": "res"}
KEEP = ("name", "tracktype", "surface", "access", "motor_vehicle", "fire_hydrant:type", "fire_hydrant:diameter",
        "couplings", "pressure", "capacity", "seasonal", "intermittent", "water_source", "ref", "width")
POIK = ("emergency", "natural", "amenity", "man_made", "aeroway")
POIV = {"fire_hydrant", "water_tank", "suction_point", "fire_water_pond", "water_point", "spring", "drinking_water",
        "water_well", "reservoir_covered", "fire_station", "helipad"}

out = {"t": sys.argv[2] if len(sys.argv) > 2 else None, "roads": [], "water_l": [], "water_a": [], "land": [], "bld": [], "place": [], "poi": []}
for raw in open(src, encoding="utf-8"):
    raw = raw.strip().lstrip("\x1e")
    if not raw: continue
    f = json.loads(raw); t = f.get("properties") or {}; g = f.get("geometry") or {}
    gt, c = g.get("type"), g.get("coordinates")
    tags = {k: t[k] for k in KEEP if k in t}
    kind = next((t[k] for k in POIK if t.get(k) in POIV), None)
    if gt == "Point":
        lat, lon = R(c[1]), R(c[0])
        if "place" in t and "name" in t and t["place"] in ("town", "village", "hamlet", "suburb", "isolated_dwelling", "locality"):
            out["place"].append([lat, lon, t["name"], t["place"]])
        elif t.get("natural") == "peak" and ("name" in t or "ele" in t):
            out["place"].append([lat, lon, (t.get("name", "") + (" " + t["ele"] + " m" if "ele" in t else "")).strip(), "peak"])
        elif kind:
            out["poi"].append([lat, lon, kind, tags])
        continue
    if gt == "LineString":
        hw = t.get("highway"); ln = ring(c)
        cls = "major" if hw in MAJOR else "minor" if hw in MINOR else "track" if hw == "track" else "path" if hw in PATH else None
        if cls: out["roads"].append([cls, ln, tags])
        elif t.get("waterway") in ("river", "stream", "canal", "ditch", "drain"):
            out["water_l"].append([t["waterway"], ln, {"name": t["name"]} if "name" in t else {}])
        continue
    polys = [c] if gt == "Polygon" else c if gt == "MultiPolygon" else []
    for p in polys:
        outer = ring(p[0])
        if len(outer) < 3: continue
        if kind:
            out["poi"].append([outer[0][0], outer[0][1], kind, tags]); break
        if "building" in t:
            out["bld"].append(outer)
        elif t.get("natural") == "water" or t.get("landuse") == "reservoir" or "water" in t:
            out["water_a"].append([outer, {"name": t["name"]} if "name" in t else {}])
        else:
            k = LAND.get(t.get("landuse")) or LAND.get(t.get("natural"))
            if k: out["land"].append([k, outer])

with open("data/osm.json", "w", encoding="utf-8") as fo:
    json.dump(out, fo, ensure_ascii=False, separators=(",", ":"))
print({k: len(v) for k, v in out.items() if isinstance(v, list)})
