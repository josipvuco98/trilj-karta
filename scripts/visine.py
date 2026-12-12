"""Visine za Trilj iz Copernicus GLO-30 DEM-a (≈30 m, © DLR/Airbus, ESA Copernicus, besplatna licenca):
data/dem30.bin  – Int16 decimetri, redovi od sjevera prema jugu (puna razlučivost, za očitanje visine i 3D izbliza)
data/dem30.json – obuhvat i opis
data/izohipse.json – slojnice svakih 10 m (svaka 50. deblja), za kartu bez interneta."""
import json, sys, numpy as np, rasterio
from rasterio.windows import from_bounds
from scipy.ndimage import gaussian_filter
from skimage.measure import find_contours, approximate_polygon
W, S, E, N = 16.55, 43.49, 17.0, 43.72
SRC = sys.argv[1] if len(sys.argv) > 1 else 'https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N43_00_E016_00_DEM/Copernicus_DSM_COG_10_N43_00_E016_00_DEM.tif'
IZVOR = 'Copernicus DEM GLO-30 © DLR e.V. 2010-2014 i © Airbus Defence and Space GmbH 2014-2018, ESA Copernicus'
with rasterio.open(SRC) as ds:
    win = from_bounds(W, S, E, N, ds.transform).round_offsets().round_lengths()
    a = np.nan_to_num(ds.read(1, window=win).astype('float64'))
    t = ds.window_transform(win)
ny, nx = a.shape
# središta piksela: prvi stupac/red i korak
lon0, lat0, dx, dy = t.c + t.a / 2, t.f + t.e / 2, t.a, t.e
(a * 10).round().astype('<i2').tofile('data/dem30.bin')
json.dump({'w': lon0, 'n': lat0, 'e': lon0 + dx * (nx - 1), 's': lat0 + dy * (ny - 1), 'nx': nx, 'ny': ny, 'scale': 0.1,
           'min': round(float(a.min()), 1), 'max': round(float(a.max()), 1), 'izvor': IZVOR,
           'napomena': 'Model površine: u šumi i naselju visina je vrh krošnje ili krova, ±2–4 m.'}, open('data/dem30.json', 'w'))
g = gaussian_filter(a, 1.0)  # blago izglađeno da slojnice ne budu nazubljene
lines = []
for h in range(int(np.ceil(g.min() / 10) * 10), int(g.max()) + 1, 10):
    for c in find_contours(g, h):
        if len(c) < 4: continue
        c = approximate_polygon(c, 0.35)
        flat = []
        for r, k in c: flat += [round(lat0 + dy * r, 5), round(lon0 + dx * k, 5)]
        lines.append([h, flat])
json.dump({'interval': 10, 'izvor': IZVOR, 'l': lines}, open('data/izohipse.json', 'w'), separators=(',', ':'))
print(nx, ny, a.min(), a.max(), len(lines), sum(len(l[1]) // 2 for l in lines))
