"""Granica operativnog područja DVD-a Trilj (= Grad Trilj, 26 naselja) i sve zgrade unutar nje, iz OSM-a.

Ulaz (osmium export, GeoJSONSeq):  adm.geojsonseq  (boundary=administrative)
                                   bld.geojsonseq  (building=*)
Izlaz: data/podrucje.json  granica Grada Trilja + granice naselja
       data/zgrade.json    tlocrti, procijenjena visina, vrsta i naselje svake zgrade
"""
import json, math, re, sys
from shapely.geometry import shape, mapping, Point, Polygon
from shapely.strtree import STRtree
from shapely.ops import unary_union
from shapely.prepared import prep

adm_src, bld_src = sys.argv[1], sys.argv[2]
stamp = sys.argv[3] if len(sys.argv) > 3 else None
ovt_src = sys.argv[4] if len(sys.argv) > 4 else None

def feats(p):
    for raw in open(p, encoding="utf-8"):
        raw = raw.strip().lstrip("\x1e")
        if raw: yield json.loads(raw)

# ---------- granice ----------
grad, naselja = None, []
for f in feats(adm_src):
    t = f.get("properties") or {}
    if f["geometry"]["type"] not in ("Polygon", "MultiPolygon"): continue
    lvl, name = t.get("admin_level"), t.get("name", "")
    if lvl == "7" and name in ("Trilj", "Grad Trilj"):
        grad = shape(f["geometry"]).buffer(0)
    elif lvl in ("8", "9", "10"):
        naselja.append((lvl, name, shape(f["geometry"]).buffer(0)))
if grad is None: sys.exit("Granica Grada Trilja nije pronađena u OSM-u")
gp = prep(grad.buffer(0.0003))
inside = [(l, n, g) for l, n, g in naselja if g.representative_point().within(grad) and g.area < grad.area * 0.9]
# razina čije granice najbolje odgovaraju 26 naselja Grada Trilja
lv = min({l for l, n, g in inside} or {"8"}, key=lambda L: abs(sum(1 for l, n, g in inside if l == L) - 26))
nas = [(n, g) for l, n, g in inside if l == lv]
print("grad", round(grad.area * 111.32 * 80.8, 1), "km² približno; naselja", len(nas), sorted(n for n, g in nas))

def rings(g, d=5):
    polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
    return [[[round(y, d), round(x, d)] for x, y in p.exterior.coords] for p in polys]

minx, miny, maxx, maxy = grad.bounds
json.dump({"t": stamp, "izvor": "© OpenStreetMap suradnici (ODbL)",
           "naziv": "Operativno područje DVD Trilj (Grad Trilj)",
           "bbox": [round(miny, 5), round(minx, 5), round(maxy, 5), round(maxx, 5)],
           "granica": rings(grad.simplify(0.00003)),
           "naselja": [{"ime": n, "g": rings(g.simplify(0.00005)),
                        "c": [round(g.representative_point().y, 5), round(g.representative_point().x, 5)]} for n, g in sorted(nas)]},
          open("data/podrucje.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

# ---------- zgrade ----------
KLASA = {  # vrsta → (šifra, zadana visina m)
    "stambena": ("s", None), "pomocna": ("p", 3.2), "gospodarska": ("g", 5), "javna": ("j", 9), "vjerska": ("v", 11),
    "industrijska": ("i", 8), "poslovna": ("o", 7), "ostalo": ("x", None)}
B2K = {"house": "stambena", "detached": "stambena", "residential": "stambena", "apartments": "stambena", "semidetached_house": "stambena",
       "terrace": "stambena", "bungalow": "stambena", "dormitory": "stambena", "farm": "stambena",
       "garage": "pomocna", "garages": "pomocna", "shed": "pomocna", "hut": "pomocna", "carport": "pomocna", "roof": "pomocna",
       "kiosk": "pomocna", "toilets": "pomocna", "service": "pomocna", "cabin": "pomocna", "container": "pomocna", "bunker": "pomocna",
       "barn": "gospodarska", "farm_auxiliary": "gospodarska", "stable": "gospodarska", "cowshed": "gospodarska", "sty": "gospodarska",
       "greenhouse": "gospodarska", "silo": "gospodarska", "storage_tank": "gospodarska",
       "school": "javna", "kindergarten": "javna", "college": "javna", "hospital": "javna", "public": "javna", "civic": "javna",
       "government": "javna", "fire_station": "javna", "sports_hall": "javna", "train_station": "javna", "transportation": "javna",
       "church": "vjerska", "chapel": "vjerska", "cathedral": "vjerska", "religious": "vjerska", "shrine": "vjerska", "bell_tower": "vjerska", "monastery": "vjerska",
       "industrial": "industrijska", "warehouse": "industrijska", "manufacture": "industrijska", "hangar": "industrijska",
       "commercial": "poslovna", "retail": "poslovna", "office": "poslovna", "hotel": "poslovna", "supermarket": "poslovna"}
A2K = {"school": "javna", "kindergarten": "javna", "clinic": "javna", "doctors": "javna", "pharmacy": "poslovna", "townhall": "javna",
       "post_office": "javna", "police": "javna", "fire_station": "javna", "community_centre": "javna", "library": "javna",
       "place_of_worship": "vjerska", "restaurant": "poslovna", "cafe": "poslovna", "bar": "poslovna", "fuel": "poslovna", "bank": "poslovna"}
NAZ = {"house": "kuća", "detached": "kuća", "residential": "stambena zgrada", "apartments": "stambena zgrada", "garage": "garaža", "garages": "garaže",
       "shed": "šupa", "hut": "koliba", "barn": "staja", "farm_auxiliary": "gospodarska zgrada", "stable": "staja", "church": "crkva", "chapel": "kapela",
       "school": "škola", "kindergarten": "vrtić", "industrial": "industrijska zgrada", "warehouse": "skladište", "commercial": "poslovna zgrada",
       "retail": "trgovina", "roof": "nadstrešnica", "greenhouse": "staklenik", "bell_tower": "zvonik", "ruins": "ruševina", "construction": "u gradnji",
       "public": "javna zgrada", "hotel": "hotel", "office": "uredi", "fire_station": "vatrogasni dom", "service": "pomoćna zgrada", "terrace": "niz kuća"}

def num(v):
    m = re.match(r"\s*(\d+(?:[.,]\d+)?)", str(v or ""))
    return float(m.group(1).replace(",", ".")) if m else None

def area_m2(ring):
    lat0 = math.radians(ring[0][1]); kx, ky = 111320 * math.cos(lat0), 110574
    s = 0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]): s += (x1 * kx) * (y2 * ky) - (x2 * kx) * (y1 * ky)
    return abs(s) / 2

nas_p = [(n, prep(g), g) for n, g in nas]
out, cnt = [], {}
O = (round(miny, 3), round(minx, 3))
seen = set()
osm_polys = []

def dodaj(ring, t, src):
    b = t.get("building")
    if len(ring) < 4: return
    cx = sum(q[0] for q in ring[:-1]) / (len(ring) - 1); cy = sum(q[1] for q in ring[:-1]) / (len(ring) - 1)
    if not gp.contains(Point(cx, cy)): return
    key = (round(cx, 6), round(cy, 6))
    if key in seen: return
    if src == 1 and tree is not None:  # ML tlocrt: preskoči ako se preklapa sa zgradom iz OSM-a
        pg = Polygon(ring).buffer(0)
        if pg.is_empty: return
        for j in tree.query(pg):
            if osm_polys[j].intersection(pg).area > 0.3 * min(pg.area, osm_polys[j].area): return
    seen.add(key)
    if src == 0: osm_polys.append(Polygon(ring).buffer(0))
    A = area_m2(ring)
    if src == 1 and A < 12: return
    k = B2K.get(b) or A2K.get(t.get("amenity")) or ("vjerska" if t.get("religion") else None)
    if b == "yes" and not k:
        k = "pomocna" if A < 25 else "stambena" if A < 400 else "gospodarska"
    k = k or "ostalo"
    h = num(t.get("height")) or num(t.get("building:height"))
    lv = num(t.get("building:levels"))
    est = h is None or src == 1
    if h is None and lv is not None:
        h = lv * 3.0 + (1.2 if t.get("roof:shape") not in ("flat",) else 0.3) + (num(t.get("roof:levels")) or 0) * 2.5
    if h is None:
        h = KLASA[k][1]
        if h is None:  # stambene / nepoznate: prema tlocrtu (tipične dalmatinske kuće P+1, veće P+2)
            h = 3.5 if A < 35 else 5.5 if A < 70 else 7 if A < 180 else 9.5 if A < 400 else 12
        if b in ("church", "cathedral") and A > 150: h = 14
        if b == "bell_tower" or t.get("tower:type") == "bell_tower": h = 22
        if b == "ruins": h = 2.5
    h = max(2.2, min(h, 60))
    naselje = next((n for n, pp, gg in nas_p if pp.contains(Point(cx, cy))), "")
    flat = []
    for x, y in ring[:-1]:
        flat += [round((y - O[0]) * 1e6), round((x - O[1]) * 1e6)]
    name = t.get("name") or ""
    opis = NAZ.get(b, "" if b == "yes" else b)
    if t.get("amenity") in A2K and not opis: opis = t["amenity"]
    out.append([KLASA[k][0], round(h, 1), int(est), naselje, name, opis, round(A), flat, src])
    cnt[(k, src)] = cnt.get((k, src), 0) + 1

tree = None
for f in feats(bld_src):
    t = f.get("properties") or {}; g = f.get("geometry") or {}
    if not t.get("building") or t["building"] == "no" or g.get("type") not in ("Polygon", "MultiPolygon"): continue
    for p in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]): dodaj(p[0], t, 0)
n_osm = len(out)
if ovt_src:
    tree = STRtree(osm_polys)
    for f in feats(ovt_src):
        t = f.get("properties") or {}; g = f.get("geometry") or {}
        if t.get("dataset") == "OpenStreetMap" or g.get("type") not in ("Polygon", "MultiPolygon"): continue
        tt = {"building": t.get("class") or "yes", "height": t.get("height"), "building:levels": t.get("num_floors"), "name": t.get("name")}
        for p in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]): dodaj(p[0], tt, 1)
print("OSM", n_osm, "dodano iz Overture (ML tlocrti)", len(out) - n_osm)

nas_list = sorted({o[3] for o in out})
for o in out: o[3] = nas_list.index(o[3])
json.dump({"t": stamp, "izvor": "© OpenStreetMap suradnici (ODbL); dopuna: Overture Maps Foundation (ODbL), tlocrti Microsoft/Esri prepoznati sa satelitskih snimki; visine bez oznake procijenjene prema vrsti i tlocrtu",
           "o": list(O), "naselja": nas_list,
           "polja": ["vrsta", "visina_m", "procjena", "naselje", "ime", "opis", "povrsina_m2", "tlocrt_1e-6deg_lat_lon", "izvor_0osm_1ml"],
           "z": out}, open("data/zgrade.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("zgrade", len(out), sorted(cnt.items()))
