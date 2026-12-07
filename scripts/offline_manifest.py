"""Popis svih datoteka koje karta treba za rad bez interneta (offline.json)."""
import json, os
def walk(d):
    for r, _, fs in os.walk(d):
        for f in sorted(fs): p = os.path.join(r, f).replace(os.sep, '/'); yield p, os.path.getsize(p)
core = ['index.html', 'sw.js', 'manifest.webmanifest', 'icon-192.png', 'icon-512.png', 'data/osm.json', 'data/hidranti.json', 'data/dem.json', 'data/teren.jpg']
core = [(p, os.path.getsize(p)) for p in core if os.path.exists(p)] + list(walk('vendor'))
groups = {'osnovno': core, 'tk25': list(walk('tiles/tk25')), 'orto': list(walk('tiles/orto'))}
json.dump({k: {'files': [p for p, _ in v], 'bytes': sum(s for _, s in v)} for k, v in groups.items()}, open('offline.json', 'w'))
print({k: (len(v), round(sum(s for _, s in v) / 1e6, 1)) for k, v in groups.items()})
