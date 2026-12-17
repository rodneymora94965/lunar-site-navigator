// Extracción del Diviner Polar Cumulative Product (producto diurno por longitud subsolar) por lecturas
// HTTP Range, sin bajar los archivos de ~200 MB. Se corrió en la consola del navegador, en una página
// de pds-geosciences.wustl.edu (17-dic-2026). Resultado: datos/diviner_pcp_diurno_3x3.json
// (por punto y bin: [temperatura bolométrica media de los píxeles de una ventana 3x3 de 240 m, número de píxeles]).
// Formato de los archivos (etiqueta PDS3): registros de 59 bytes "x, y, clon, clat, tbol", x e y normalizados
// por 1737,4 km (estereográfica polar), ordenados por x y luego y; los bins vacíos se omiten.
const BASE = 'https://pds-geosciences.wustl.edu/lro/urn-nasa-pds-lro_diviner_derived1/data_derived_pcp/diurnal/slon/pols/';
const RL = 59, PX = 240 / 1737400, B = 48;
const P = {"14":[-89.97832,18.0767],"456":[-89.69654,-120.8512],"PCB03":[-83.563,-68.2009],"HW02":[-86.8076,-21.7194],
  "MMA01":[-85.9425,-0.94365],"MMP06":[-84.5961,30.4525],"MMO01":[-85.416,31.8506],"NR107":[-85.1978,37.1774],
  "NR208":[-83.9064,57.8114],"dGR203":[-88.1408,-71.6955],"SP07":[-87.1306,127.857]};
function xyn(lat, lon) { const th = (90 + lat) * Math.PI / 180; const rho = 2 * Math.tan(th / 2);
  return [rho * Math.sin(lon * Math.PI / 180), rho * Math.cos(lon * Math.PI / 180)]; }
async function get(u, a, b) { for (let k = 0; k < 5; k++) { try { const r = await fetch(u, {headers: {Range: `bytes=${a}-${b}`}});
  if (r.status == 206) return await r.text(); } catch (e) {} await new Promise(s => setTimeout(s, 700 * (k + 1))); } throw new Error('fetch'); }
function recs(s) { return s.split('\r\n').filter(l => l.length > 40).map(l => { const p = l.split(','); return {x: +p[0], y: +p[1], t: +p[4]}; }); }
const less = (q, kx, ky) => q.x < kx - 1e-9 || (Math.abs(q.x - kx) <= 1e-9 && q.y < ky);
async function blk(u, i, N) { const j = Math.min(i + B, N + 1); return recs(await get(u, i * RL, j * RL - 1)).map((q, k) => ({...q, i: i + k})); }
// primer registro >= (kx, ky) por búsqueda con interpolación sobre bloques de 48 registros
async function buscar(u, N, kx, ky, c) { let lo = 1, hi = N, xlo = c.x0, xhi = c.x1;
  for (let it = 0; it < 50; it++) { let g; if (hi - lo <= B) g = lo; else { const f = (kx - xlo) / (xhi - xlo);
      g = Math.round(lo + Math.max(0.02, Math.min(0.98, isFinite(f) ? f : 0.5)) * (hi - lo)); g = Math.max(lo, Math.min(hi - B + 1, g)); }
    const b = await blk(u, g, N); if (!b.length) return []; const first = b[0], last = b[b.length - 1];
    if (!less(first, kx, ky)) { if (g == lo) return b; hi = g; xhi = first.x; continue; }
    if (less(last, kx, ky)) { lo = last.i + 1; xlo = last.x; if (lo > N) return []; continue; }
    return b.filter(q => !less(q, kx, ky)); } return []; }
// píxeles de la ventana 3x3 (±1,5 píxeles) alrededor del punto
async function unPunto(u, N, n, c) { const [xt, yt] = xyn(...P[n]); const vals = [];
  await Promise.all([-1, 0, 1].map(async dc => { const cx = xt + dc * PX;
    const b0 = await buscar(u, N, cx - PX / 2, -1, c); if (!b0.length) return; const colx = b0[0].x; if (Math.abs(colx - cx) >= PX / 2) return;
    const b = await buscar(u, N, colx, yt - 1.5 * PX, c);
    for (const q of b) if (Math.abs(q.x - colx) < 1e-9 && Math.abs(q.y - yt) <= 1.5 * PX) vals.push(q.t); })); return vals; }
async function correr() { const res = {}; for (const est of ['sum', 'win']) for (let b = 1; b <= 96; b++) {
    const u = BASE + `pcp_avg_tbol_pols_${est}_slon${String(b).padStart(2, '0')}_240.tab`;
    const r = await fetch(u, {headers: {Range: 'bytes=0-0'}}); const N = Math.floor(+r.headers.get('Content-Range').split('/')[1] / RL) - 1;
    const c = {x0: recs(await get(u, RL, 2 * RL - 1))[0].x, x1: recs(await get(u, N * RL, (N + 1) * RL - 1))[0].x};
    for (const n of Object.keys(P)) { const v = await unPunto(u, N, n, c);
      if (v.length) (res[n] ??= {})[est + b] = [+(v.reduce((a, t) => a + t, 0) / v.length).toFixed(2), v.length]; } }
  return res; }
// uso: const datos = await correr(); copy(JSON.stringify(datos));
