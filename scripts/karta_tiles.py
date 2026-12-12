"""Raspakira izrez Protomaps karte (OpenStreetMap, ODbL) iz .pmtiles u tiles/karta/{z}/{x}/{y}.pbf,
da se svaka pločica može spremiti na mobitel i raditi bez interneta."""
import gzip, os, sys
from pmtiles.reader import Reader, MmapSource, all_tiles
src = sys.argv[1]; out = 'tiles/karta'; n = size = 0
with open(src, 'rb') as f:
    r = Reader(MmapSource(f)); h = r.header(); print(h)
    for (z, x, y), data in all_tiles(r.get_bytes):
        if data[:2] == b'\x1f\x8b': data = gzip.decompress(data)
        p = f'{out}/{z}/{x}/{y}.pbf'; os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(data); n += 1; size += len(data)
print('tiles', n, round(size / 1e6, 1), 'MB')
