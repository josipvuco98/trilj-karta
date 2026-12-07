"""Preuzima OSM podatke za područje Grada Trilja i sprema kompaktni data/osm.json."""
import json, time, urllib.request, urllib.parse

BBOX = "43.52,16.58,43.72,16.92"  # S,W,N,E
SERVERS = ["https://overpass-api.de/api/interpreter",
           "https://overpass.private.coffee/api/interpreter",
           "https://overpass.kumi.systems/api/interpreter"]
Q = f"""[out:json][timeout:300][maxsize:1073741824][bbox:{BBOX}];
(way[highway];
 way[waterway~"^(river|stream|canal|ditch|drain)$"];
 nwr[natural=water]; nwr[landuse=reservoir]; nwr[water];
 nwr[landuse~"^(forest|residential|farmland|orchard|vineyard|meadow|industrial|quarry|cemetery)$"];
 nwr[natural~"^(wood|scrub|heath|grassland|bare_rock)$"];
 way[building];
 node[place~"^(town|village|hamlet|suburb|isolated_dwelling|locality)$"];
 node[natural=peak];
 nwr[emergency]; node[natural=spring]; node[amenity~"^(water_point|drinking_water|fire_station)$"];
 node[man_made~"^(water_well|water_tank|reservoir_covered)$"]; nwr[aeroway=helipad];
);
out geom qt;"""

def get():
    for url in SERVERS:
        for _ in range(2):
            try:
                req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": Q}).encode(),
                                             headers={"User-Agent": "trilj-karta-dvd/1.0"})
                with urllib.request.urlopen(req, timeout=400) as r:
                    return json.load(r)
            except Exception as e:
                print("fail", url, e); time.sleep(20)
    raise SystemExit("Overpass nedostupan")

R = lambda v: round(v, 5)
def line(g): return [[R(p["lat"]), R(p["lon"])] for p in g if p]

data = get()
out = {"t": data.get("osm3s", {}).get("timestamp_osm_base"), "bbox": BBOX,
       "roads": [], "water_l": [], "water_a": [], "land": [], "bld": [], "place": [], "poi": []}
MAJOR = {"motorway", "trunk", "primary", "secondary", "tertiary", "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link"}
MINOR = {"unclassified", "residential", "service", "living_street", "road"}
LAND = {"forest": "forest", "wood": "forest", "scrub": "scrub", "heath": "scrub", "grassland": "grass", "meadow": "grass",
        "residential": "res", "industrial": "res", "farmland": "farm", "orchard": "farm", "vineyard": "farm",
        "quarry": "rock", "bare_rock": "rock", "cemetery": "res"}
KEEP = ("name", "tracktype", "surface", "access", "motor_vehicle", "fire_hydrant:type", "fire_hydrant:diameter",
        "couplings", "pressure", "capacity", "seasonal", "intermittent", "water_source", "ref", "width")

for e in data["elements"]:
    t = e.get("tags", {})
    tags = {k: t[k] for k in KEEP if k in t}
    if e["type"] == "node":
        if "place" in t and "name" in t:
            out["place"].append([R(e["lat"]), R(e["lon"]), t["name"], t["place"]])
        elif t.get("natural") == "peak":
            out["place"].append([R(e["lat"]), R(e["lon"]), (t.get("name", "") + (" " + t["ele"] + " m" if "ele" in t else "")).strip(), "peak"])
        else:
            kind = t.get("emergency") or t.get("natural") or t.get("amenity") or t.get("man_made") or t.get("aeroway")
            if kind:
                out["poi"].append([R(e["lat"]), R(e["lon"]), kind, tags])
        continue
    geoms = []
    if e["type"] == "way" and "geometry" in e:
        geoms = [line(e["geometry"])]
    elif e["type"] == "relation":
        geoms = [line(m["geometry"]) for m in e.get("members", []) if m.get("role") == "outer" and "geometry" in m]
        if not any(k in t for k in ("natural", "landuse", "water", "emergency", "aeroway")):
            continue
    hw = t.get("highway")
    for g in geoms:
        if len(g) < 2: continue
        if hw and e["type"] == "way":
            cls = "major" if hw in MAJOR else "minor" if hw in MINOR else "track" if hw == "track" else "path" if hw in ("path", "footway", "bridleway", "steps", "cycleway") else None
            if cls: out["roads"].append([cls, g, tags])
        elif "waterway" in t:
            out["water_l"].append([t["waterway"], g, {"name": t["name"]} if "name" in t else {}])
        elif t.get("natural") == "water" or t.get("landuse") == "reservoir" or "water" in t:
            out["water_a"].append([g, {"name": t["name"]} if "name" in t else {}])
        elif "building" in t:
            out["bld"].append(g)
        elif t.get("emergency") or t.get("aeroway"):
            c = g[0]; out["poi"].append([c[0], c[1], t.get("emergency") or t.get("aeroway"), tags])
        else:
            k = LAND.get(t.get("landuse")) or LAND.get(t.get("natural"))
            if k: out["land"].append([k, g])

with open("data/osm.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
print({k: len(v) for k, v in out.items() if isinstance(v, list)})
