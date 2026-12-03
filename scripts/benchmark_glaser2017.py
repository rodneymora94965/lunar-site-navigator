#!/usr/bin/env python3
"""Prueba contra un estudio publicado: Gläser et al. (2017), "Illumination conditions at the lunar poles:
Implications for future exploration", Planetary and Space Science (preprint NASA NTRS 20170007365, tablas 1 y 2).

Ellos: mapa LOLA de 20 m, cada hora del 1-ene-2017 al 1-ene-2037 (ciclo de precesion de 18,6 anos),
observador en el suelo (tabla 1) y a 2 m (tabla 2). Publican, para el mejor pixel de cada zona:
  - iluminacion media (fraccion del disco solar visible, promediada)     -> 'ilum'
  - visibilidad solar (alguna parte del disco visible)                    -> 'vis'
  - mayor tiempo seguido en sombra total, en horas                        -> 'sombra_h'

Nosotros: el motor (src/motor_sitio.py) en sus mismas coordenadas, mismas fechas, misma altura.
Como su punto es el MEJOR pixel de SU mapa (y el nuestro es otro mapa), se reporta el valor en el punto
y el rango al mover +-100 m. Criterio (decidido antes de correrlo): la cifra publicada debe caer dentro
de nuestro rango +-100 m, o a menos de 5 puntos de su borde; lo demas se documenta como diferencia.

Contexto para leer el resultado (misma tabla 1 del articulo): en Connecting Ridge C1, a nivel del suelo,
Glaser da 76,0 %, Mazarico et al. 2011 (mapa de 240 m) 89,0 % y Speyerer & Robinson 2013 (imagenes) 64,2 %.
Entre estudios publicados hay hasta 25 puntos de diferencia en el mismo lugar.

Uso (en la PC, donde estan datos/ y kernels/):
  python scripts/benchmark_glaser2017.py                 -> tabla en pantalla
  python scripts/benchmark_glaser2017.py --csv salida.csv
"""
import argparse, csv, math, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import horizon2 as hz  # noqa: E402
import motor_sitio as m  # noqa: E402

AU_KM, SUN_R_KM = 149597870.7, 696000.0
DESDE, ANIOS = "2017-01-01", 20.0

# (zona, altura m, lat, lon E, ilum %, vis %, sombra_h)  -- Glaser et al. 2017, tablas 1 y 2 ("This study")
PUBLICADO = [
    ("Connecting Ridge C1", 0.0, -89.4505, 222.84, 76.0, 81.3, 268),
    ("Connecting Ridge C2", 0.0, -89.3157, 245.94, 75.6, 80.6, 166),
    ("Shackleton (S)",      0.0, -89.7849, 203.97, 81.0, 85.5, 221),
    ("Connecting Ridge C1", 2.0, -89.4398, 222.83, 88.0, 92.1, 112),
    ("Connecting Ridge C2", 2.0, -89.3130, 245.98, 78.1, 82.0, 165),
    ("Shackleton (S)",      2.0, -89.6866, 197.19, 85.5, 89.4, 66),
    ("Shackleton (S)",      2.0, -89.7815, 204.70, 82.1, 89.8, 65),
]


def disc_fraction(mg, r):
    d = np.clip(np.abs(mg) / r, 0, 1)
    seg = (np.arccos(d) - d * np.sqrt(1 - d * d)) / np.pi
    f = np.where(mg >= 0, 1 - seg, seg)
    return np.where(mg >= r, 1.0, np.where(mg <= -r, 0.0, f))


def cifras(S, azs, H, lat, lon):
    sa, se = hz.az_el(S, lat, lon)
    mg = se - np.interp(sa % 360, np.r_[azs, 360.0], np.r_[H, H[0]])
    r = np.degrees(np.arctan(SUN_R_KM / np.linalg.norm(S, axis=1)))
    f = disc_fraction(mg, r)
    algo = f > 0
    return 100 * f.mean(), 100 * algo.mean(), hz.longest_false(algo, 1.0)  # sombra total, en horas


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--csv"); p.add_argument("--paso-rango", type=int, default=3, help="paso en horas para el rango +-100 m")
    a = p.parse_args()
    S, _ = m.efemerides(ANIOS, DESDE)
    filas = []
    for zona, alt, lat, lon, ilum, vis, sombra in PUBLICADO:
        x, y = hz.xy_from_latlon(lat, lon)
        T, info = m.cargar_terreno(x, y)
        azs, H = hz.horizon(T, x, y, alt)
        i0, v0, s0 = cifras(S, azs, H, lat, lon)
        g = []
        Sr = S[::a.paso_rango]
        for dy in m.OFFS:
            for dx in m.OFFS:
                la, lo = hz.latlon_from_xy(x + dx, y + dy)
                a2, H2 = hz.horizon(T, x + dx, y + dy, alt)
                g.append(cifras(Sr, a2, H2, la, lo)[:2])
        g = np.array(g)
        lo_i, hi_i = g[:, 0].min(), g[:, 0].max()
        dentro = lo_i - 5 <= ilum <= hi_i + 5
        fila = dict(zona=zona, altura_m=alt, lat=lat, lon=lon, mapa_5m=",".join(info["fino_en_el_punto"]) or "no (80 m)",
                    ilum_pub=ilum, ilum_nuestra=round(i0, 1), ilum_rango=f"{lo_i:.1f}-{hi_i:.1f}",
                    vis_pub=vis, vis_nuestra=round(v0, 1), sombra_h_pub=sombra, sombra_h_nuestra=round(s0),
                    criterio="cumple" if dentro else "NO cumple")
        filas.append(fila)
        print(f"{zona:22s} {alt:>3.0f} m | ilum pub {ilum:5.1f} | nuestra {i0:5.1f} (rango {lo_i:5.1f}-{hi_i:5.1f}) | "
              f"vis {vis:5.1f}/{v0:5.1f} | sombra h {sombra:4d}/{s0:4.0f} | {fila['criterio']} | 5 m: {fila['mapa_5m']}")
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
    n = sum(f["criterio"] == "cumple" for f in filas)
    print(f"\n{n} de {len(filas)} cumplen el criterio (cifra publicada dentro del rango +-100 m, con 5 puntos de tolerancia).")


if __name__ == "__main__":
    main()
