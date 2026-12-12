"""Preuzima DGU digitalni ortofoto 2023 ili topografsku kartu TK25 (WMS, otvorena dozvola) za područje Trilja.
Sprema pločice 1024 px u tiles/<sloj>/{z}/{x}/{y}.jpg, gdje je z = prikazni zoom - 2.
Primjer: python3 scripts/orto_tiles.py 11,12,13,14,15 orto   |   python3 scripts/orto_tiles.py 14 tk25"""
import math, os, sys, time, urllib.request, concurrent.futures as cf
ZOOMS = [int(z) for z in (sys.argv[1] if len(sys.argv) > 1 else '11,12,13,14').split(',')]
W, S, E, N = 16.55, 43.49, 17.0, 43.72
SLOJ = sys.argv[2] if len(sys.argv) > 2 else 'orto'
URL, LAYER = {'orto': ('https://geoportal.dgu.hr/services/inspire/orthophoto_2023/wms', 'OI.OrthoimageCoverage'),
              'tk25': ('https://geoportal.dgu.hr/services/tk/wms', 'TK25')}[SLOJ]
R = 6378137.0
def tile(lon, lat, z):
    n = 2 ** z; return int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
def merc(x, y, z):
    s = 2 * math.pi * R / 2 ** z; o = math.pi * R
    return x * s - o, o - (y + 1) * s, (x + 1) * s - o, o - y * s
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'trilj-karta-dvd/1.0'}), timeout=120).read()
caps = get(URL + '?SERVICE=WMS&REQUEST=GetCapabilities&VERSION=1.3.0').decode('utf8', 'replace')
CRS = next((c for c in ('EPSG:3857', 'EPSG:900913') if c in caps), None)
print('CRS', CRS)
def url_for(x, y, z):
    if CRS:
        return URL + '?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=' + LAYER + '&STYLES=&CRS=%s&BBOX=%.2f,%.2f,%.2f,%.2f&WIDTH=1024&HEIGHT=1024&FORMAT=image/jpeg' % ((CRS,) + merc(x, y, z))
    n = 2 ** z; lat = lambda t: math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * t / n))))
    return URL + '?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=' + LAYER + '&STYLES=&CRS=EPSG:4326&BBOX=%.6f,%.6f,%.6f,%.6f&WIDTH=1024&HEIGHT=1024&FORMAT=image/jpeg' % (lat(y + 1), x / n * 360 - 180, lat(y), (x + 1) / n * 360 - 180)
def job(a):
    x, y, z = a; p = f'tiles/{SLOJ}/{z}/{x}/{y}.jpg'
    if os.path.exists(p): return 0
    for i in range(4):
        try:
            d = get(url_for(x, y, z))
            if d[:2] != b'\xff\xd8': raise ValueError(d[:200])
            os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(d); return 1
        except Exception as e:
            print('retry', p, e); time.sleep(5 * (i + 1))
    return 0
jobs = [(x, y, z) for z in ZOOMS for x in range(tile(W, N, z)[0], tile(E, S, z)[0] + 1) for y in range(tile(W, N, z)[1], tile(E, S, z)[1] + 1)]
print('jobs', len(jobs))
with cf.ThreadPoolExecutor(4) as ex: print('tiles', sum(ex.map(job, jobs)))
