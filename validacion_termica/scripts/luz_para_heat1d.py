#!/usr/bin/env python3
"""Luz hora a hora en cada punto, para alimentar el modelo termico heat1d (dic-2026).

Usa el motor del Lunar Site Navigator (src/motor_sitio.py y src/horizon2.py del repo publico) sin
cambiarlo: el mismo terreno LOLA, el mismo horizonte (observador a 0 m, porque lo que se calienta es
el suelo) y las mismas efemerides SPICE.

Por cada punto escribe luz_<punto>.csv con una fila por hora:
  hora, sol_el_deg, sol_az_deg, fraccion_disco_visible, cos_incidencia_pendiente, dist_sol_ua
y un resumen pendientes.csv con la pendiente y su orientacion (para declararlas en el informe).

Periodo: 1 anio desde 2009-09-15 (primer anio de mapeo de Diviner, base del Polar Resource Product).

Uso (en la PC, con el mismo Python del Navigator):
  python luz_para_heat1d.py
Tarda unos minutos por punto (el horizonte se traza con 360 rayos).
"""
import csv, math, os, sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parent / "proyecto Nasa 2026" / "repo_publico"
sys.path.insert(0, str(REPO / "src"))
import horizon2 as hz          # noqa: E402
import motor_sitio as ms       # noqa: E402

DESDE = "2009-09-15"
ANIOS = 1.0
H_SUELO = 0.0          # m: horizonte visto desde el suelo, no desde 5 m
R_SOL_DEG = 0.2666     # radio aparente medio del Sol
PASO_PEND = 20.0       # m: separacion para medir la pendiente (del orden del mapa fino de 5 m)
UA_KM = 1.495978707e8

PUNTOS = [l for l in csv.DictReader(open(AQUI / "diviner_prp_puntos.csv", encoding="utf-8"))]


def dir_grid(x, y, az_deg):
    """Vector unitario en la grilla del mapa para un azimut local (misma convencion que horizon2.horizon)."""
    lam = math.atan2(x, y)
    s, c = math.sin(lam), math.cos(lam)
    a = math.radians(az_deg)
    return math.cos(a) * s + math.sin(a) * c, math.cos(a) * c - math.sin(a) * s


def pendiente(T, x, y):
    """dz/dE y dz/dN locales por diferencias centradas; devuelve tambien pendiente y orientacion."""
    def dz(az):
        dx, dy = dir_grid(x, y, az)
        z = T.z(np.array([x + PASO_PEND * dx, x - PASO_PEND * dx]), np.array([y + PASO_PEND * dy, y - PASO_PEND * dy]))
        return float(z[0] - z[1]) / (2 * PASO_PEND)
    gE, gN = dz(90.0), dz(0.0)
    pend = math.degrees(math.atan(math.hypot(gE, gN)))
    orient = math.degrees(math.atan2(-gE, -gN)) % 360   # hacia donde mira la ladera
    n = np.array([-gE, -gN, 1.0]); n /= np.linalg.norm(n)
    return n, pend, orient


def main():
    S, _E = ms.efemerides(ANIOS, desde=DESDE)
    out_dir = AQUI / "luz"
    out_dir.mkdir(exist_ok=True)
    resumen = []
    for p in PUNTOS:
        nombre, lat, lon = p["punto"], float(p["lat_pedida"]), float(p["lon_pedida"])
        x, y = hz.xy_from_latlon(lat, lon)
        T, info = ms.cargar_terreno(x, y)
        azs, H = hz.horizon(T, x, y, H_SUELO)
        n, pend, orient = pendiente(T, x, y)
        sa, se = hz.az_el(S, lat, lon)
        Hs = np.interp(sa % 360, np.r_[azs, 360.0], np.r_[H, H[0]])
        frac = np.clip((se - Hs + R_SOL_DEG) / (2 * R_SOL_DEG), 0.0, 1.0)   # disco solar parcialmente tapado
        er, ar = np.radians(se), np.radians(sa)
        sol_enu = np.stack([np.cos(er) * np.sin(ar), np.cos(er) * np.cos(ar), np.sin(er)], axis=1)
        cos_i = np.clip(sol_enu @ n, 0.0, None)
        dist = np.linalg.norm(S, axis=1) / UA_KM
        with open(out_dir / f"luz_{nombre}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["hora", "sol_el_deg", "sol_az_deg", "fraccion_disco_visible", "cos_incidencia_pendiente", "dist_sol_ua"])
            for i in range(len(S)):
                w.writerow([i, f"{se[i]:.4f}", f"{sa[i]:.3f}", f"{frac[i]:.4f}", f"{cos_i[i]:.5f}", f"{dist[i]:.6f}"])
        resumen.append(dict(punto=nombre, lat=lat, lon=lon, pendiente_deg=round(pend, 2), orientacion_deg=round(orient, 1),
                            sol_pct=round(100 * float((frac > 0).mean()), 2), horizonte_max_deg=round(float(H.max()), 2),
                            mapa_fino=";".join(info.get("fino_en_el_punto", []))))
        print(f"{nombre}: pendiente {pend:.1f} grados hacia {orient:.0f}, Sol {100 * (frac > 0).mean():.1f} %")
    with open(AQUI / "luz" / "pendientes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(resumen[0]))
        w.writeheader(); w.writerows(resumen)


if __name__ == "__main__":
    main()
