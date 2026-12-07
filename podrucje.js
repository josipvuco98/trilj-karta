// Operativno područje DVD Trilj (granica Grada Trilja, 26 naselja) i 3D model svih zgrada unutar njega.
// Podaci: data/podrucje.json i data/zgrade.json (scripts/zgrade.py iz OpenStreetMapa).
(() => {
'use strict';
const T = window.TRILJ; if (!T) return;
const { map, lc, esc } = T;
const $ = id => document.getElementById(id);
const getJSON = u => fetch(u).then(r => { if (!r.ok) throw new Error(u + ' ' + r.status); return r.json(); });
const pP = getJSON('data/podrucje.json'), pZ = getJSON('data/zgrade.json');
pP.catch(e => console.warn('Granica područja nije učitana', e)); pZ.catch(e => console.warn('Zgrade nisu učitane', e));

// vrste zgrada: naziv, boja „po vrsti”, boja zidova u prirodnom prikazu
const VR = {
  s: ['Stambena', '#ff9f0a', '#efe8dc'], p: ['Pomoćna (garaža, šupa)', '#a2845e', '#e4dccd'], g: ['Gospodarska', '#c9a86a', '#e2d9c6'],
  j: ['Javna (škola, vrtić…)', '#007aff', '#eef0f2'], v: ['Vjerska', '#af52de', '#f3efe6'], i: ['Industrijska, skladište', '#8e8e93', '#d9d9dc'],
  o: ['Poslovna, trgovina', '#30b0c7', '#e9edee'], x: ['Ostalo', '#c7c7cc', '#e6e6e6'] };
const fmt = n => Math.round(n).toLocaleString('hr-HR');

// ---------- geometrija pomoćne funkcije ----------
const KX = lat => 111320 * Math.cos(lat * Math.PI / 180), KY = 110574;
function ringArea(r) { // m², r = [[lat,lon],…]
  const kx = KX(r[0][0]); let s = 0;
  for (let i = 0, n = r.length; i < n; i++) { const a = r[i], b = r[(i + 1) % n]; s += a[1] * kx * b[0] * KY - b[1] * kx * a[0] * KY; }
  return Math.abs(s) / 2;
}
function zgrada(Z, i) { // dekodira tlocrt jedne zgrade u [[lat,lon],…]
  const f = Z.z[i][7], o = Z.o, r = [];
  for (let k = 0; k < f.length; k += 2) r.push([o[0] + f[k] / 1e6, o[1] + f[k + 1] / 1e6]);
  return r;
}
function opisZgrade(Z, i) {
  const [v, h, est, ni, ime, opis, A] = Z.z[i], r = zgrada(Z, i);
  const c = r.reduce((s, p) => [s[0] + p[0] / r.length, s[1] + p[1] / r.length], [0, 0]);
  const naziv = ime || (opis ? opis[0].toUpperCase() + opis.slice(1) : 'Zgrada');
  return `<div class="zi-h"><span class="zi-dot" style="background:${VR[v][1]}"></span><b>${esc(naziv)}</b></div>` +
    `<div class="zi-g"><span>Vrsta</span><span>${esc(VR[v][0])}${ime && opis ? ' · ' + esc(opis) : ''}</span>` +
    `<span>Visina</span><span>${String(h).replace('.', ',')} m${est ? ' <i>(procjena)</i>' : ''}</span>` +
    `<span>Tlocrt</span><span>${fmt(A)} m²</span>` +
    `<span>Naselje</span><span>${esc(Z.naselja[ni] || '–')}</span>` +
    `<span>Izvor</span><span>${Z.z[i][8] ? 'tlocrt sa satelitske snimke' : 'OpenStreetMap'}</span></div>` +
    `<div class="zi-f"><a href="https://www.google.com/maps/dir/?api=1&destination=${c[0].toFixed(6)},${c[1].toFixed(6)}" target="_blank" rel="noopener">Navigiraj</a> · ${c[0].toFixed(5)}, ${c[1].toFixed(5)}</div>`;
}

// ---------- stil ----------
document.head.insertAdjacentHTML('beforeend', `<style>
.leaflet-podrucje-pane{pointer-events:none}
.zi-h{display:flex;align-items:center;gap:8px;font-size:16px;letter-spacing:-.01em;margin-bottom:6px}
.zi-dot{width:12px;height:12px;border-radius:4px;flex:none;box-shadow:inset 0 0 0 .5px rgba(0,0,0,.2)}
.zi-g{display:grid;grid-template-columns:auto 1fr;gap:3px 12px;font-size:14px;line-height:1.35}
.zi-g>span:nth-child(odd){color:var(--label2)}
.zi-g i{color:var(--label2);font-style:normal}
.zi-f{margin-top:8px;font-size:13px;color:var(--label2);font-variant-numeric:tabular-nums}
#zInfo{position:absolute;left:50%;top:calc(var(--bar-top) + var(--bar-h) + 10px);width:min(340px,calc(100% - 20px));border-radius:var(--r-m);padding:12px 40px 12px 14px;
  transform:translateX(-50%) scale(.96);opacity:0;pointer-events:none;transition:opacity .18s ease-out,transform .25s cubic-bezier(.2,.9,.25,1);transform-origin:50% 0}
#zInfo.show{opacity:1;transform:translateX(-50%) scale(1);pointer-events:auto}
#zInfo .x{position:absolute;top:8px;right:8px;width:28px;height:28px;border:0;border-radius:50%;background:var(--fill);color:var(--label2);display:grid;place-items:center;cursor:pointer}
#zInfo .x svg{width:11px;height:11px}
#v3z{flex-wrap:wrap;row-gap:8px}
#v3leg{display:none;flex-wrap:wrap;gap:4px 12px;margin-top:8px;font-size:12px;color:var(--label2)}
#v3leg.show{display:flex}
#v3leg span{display:inline-flex;align-items:center;gap:5px}
#v3leg i{width:10px;height:10px;border-radius:3px;display:inline-block}
.ico.orange{background:#ff9500}
@media (prefers-reduced-motion:reduce){#zInfo{transition:opacity .15s}}
</style>`);

// ---------- 2D: granica, granice naselja, zgrade po vrsti ----------
map.createPane('podrucje').style.zIndex = 390;
const rnd = L.svg({ pane: 'podrucje', padding: .5 });
const gGr = L.layerGroup().addTo(map), gNas = L.layerGroup(), gZ = L.layerGroup();
lc.addOverlay(gGr, 'Granica operativnog područja');
lc.addOverlay(gNas, 'Granice naselja');
lc.addOverlay(gZ, 'Zgrade po vrsti (dodirni za podatke)');

pP.then(P => {
  const world = [[-89, -179], [-89, 179], [89, 179], [89, -179]];
  L.polygon([world, ...P.granica], { renderer: rnd, pane: 'podrucje', stroke: false, fillColor: '#1c1c1e', fillOpacity: .16, interactive: false }).addTo(gGr);
  for (const r of P.granica) {
    L.polygon(r, { renderer: rnd, pane: 'podrucje', fill: false, color: '#fff', weight: 7, opacity: .85, interactive: false }).addTo(gGr);
    L.polygon(r, { renderer: rnd, pane: 'podrucje', fill: false, color: '#d70015', weight: 3, interactive: false }).addTo(gGr);
  }
  for (const n of P.naselja) for (const r of n.g)
    L.polygon(r, { fill: false, color: '#d70015', weight: 1.5, opacity: .7, dashArray: '5 5' }).bindTooltip(esc(n.ime), { sticky: true }).addTo(gNas);
}).catch(() => {});

let z2d = false;
function zgrade2d() {
  if (z2d) return; z2d = true;
  pZ.then(Z => {
    const cv = L.canvas({ padding: .3, tolerance: 3 });
    Z.z.forEach((b, i) => L.polygon(zgrada(Z, i), { renderer: cv, color: '#00000055', weight: .6, fillColor: VR[b[0]][1], fillOpacity: .75 })
      .bindPopup(() => opisZgrade(Z, i), { maxWidth: 300 }).addTo(gZ));
  });
}
map.on('overlayadd', e => {
  if (e.layer !== gZ) return; zgrade2d();
  if (map.getZoom() < 15) map.setZoom(15);
});

// ---------- izbornik: sekcija „Operativno područje” ----------
const sec = document.createElement('section'); sec.className = 'sec'; sec.id = 'secPod';
sec.innerHTML = `<h3>Operativno područje DVD Trilj</h3>
  <div class="card">
    <div class="kv"><span>Područje</span><b>Grad Trilj</b></div>
    <div class="kv"><span>Površina</span><b id="podA">…</b></div>
    <div class="kv"><span>Naselja</span><b id="podN">…</b></div>
    <div class="kv"><span>Zgrade</span><b id="podZ">…</b></div>
    <button class="rowb" id="bPodFit"><span class="ico red"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"><path d="M4 6.5 9 4l6 2.5L20 4v13.5L15 20l-6-2.5L4 20z"/></svg></span><span class="t">Prikaži cijelo područje</span><svg class="chev" viewBox="0 0 8 14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m1 1 6 6-6 6"/></svg></button>
    <button class="rowb" id="bPod3d"><span class="ico orange"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linejoin="round"><path d="M12 3 4 7.5v9L12 21l8-4.5v-9z"/><path d="M4 7.5 12 12l8-4.5M12 12v9"/></svg></span><span class="t">3D model zgrada</span><svg class="chev" viewBox="0 0 8 14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m1 1 6 6-6 6"/></svg></button>
  </div>
  <p class="foot">Granica je administrativna granica Grada Trilja, unutar koje DVD Trilj pokriva 26 naselja. U 3D prikazu dodirni zgradu za vrstu, visinu i naselje. Tlocrti su iz OpenStreetMapa; visina je procjena prema vrsti i tlocrtu kad u OSM-u nije upisana.</p>`;
const stat = $('status')?.closest('.sec');
stat ? stat.before(sec) : $('panel')?.querySelector('.sh-body')?.append(sec);
pP.then(P => {
  $('podA').textContent = fmt(P.granica.reduce((s, r) => s + ringArea(r), 0) / 1e6) + ' km²';
  $('podN').textContent = P.naselja.length || '26';
}).catch(() => { $('podA').textContent = '–'; $('podN').textContent = '26'; });
pZ.then(Z => { $('podZ').textContent = fmt(Z.z.length); }).catch(() => { $('podZ').textContent = '–'; });
$('bPodFit').onclick = () => pP.then(P => {
  T.sheet?.close(); if (!map.hasLayer(gGr)) map.addLayer(gGr);
  map.flyToBounds(L.latLngBounds(P.granica.flat()), { padding: [30, 30], duration: .8 });
});
$('bPod3d').onclick = async () => {
  await T.open3d();
  const V3 = T.V3; if (!V3.ready) return;
  const c = map.getZoom() >= 14 ? map.getCenter() : L.latLng(43.6165, 16.7236); // Trilj centar
  const [x, z] = V3.xz(c.lat, c.lng), y = V3.hAt(c.lat, c.lng) / V3.U * V3.ex;
  V3.ctr.target.set(x, y, z); V3.cam.position.set(x - 3, y + 4.5, z + 6); V3.ctr.update();
};

// ---------- 3D ----------
T.on3d = async V3 => {
  let P = null, Z = null;
  try { [P, Z] = await Promise.all([pP.catch(() => null), pZ.catch(() => null)]); } catch (e) {}
  const { scene, xz, hAt, U, cam, ctr } = V3;
  const GR = [], GG = []; // ciljevi za promjenu naglaska visine: [Float32 pozicije, g (m terena), o (m iznad)]

  // --- granica kao prozirni crveni zastor ---
  const grG = new THREE.Group(); scene.add(grG);
  if (P) for (const r of P.granica) {
    const pts = [];
    for (let i = 0; i < r.length - 1; i++) { // zgusni na ~30 m
      const a = r[i], b = r[i + 1], d = Math.hypot((b[0] - a[0]) * KY, (b[1] - a[1]) * KX(a[0])), n = Math.max(1, Math.ceil(d / 30));
      for (let k = 0; k < n; k++) pts.push([a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n]);
    }
    pts.push(pts[0]);
    const N = pts.length, pos = new Float32Array(N * 6), al = new Float32Array(N * 2), g = new Float32Array(N * 2), o = new Float32Array(N * 2), idx = [];
    pts.forEach(([la, lo], i) => { const [x, z] = xz(la, lo), h = hAt(la, lo);
      pos.set([x, 0, z, x, 0, z], i * 6); al.set([.75, 0], i * 2); g.set([h, h], i * 2); o.set([-4, 90], i * 2);
      if (i < N - 1) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); });
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('a', new THREE.BufferAttribute(al, 1)); geo.setIndex(idx);
    const mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { c: { value: new THREE.Color(0xff2d2d) } },
      vertexShader: 'attribute float a;varying float v;void main(){v=a;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader: 'uniform vec3 c;varying float v;void main(){gl_FragColor=vec4(c,v*v*1.2);}' });
    grG.add(new THREE.Mesh(geo, mat)); GR.push([geo, g, o]);
    // tanka linija po tlu
    const lp = new Float32Array(N * 3), lg = new Float32Array(N), lo2 = new Float32Array(N).fill(3);
    pts.forEach(([la, lo], i) => { const [x, z] = xz(la, lo); lp.set([x, 0, z], i * 3); lg[i] = hAt(la, lo); });
    const lgeo = new THREE.BufferGeometry(); lgeo.setAttribute('position', new THREE.BufferAttribute(lp, 3));
    grG.add(new THREE.Line(lgeo, new THREE.LineBasicMaterial({ color: 0xd70015 }))); GR.push([lgeo, lg, lo2]);
  }

  // --- zgrade: jedna geometrija za sve, ravni normali, boja po vrhu ---
  let zMesh = null, vStart = null, partRoof = null, cols = null, sel = -1, byType = false;
  if (Z) {
    const n = Z.z.length, P3 = [], Nm = [], Gm = [], Om = [], Rf = []; vStart = new Uint32Array(n + 1);
    const tri = (A, B, C, roof) => { // A,B,C = [x, g, o, z]
      if (roof === 1 && (B[3] - A[3]) * (C[0] - A[0]) - (B[0] - A[0]) * (C[3] - A[3]) < 0) [B, C] = [C, B]; // kosine krova prema gore
      for (const v of [A, B, C]) { P3.push(v[0], 0, v[3]); Gm.push(v[1]); Om.push(v[2]); Rf.push(roof); }
    };
    const hash = i => ((i * 2654435761) >>> 0) / 4294967296;
    for (let i = 0; i < n; i++) {
      vStart[i] = Gm.length;
      const [v, h] = Z.z[i], r = zgrada(Z, i);
      let pts = r.map(([la, lo]) => xz(la, lo)), hs = r.map(([la, lo]) => hAt(la, lo));
      let S = 0; for (let k = 0; k < pts.length; k++) { const a = pts[k], b = pts[(k + 1) % pts.length]; S += a[0] * b[1] - b[0] * a[1]; }
      if (S > 0) { pts.reverse(); hs.reverse(); } // zidovi okrenuti prema van
      const gb = Math.min(...hs), gt = Math.max(...hs), m = pts.length;
      const sides = pts.map((a, k) => { const b = pts[(k + 1) % m]; return Math.hypot(b[0] - a[0], b[1] - a[1]) * U; });
      const pitched = m === 4 && 'spgv'.includes(v) && Z.z[i][6] < 450 && h < 16;
      let roofH = 0;
      if (pitched) roofH = Math.min(3.2, Math.max(1, Math.min(sides[0] + sides[2], sides[1] + sides[3]) / 2 * 0.22));
      const wall = Math.max(2.2, h - roofH);
      const W = (p, o) => [p[0], gt, wall + o, p[1]], B = p => [p[0], gb, -1.5, p[1]];
      for (let k = 0; k < m; k++) { const a = pts[k], b = pts[(k + 1) % m];
        tri(B(a), B(b), W(b, 0), 0); tri(B(a), W(b, 0), W(a, 0), 0); }
      if (pitched) {
        let p = pts; if (sides[0] + sides[2] < sides[1] + sides[3]) p = [pts[1], pts[2], pts[3], pts[0]]; // sljeme uz dulje stranice
        const mid = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
        let R1 = mid(p[1], p[2]), R0 = mid(p[3], p[0]);
        const hip = v === 's' && hash(i) < .6; // četverovodno ili dvovodno krovište
        if (hip) {
          const L2 = Math.hypot(R1[0] - R0[0], R1[1] - R0[1]), short = Math.hypot(p[2][0] - p[1][0], p[2][1] - p[1][1]) / 2;
          const t = Math.min(short / L2, .45), d = [(R1[0] - R0[0]) * t, (R1[1] - R0[1]) * t];
          R0 = [R0[0] + d[0], R0[1] + d[1]]; R1 = [R1[0] - d[0], R1[1] - d[1]];
        }
        const E = q => W(q, 0), Rr = q => W(q, roofH);
        tri(E(p[0]), E(p[1]), Rr(R1), 1); tri(E(p[0]), Rr(R1), Rr(R0), 1);
        tri(E(p[2]), E(p[3]), Rr(R0), 1); tri(E(p[2]), Rr(R0), Rr(R1), 1);
        tri(E(p[1]), E(p[2]), Rr(R1), hip ? 1 : 2); tri(E(p[3]), E(p[0]), Rr(R0), hip ? 1 : 2);
      } else {
        const ix = THREE.ShapeUtils.triangulateShape(pts.map(q => new THREE.Vector2(q[0], q[1])), []);
        for (const [a, b, c] of ix) {
          const A = W(pts[a], 0), Bq = W(pts[b], 0), C = W(pts[c], 0);
          const up = (Bq[3] - A[3]) * (C[0] - A[0]) - (Bq[0] - A[0]) * (C[3] - A[3]);
          up >= 0 ? tri(A, Bq, C, 3) : tri(A, C, Bq, 3);
        }
      }
    }
    vStart[n] = Gm.length;
    const geo = new THREE.BufferGeometry(), pos = new Float32Array(P3);
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    cols = new Float32Array(pos.length); geo.setAttribute('color', new THREE.BufferAttribute(cols, 3));
    partRoof = Uint8Array.from(Rf);
    GG.push([geo, Float32Array.from(Gm), Float32Array.from(Om)]);
    zMesh = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ vertexColors: true }));
    scene.add(zMesh);
  }

  // boje
  const C = new THREE.Color(), CR = [new THREE.Color('#b4553d'), new THREE.Color('#a84b36'), new THREE.Color('#c0654c'), new THREE.Color('#9d5a45')];
  const CF = new THREE.Color('#a7a49d'), CS = new THREE.Color('#ff3b30');
  function paint(i) {
    const v = Z.z[i][0], rr = CR[(i * 7) % 4];
    for (let k = vStart[i]; k < vStart[i + 1]; k++) {
      const part = partRoof[k];
      if (i === sel) C.copy(CS).lerp(new THREE.Color(1, 1, 1), part ? 0 : .25);
      else if (byType) C.set(VR[v][1]).multiplyScalar(part === 1 ? .78 : 1);
      else if (part === 1) C.copy(rr);
      else if (part === 3) C.copy('spg'.includes(v) ? rr : CF);
      else C.set(VR[v][2]);
      cols.set([C.r, C.g, C.b], k * 3);
    }
  }
  function paintAll() { if (!zMesh) return; for (let i = 0; i < Z.z.length; i++) paint(i); zMesh.geometry.attributes.color.needsUpdate = true; }
  paintAll();

  // naglasak visine: teren × ex, zgrade u stvarnoj visini
  let lastEx = null;
  V3.onEx = ex => {
    if (ex === lastEx) return; lastEx = ex;
    for (const [geo, g, o] of [...GR, ...GG]) {
      const p = geo.attributes.position.array;
      for (let k = 0; k < g.length; k++) p[k * 3 + 1] = (g[k] * ex + o[k]) / U;
      geo.attributes.position.needsUpdate = true; geo.computeBoundingSphere();
    }
    if (zMesh && !zMesh.geometry.attributes.normal) zMesh.geometry.computeVertexNormals();
  };
  V3.onEx(V3.ex);

  // bliski pogled: blizu i do 25 m
  ctr.minDistance = .25;
  const prevFrame = V3.onFrame;
  V3.onFrame = (w, h) => {
    prevFrame?.(w, h);
    const d = cam.position.distanceTo(ctr.target), near = Math.min(.5, Math.max(.01, d * .01));
    if (Math.abs(cam.near - near) > near * .2) { cam.near = near; cam.updateProjectionMatrix(); }
    // hidranti: manji kad je kamera blizu, da ne prekriju zgrade
    const s = Math.min(1, Math.max(.07, d / 45));
    if (V3.H3 && (s !== hydS || V3.ex !== hydEx)) { hydS = s; hydEx = V3.ex;
      for (const [p, st, b] of V3.H3) { const y = hAt(p[0], p[1]) / U * V3.ex;
        st.scale.set(s, 1.2 * s, s); st.position.y = y + .6 * s; b.scale.setScalar(s); b.position.y = y + 1.3 * s; } }
  };
  let hydS = 1, hydEx = null;

  // --- upravljanje u 3D traci ---
  const dock = $('v3dock'), help = $('v3help');
  const row = document.createElement('div'); row.className = 'v3row'; row.id = 'v3z';
  const sw = (id, t, on) => `<label>${t} <span class="sw-t"><input id="${id}" type="checkbox"${on ? ' checked' : ''}><span></span></span></label>`;
  row.innerHTML = (Z ? sw('v3zg', 'Zgrade', 1) + sw('v3zv', 'Boje po vrsti', 0) : '') + (P ? sw('v3gr', 'Granica', 1) : '');
  const leg = document.createElement('div'); leg.id = 'v3leg';
  leg.innerHTML = Object.values(VR).map(([n, c]) => `<span><i style="background:${c}"></i>${esc(n)}</span>`).join('');
  help ? help.before(row, leg) : dock.append(row, leg);
  if (Z) {
    $('v3zg').onchange = e => { zMesh.visible = e.target.checked; if (!zMesh.visible) hideInfo(); };
    $('v3zv').onchange = e => { byType = e.target.checked; leg.classList.toggle('show', byType); paintAll(); };
  }
  if (P) $('v3gr').onchange = e => grG.visible = e.target.checked;

  // --- dodir zgrade: podaci ---
  const info = document.createElement('div'); info.id = 'zInfo'; info.className = 'glass'; info.setAttribute('role', 'dialog'); info.setAttribute('aria-live', 'polite');
  $('v3d').append(info);
  function hideInfo() { info.classList.remove('show'); if (sel >= 0) { const s = sel; sel = -1; paint(s); zMesh.geometry.attributes.color.needsUpdate = true; } }
  function showInfo(i) {
    const old = sel; sel = i; if (old >= 0) paint(old); paint(i); zMesh.geometry.attributes.color.needsUpdate = true;
    info.innerHTML = opisZgrade(Z, i) + '<button class="x" aria-label="Zatvori"><svg viewBox="0 0 12 12" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M2 2l8 8M10 2l-8 8"/></svg></button>';
    info.querySelector('.x').onclick = hideInfo; info.classList.add('show');
  }
  if (Z) {
    const ray = new THREE.Raycaster(), pt = new THREE.Vector2(); let down = null;
    const cvs = V3.R.domElement;
    cvs.addEventListener('pointerdown', e => { down = e.isPrimary ? [e.clientX, e.clientY, performance.now()] : null; });
    cvs.addEventListener('pointerup', e => {
      if (!down || !zMesh.visible) return; const [x0, y0, t0] = down; down = null;
      if (Math.hypot(e.clientX - x0, e.clientY - y0) > 8 || performance.now() - t0 > 500) return;
      const rc = cvs.getBoundingClientRect(); pt.set((e.clientX - rc.left) / rc.width * 2 - 1, -(e.clientY - rc.top) / rc.height * 2 + 1);
      ray.setFromCamera(pt, cam);
      const hit = ray.intersectObject(zMesh, false)[0];
      if (!hit) return hideInfo();
      const vi = hit.face.a; let lo = 0, hi = Z.z.length - 1; // binarno: kojoj zgradi pripada vrh
      while (lo < hi) { const md = (lo + hi + 1) >> 1; vStart[md] <= vi ? lo = md : hi = md - 1; }
      showInfo(lo);
    });
  }
  $('v3x').addEventListener('click', hideInfo);
};
if (T.V3?.ready) T.on3d(T.V3); // 3D je otvoren prije nego što se ova skripta učitala
})();
