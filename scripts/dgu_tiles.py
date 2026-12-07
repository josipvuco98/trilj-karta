"""Preuzima pločice DGU topografske karte (WMS, otvorena dozvola) za područje Trilja u tiles/<sloj>/{z}/{x}/{y}.jpg."""
import math, os, sys, time, urllib.request
LAYER = sys.argv[1]; ZOOMS = [int(z) for z in sys.argv[2].split(',')]
W, S, E, N = (float(v) for v in (sys.argv[3] if len(sys.argv) > 3 else '16.55,43.49,17.0,43.72').split(','))
R = 6378137.0
def tile(lon, lat, z):
    n = 2 ** z; x = int((lon + 180) / 360 * n)
    y = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n); return x, y
def merc_bounds(x, y, z):
    size = 2 * math.pi * R / 2 ** z; o = math.pi * R
    return x * size - o, o - (y + 1) * size, (x + 1) * size - o, o - y * size
n = 0
for z in ZOOMS:
    x0, y0 = tile(W, N, z); x1, y1 = tile(E, S, z)
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            p = f"tiles/{LAYER.lower()}/{z}/{x}/{y}.jpg"
            if os.path.exists(p): continue
            b = merc_bounds(x, y, z)
            url = ("https://geoportal.dgu.hr/services/tk/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=" + LAYER +
                   "&STYLES=&CRS=EPSG:900913&BBOX=%.2f,%.2f,%.2f,%.2f&WIDTH=256&HEIGHT=256&FORMAT=image/jpeg" % b)
            for a in range(3):
                try:
                    data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "trilj-karta-dvd/1.0"}), timeout=60).read()
                    if data[:2] != b'\xff\xd8': raise ValueError(data[:200])
                    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(data); n += 1; break
                except Exception as e:
                    print('retry', p, e); time.sleep(5)
            time.sleep(0.15)
print('tiles', n)
