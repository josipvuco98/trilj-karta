import re, json, math, statistics, sys
rows = [r.split(' | ') for r in open(sys.argv[1], encoding='utf-8').read().split('\n')[1:]]
def num(s):
    s = re.sub(r'\s+', ' ', s.strip())
    m = re.match(r'(\d+)\s*[.,\s]\s*(\d+)$', s) or re.match(r'(\d+)$', s)
    a, b = (m.group(1), m.group(2)) if m.lastindex == 2 else (m.group(1), '0')
    if len(b) == 1: b = '0' + b      # GPS prikaz bez vodeće nule: 36.8 -> 36.08
    return int(a), float(a + '.' + b)
def dist(a, b):
    return math.hypot((a[0]-b[0])*111.2, (a[1]-b[1])*111.2*math.cos(math.radians(43.6)))
out = []
for r in rows:
    br, mj, tip, st, ko = [x.strip() for x in r[:5]]; nap = r[5].strip() if len(r) > 5 else ''
    m = re.match(r'S:\s*(\d+)o\s*(.+?)I:\s*(\d+)o\s*(.+)$', ko)
    h = dict(br=br.rstrip('.'), mjesto=mj, tip=tip.capitalize(), stanje=st.capitalize(), napomena=nap, koord=ko, flag='ok')
    try:
        ld, lm = int(m.group(1)), num(m.group(2))[1]; od, om = int(m.group(3)), num(m.group(4))[1]
        h['raw'] = (ld, lm, od, om)
    except Exception:
        h['raw'] = None
    out.append(h)
grp = lambda h: re.sub(r'\s*\d+$', '', re.split(r'[-–(]', h['mjesto'])[0].strip().lower()).replace('vedine', 'vedrine').replace('zgrada kod ine', 'trilj').replace('kod ine', 'trilj')
def ll(ld, lm, od, om): return (ld + lm/60, od + om/60)
def ok_area(p): return 43.50 < p[0] < 43.70 and 16.55 < p[1] < 17.0
for h in out:
    if h['raw']:
        p = ll(*h['raw']); h['p'] = p if ok_area(p) else None
snap = {id(o): o.get('p') for o in out}
for h in out:
    nb = [snap[id(o)] for o in out if o is not h and snap[id(o)] and grp(o) == grp(h)]
    med = (statistics.median(x[0] for x in nb), statistics.median(x[1] for x in nb)) if len(nb) >= 4 else None
    if h.get('p') and (med is None or dist(h['p'], med) < 2.5): continue
    if not h['raw']: h['flag'] = 'nema'; h['p'] = None; continue
    ld, lm, od, om = h['raw']
    cands = [(43, lm, od, om)] if ld != 43 else []
    if lm == om: h['flag'] = 'nema'; h['p'] = None; continue
    s = f"{lm:05.2f}"
    for nlm in {float(s[1] + s[0] + s[2:])} | ({lm - 10} if lm >= 40 else set()):
        for nld in {43, ld}:
            if 0 <= nlm < 60: cands.append((nld, nlm, od, om))
    best = None
    for c in cands:
        p = ll(*c)
        if ok_area(p) and med and dist(p, med) < 2.5:
            d = min(dist(p, q) for q in nb)
            if d < 0.8 and (best is None or d < best[0]): best = (d, p, c)
    if best:
        h['p'] = best[1]; h['flag'] = 'ispravljeno'
        h['ispr'] = f"S: {best[2][0]}° {best[2][1]:.2f}' I: 0{best[2][2]}° {best[2][3]:.2f}'"
    elif h.get('p'):
        h['flag'] = 'sumnjivo'
    else:
        h['flag'] = 'nema'; h['p'] = None
res = []
for h in out:
    d = {k: h[k] for k in ('br', 'mjesto', 'tip', 'stanje', 'napomena', 'koord', 'flag')}
    if h.get('ispr'): d['ispr'] = h['ispr']
    d['lat'], d['lon'] = (round(h['p'][0], 6), round(h['p'][1], 6)) if h.get('p') else (None, None)
    res.append(d)
json.dump({"izvor": "Popis hidranata 2022. – DVD Trilj", "hidranti": res}, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
for d in res:
    if d['flag'] != 'ok': print(d['br'], d['mjesto'], d['koord'], '->', d['flag'], d.get('ispr', ''), d['lat'], d['lon'])
import collections; print(collections.Counter(d['flag'] for d in res))
