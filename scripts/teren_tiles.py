"""Pločice visina (Terrarium PNG) iz data/dem30.bin za sjenčanje reljefa na karti: tiles/teren/{z}/{x}/{y}.png.
Copernicus DEM GLO-30 © DLR/Airbus, ESA Copernicus."""
import json, math, os, numpy as np
from PIL import Image
m = json.load(open('data/dem30.json')); nx, ny = m['nx'], m['ny']
h = np.fromfile('data/dem30.bin', '<i2').reshape(ny, nx).astype('float64') * m['scale']
def tile(lon, lat, z):
    n = 2 ** z; return int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
n_out = 0
for z in range(8, 13):
    x0, y0 = tile(m['w'], m['n'], z); x1, y1 = tile(m['e'], m['s'], z); n = 2 ** z
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            px = (x + (np.arange(256) + .5) / 256) / n
            py = (y + (np.arange(256) + .5) / 256) / n
            lon = px * 360 - 180; lat = np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * py))))
            fx = np.clip((lon - m['w']) / (m['e'] - m['w']) * (nx - 1), 0, nx - 1.001)
            fy = np.clip((m['n'] - lat) / (m['n'] - m['s']) * (ny - 1), 0, ny - 1.001)
            FX, FY = np.meshgrid(fx, fy); ix, iy = FX.astype(int), FY.astype(int); tx, ty = FX - ix, FY - iy
            v = (h[iy, ix] * (1 - tx) + h[iy, ix + 1] * tx) * (1 - ty) + (h[iy + 1, ix] * (1 - tx) + h[iy + 1, ix + 1] * tx) * ty
            v = v + 32768
            rgb = np.dstack([np.floor(v / 256), np.floor(v % 256), np.floor((v - np.floor(v)) * 256)]).astype('uint8')
            p = f'tiles/teren/{z}/{x}/{y}.png'; os.makedirs(os.path.dirname(p), exist_ok=True)
            Image.fromarray(rgb, 'RGB').save(p, optimize=True); n_out += 1
print('tiles', n_out)
