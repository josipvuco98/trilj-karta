// Stil detaljne karte u Apple izgledu (svijetli i tamni) iz @protomaps/basemaps.
// Pokretanje: npm i @protomaps/basemaps && node scripts/karta_stil.mjs
// {BASE} se u pregledniku zamijeni adresom karte, da sve radi i bez interneta.
import { LIGHT, DARK, layers } from '@protomaps/basemaps';
import { writeFileSync } from 'fs';
const APPLE = { ...LIGHT,
  background: '#f4f2ee', earth: '#f4f2ee',
  park_a: '#cfe9c2', park_b: '#c3e4b3', wood_a: '#d3ebc8', wood_b: '#c6e5b8', scrub_a: '#dcedcd', scrub_b: '#d3e8c2',
  hospital: '#f9e1e1', school: '#f4ece0', industrial: '#ebe8ef', pedestrian: '#eeebe5', zoo: '#d6ebcd', aerodrome: '#e8e6ee',
  water: '#a5d2f7', buildings: '#dcd7cf',
  highway: '#fcd16c', highway_casing_early: '#e7b04a', highway_casing_late: '#e7b04a',
  major: '#fff3c4', major_casing_early: '#e9cf86', major_casing_late: '#e9cf86',
  link: '#ffffff', link_casing: '#d9d3c9', minor_a: '#ffffff', minor_b: '#ffffff', minor_casing: '#dcd7cf',
  minor_service: '#ffffff', minor_service_casing: '#e2ddd5', other: '#ffffff',
  bridges_highway: '#fcd16c', bridges_major: '#fff3c4', bridges_minor: '#ffffff', bridges_link: '#ffffff', bridges_other: '#ffffff',
  roads_label_minor: '#6e6a66', roads_label_major: '#5c5753', city_label: '#1d1d1f', city_label_halo: '#ffffff',
  subplace_label: '#5d5d62', subplace_label_halo: '#ffffff', state_label_halo: '#ffffff', address_label: '#8a857f',
  boundaries: '#b4a7c9', railway: '#b9b5ae',
  landcover: { grassland: '#e2f0d5', barren: '#eeeae2', urban_area: '#ebe8e3', farmland: '#edf0dd', glacier: '#ffffff', scrub: '#e1edcf', forest: '#cfe8c3' },
};
const NOC = { ...DARK,
  background: '#1c1c1e', earth: '#1c1c1e', water: '#1b3654', buildings: '#2f2f33',
  park_a: '#1f2e22', park_b: '#21352a', wood_a: '#1e2c21', wood_b: '#203226',
  highway: '#a98439', major: '#5a5a5f', minor_a: '#46464a', minor_b: '#46464a', other: '#3d3d41',
  roads_label_minor: '#a1a1a6', roads_label_minor_halo: '#1c1c1e', roads_label_major: '#c7c7cc', roads_label_major_halo: '#1c1c1e',
  city_label: '#f2f2f7', city_label_halo: '#1c1c1e', subplace_label: '#c7c7cc', subplace_label_halo: '#1c1c1e',
};
function style(fl, dark) {
  const L = layers('protomaps', fl, { lang: 'hr' });
  const izoC = dark ? ['rgba(214,180,140,.28)', 'rgba(224,190,150,.5)', '#d9b48c', '#1c1c1e'] : ['rgba(150,105,60,.3)', 'rgba(150,100,50,.55)', '#93673c', '#f4f2ee'];
  const teren = [
    { id: 'sjencanje', type: 'hillshade', source: 'teren', paint: { 'hillshade-exaggeration': dark ? .55 : .5, 'hillshade-shadow-color': dark ? 'rgba(0,0,0,.6)' : 'rgba(70,60,45,.55)', 'hillshade-highlight-color': dark ? 'rgba(255,255,255,.06)' : 'rgba(255,255,255,.45)', 'hillshade-accent-color': 'rgba(0,0,0,0)' } },
    { id: 'slojnice', type: 'line', source: 'izo', minzoom: 13.5, filter: ['!=', ['%', ['get', 'h'], 50], 0], paint: { 'line-color': izoC[0], 'line-width': ['interpolate', ['linear'], ['zoom'], 14, .5, 17, 1] } },
    { id: 'slojnice_50', type: 'line', source: 'izo', minzoom: 11.5, filter: ['==', ['%', ['get', 'h'], 50], 0], paint: { 'line-color': izoC[1], 'line-width': ['interpolate', ['linear'], ['zoom'], 12, .6, 17, 1.5] } },
  ];
  const izoLab = { id: 'slojnice_brojevi', type: 'symbol', source: 'izo', minzoom: 13.5, filter: ['==', ['%', ['get', 'h'], 50], 0],
    layout: { 'symbol-placement': 'line', 'symbol-spacing': 320, 'text-field': ['to-string', ['get', 'h']], 'text-font': ['Noto Sans Regular'], 'text-size': 10, 'text-max-angle': 30, 'text-padding': 4 },
    paint: { 'text-color': izoC[2], 'text-halo-color': izoC[3], 'text-halo-width': 1.4 } };
  const ad = L.find(l => l.id === 'address_label'); if (ad) ad.minzoom = 17; // kućni brojevi malo ranije
  const i1 = L.findIndex(l => l.id === 'water'); L.splice(i1, 0, ...teren);
  const i2 = L.findIndex(l => l.id === 'address_label'); L.splice(i2, 0, izoLab);
  return {
    version: 8, glyphs: '{BASE}vendor/protomaps/fonts/{fontstack}/{range}.pbf', sprite: '{BASE}vendor/protomaps/sprites/' + (dark ? 'dark' : 'light'),
    sources: {
      protomaps: { type: 'vector', tiles: ['{BASE}tiles/karta/{z}/{x}/{y}.pbf'], minzoom: 0, maxzoom: 15, bounds: [16.5, 43.46, 17.05, 43.75],
        attribution: '© <a href="https://openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>, <a href="https://protomaps.com" target="_blank" rel="noopener">Protomaps</a>' },
      teren: { type: 'raster-dem', encoding: 'terrarium', tiles: ['{BASE}tiles/teren/{z}/{x}/{y}.png'], tileSize: 256, minzoom: 8, maxzoom: 12, bounds: [16.55, 43.49, 17.0, 43.72], attribution: 'Reljef © Copernicus DEM' },
      izo: { type: 'geojson', data: { type: 'FeatureCollection', features: [] } },
    },
    layers: L,
  };
}
writeFileSync('data/karta-svijetla.json', JSON.stringify(style(APPLE, false)));
writeFileSync('data/karta-tamna.json', JSON.stringify(style(NOC, true)));
console.log('ok');
