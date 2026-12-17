#!/usr/bin/env python3
"""Prueba 3 (17-dic-2026): luz hora a hora en 9 subpuntos (grilla 3x3, 300 m) alrededor de cada punto.

Mismo motor y mismas reglas que luz_para_heat1d.py (horizonte desde el suelo, disco solar, pendiente con
pasos de 20 m). Escribe luz_sub/luz_<punto>_<k>.csv (k = 0..8) y luz_sub/subpuntos.csv.
Se puede cortar y retomar: los archivos ya hechos se saltan.
Uso: python luz_subpuntos.py
"""
import csv
from pathlib import Path

import numpy as np

import luz_para_heat1d as L   # mismas funciones (pendiente, efemérides, horizonte)

hz, ms = L.hz, L.ms
OFF = (-300.0, 0.0, 300.0)
EXCLUIDO = "Shackleton_fondo"


def main():
    S, _E = ms.efemerides(L.ANIOS, desde=L.DESDE)
    dist = np.linalg.norm(S, axis=1) / L.UA_KM
    out = L.AQUI / "luz_sub"
    out.mkdir(exist_ok=True)
    resumen = []
    for p in L.PUNTOS:
        nombre = p["punto"]
        if nombre == EXCLUIDO:
            continue
        x0, y0 = hz.xy_from_latlon(float(p["lat_pedida"]), float(p["lon_pedida"]))
        T = None
        k = 0
        for dy in OFF:
            for dx in OFF:
                x, y = x0 + dx, y0 + dy
                lat, lon = hz.latlon_from_xy(x, y)
                destino = out / f"luz_{nombre}_{k}.csv"
                if not destino.exists():
                    if T is None:
                        T, _ = ms.cargar_terreno(x0, y0)
                    azs, H = hz.horizon(T, x, y, L.H_SUELO)
                    n, pend, orient = L.pendiente(T, x, y)
                    sa, se = hz.az_el(S, lat, lon)
                    Hs = np.interp(sa % 360, np.r_[azs, 360.0], np.r_[H, H[0]])
                    frac = np.clip((se - Hs + L.R_SOL_DEG) / (2 * L.R_SOL_DEG), 0.0, 1.0)
                    er, ar = np.radians(se), np.radians(sa)
                    sol = np.stack([np.cos(er) * np.sin(ar), np.cos(er) * np.cos(ar), np.sin(er)], axis=1)
                    cos_i = np.clip(sol @ n, 0.0, None)
                    tmp = destino.with_suffix(".tmp")
                    with open(tmp, "w", newline="", encoding="utf-8") as f:
                        w = csv.writer(f)
                        w.writerow(["hora", "sol_el_deg", "sol_az_deg", "fraccion_disco_visible", "cos_incidencia_pendiente", "dist_sol_ua"])
                        for i in range(len(S)):
                            w.writerow([i, f"{se[i]:.4f}", f"{sa[i]:.3f}", f"{frac[i]:.4f}", f"{cos_i[i]:.5f}", f"{dist[i]:.6f}"])
                    tmp.replace(destino)
                    resumen.append(dict(punto=nombre, k=k, dx=dx, dy=dy, lat=round(lat, 6), lon=round(lon, 6),
                                        pendiente_deg=round(pend, 2), orientacion_deg=round(orient, 1),
                                        sol_pct=round(100 * float((frac > 0).mean()), 2)))
                    print(f"{nombre} {k}: pendiente {pend:.1f} grados, Sol {100 * (frac > 0).mean():.1f} %", flush=True)
                k += 1
    if resumen:
        f_res = out / "subpuntos.csv"
        nuevo = not f_res.exists()
        with open(f_res, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(resumen[0]))
            if nuevo:
                w.writeheader()
            w.writerows(resumen)
    print("listo")


if __name__ == "__main__":
    main()
