#!/usr/bin/env python3
"""Prueba térmica 2 (prerregistrada el 15-dic-2026): albedo de Foote et al. 2020 + calor del terreno vecino.

Criterio y método: CRITERIO_PREREGISTRADO.md (sección PRUEBA 2 y su ENMIENDA DE MÉTODO, escrita antes de correr).

Fase 1, geometría (`python prueba2_terreno.py geometria`), usa el motor del Lunar Site Navigator sin cambiarlo:
  - facetas de 240 m en un radio de 10 km alrededor de cada punto, con su pendiente y su horizonte (36 azimuts);
  - cuáles ve el punto (línea de visión sobre el terreno, con la curvatura de la Luna) y su factor de vista;
  - la luz que absorbe cada faceta hora a hora (mismo año que la prueba 1, albedo de Foote);
  - las facetas se agrupan en K grupos parecidos (k-medias pesado por factor de vista) para correr el modelo 1D
    una vez por grupo y no miles de veces.
  Escribe terreno/<punto>.npz.
Fase 2, térmica (`python prueba2_terreno.py termica`), necesita heat1d instalado:
  - temperatura de cada grupo con heat1d (b = 20, como la prueba 1);
  - flujo del terreno en el punto: luz dispersada + infrarrojo, un solo rebote;
  - temperatura del punto con solo el albedo nuevo y con albedo + terreno;
  - resultado_prueba2.csv con el criterio fijado de antemano.
Las dos fases se pueden cortar y retomar: lo ya calculado se reusa.
"""
import csv
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parent / "proyecto Nasa 2026" / "repo_publico"
SALIDA = AQUI / "terreno"

# ---------------------------------------------------------------- parámetros fijados antes de correr
DESDE, ANIOS = "2009-09-15", 1.0       # mismo año que la prueba 1 (primer año de Diviner)
R_TERRENO = 10000.0                     # m, radio de terreno vecino
PASO = 240.0                            # m, tamaño de faceta
NAZ = 36                                # azimuts del horizonte de cada faceta
RAYOS = np.r_[np.arange(60, 1000, 60.0), np.geomspace(1000, 150000, 45)]  # m, muestras del horizonte de faceta
H_LOS = 0.5                             # m sobre el suelo en ambos extremos de la línea de visión
K_GRUPOS = 24                           # grupos de facetas para el modelo 1D
B_PERFIL = 20                           # parámetro de densidad de heat1d (igual que la prueba 1)
R_SOL_DEG = 0.2666
S0 = 1361.0
SIGMA = 5.670374419e-8
UA_KM = 1.495978707e8
R_LUNA = 1737400.0
PUNTO_EXCLUIDO = "Shackleton_fondo"     # fuera de la prueba, como en la prueba 1


def albedo_foote(i_rad):
    """Foote et al. 2020, Icarus 336, 113456, Ec. (9): tierras altas (Apolo 16), i en grados."""
    i = np.degrees(i_rad)
    return 1.3299e-5 * i ** 2 - 1.0248e-4 * i + 0.14382


A_DIFUSO = float(albedo_foote(np.radians(60.0)))   # albedo para la luz dispersada que llega al punto


def puntos():
    return [p for p in csv.DictReader(open(AQUI / "diviner_prp_puntos.csv", encoding="utf-8"))
            if p["punto"] != PUNTO_EXCLUIDO]


# ---------------------------------------------------------------- fase 1: geometría
def _motor():
    sys.path.insert(0, str(REPO / "src"))
    import horizon2 as hz
    import motor_sitio as ms
    return hz, ms


def _dir_grid(x, y, az_deg):
    """Vector unitario en la grilla para un azimut local (misma convención que horizon2.horizon)."""
    lam = np.arctan2(x, y)
    s, c = np.sin(lam), np.cos(lam)
    a = np.radians(az_deg)
    return np.cos(a) * s + np.sin(a) * c, np.cos(a) * c - np.sin(a) * s


def _gradiente_enu(T, x, y, paso):
    """dz/dEste y dz/dNorte locales (vectorizado) por diferencias centradas."""
    out = []
    for az in (90.0, 0.0):
        dx, dy = _dir_grid(x, y, az)
        z1 = T.z(x + paso * dx, y + paso * dy)
        z2 = T.z(x - paso * dx, y - paso * dy)
        out.append((z1 - z2) / (2 * paso))
    return out


def _gradiente_mapa(T, x, y, paso):
    gx = (T.z(x + paso, y) - T.z(x - paso, y)) / (2 * paso)
    gy = (T.z(x, y + paso) - T.z(x, y - paso)) / (2 * paso)
    return gx, gy


def _horizontes(T, x, y, z):
    """Horizonte (grados) de cada faceta en NAZ azimuts, con la caída por curvatura."""
    H = np.full((len(x), NAZ), -90.0, dtype=np.float32)
    caida = RAYOS ** 2 / (2 * R_LUNA)
    for k in range(NAZ):
        dx, dy = _dir_grid(x, y, k * 360.0 / NAZ)
        X = x[:, None] + RAYOS[None, :] * dx[:, None]
        Y = y[:, None] + RAYOS[None, :] * dy[:, None]
        zz = T.z(X, Y)
        ang = np.degrees(np.arctan2(zz - z[:, None] - caida[None, :], RAYOS[None, :]))
        H[:, k] = np.nanmax(np.where(np.isnan(ang), -90.0, ang), axis=1)
    return H


def _visibles(T, x0, y0, z0, x, y, z):
    """True si la línea de visión punto-faceta no la corta el terreno (alturas relativas al plano tangente)."""
    d = np.hypot(x - x0, y - y0)
    vis = np.ones(len(x), dtype=bool)
    ns = np.clip((d / 40.0).astype(int), 6, 250)
    for n in np.unique(ns):
        sel = np.where(ns == n)[0]
        f = np.arange(1, n) / n
        X = x0 + f[None, :] * (x[sel, None] - x0)
        Y = y0 + f[None, :] * (y[sel, None] - y0)
        ds = f[None, :] * d[sel, None]
        zt = T.z(X, Y) - ds ** 2 / (2 * R_LUNA)
        zf = z[sel] - d[sel] ** 2 / (2 * R_LUNA)
        los = (z0 + H_LOS) + f[None, :] * ((zf + H_LOS)[:, None] - (z0 + H_LOS))
        vis[sel] = ~np.any(zt > los, axis=1)
    return vis


def _kmedias(X, w, k, iters=60, semilla=0):
    """k-medias pesado (sin dependencias). Devuelve la etiqueta de cada fila."""
    rng = np.random.default_rng(semilla)
    k = min(k, len(X))
    c = X[rng.choice(len(X), size=k, replace=False, p=w / w.sum())]
    for _ in range(iters):
        et = np.argmin(((X[:, None, :] - c[None, :, :]) ** 2).sum(axis=2), axis=1)
        nuevo = np.array([np.average(X[et == j], axis=0, weights=w[et == j]) if np.any(et == j) else c[j]
                          for j in range(k)])
        if np.allclose(nuevo, c):
            break
        c = nuevo
    return et


def geometria_punto(p, S, hz, ms):
    nombre = p["punto"]
    destino = SALIDA / f"{nombre}.npz"
    if destino.exists():
        return f"{nombre}: ya estaba"
    t0 = time.time()
    lat, lon = float(p["lat_pedida"]), float(p["lon_pedida"])
    x0, y0 = hz.xy_from_latlon(lat, lon)
    T, _ = ms.cargar_terreno(x0, y0)
    z0 = float(T.z(np.array([x0]), np.array([y0]))[0])

    # facetas en una grilla centrada en el punto (sin la celda del punto)
    n = int(R_TERRENO // PASO)
    ii, jj = np.meshgrid(np.arange(-n, n + 1), np.arange(-n, n + 1))
    x = x0 + ii.ravel() * PASO
    y = y0 + jj.ravel() * PASO
    d = np.hypot(x - x0, y - y0)
    sel = (d <= R_TERRENO) & (d > 0.5 * PASO)
    x, y, d = x[sel], y[sel], d[sel]
    z = T.z(x, y)
    ok = ~np.isnan(z)
    x, y, d, z = x[ok], y[ok], d[ok], z[ok]

    # factor de vista punto-faceta (marco del mapa, curvatura incluida)
    vis = _visibles(T, x0, y0, z0, x, y, z)
    gpx, gpy = _gradiente_mapa(T, np.array([x0]), np.array([y0]), 20.0)
    n_p = np.array([-gpx[0], -gpy[0], 1.0]); n_p /= np.linalg.norm(n_p)
    gx, gy = _gradiente_mapa(T, x, y, PASO / 2)
    v = np.stack([x - x0, y - y0, (z - z0) - d ** 2 / (2 * R_LUNA)], axis=1)
    dist = np.linalg.norm(v, axis=1)
    u = v / dist[:, None]
    n_f = np.stack([-gx + (x - x0) / R_LUNA, -gy + (y - y0) / R_LUNA, np.ones_like(x)], axis=1)
    n_f /= np.linalg.norm(n_f, axis=1)[:, None]
    cos_p = np.clip(u @ n_p, 0, None)
    cos_f = np.clip(-(u * n_f).sum(axis=1), 0, None)
    area = PASO ** 2 * np.sqrt(1 + gx ** 2 + gy ** 2)
    F = np.where(vis, cos_p * cos_f * area / (math.pi * dist ** 2), 0.0)
    usar = F > 0
    x, y, z, F = x[usar], y[usar], z[usar], F[usar]

    # luz absorbida por cada faceta, hora a hora
    gE, gN = _gradiente_enu(T, x, y, PASO / 2)
    n_enu = np.stack([-gE, -gN, np.ones_like(gE)], axis=1)
    n_enu /= np.linalg.norm(n_enu, axis=1)[:, None]
    H = _horizontes(T, x, y, z)
    az_h = np.r_[np.arange(NAZ) * 360.0 / NAZ, 360.0]
    r_ua = np.linalg.norm(S, axis=1) / UA_KM
    Qabs = np.zeros((len(x), len(S)), dtype=np.float32)    # absorbido por la faceta
    Qref = np.zeros(len(S))                                 # luz reflejada que llega al punto (sum F A Q)
    for j in range(len(x)):
        la, lo = hz.latlon_from_xy(x[j], y[j])
        sa, se = hz.az_el(S, la, lo)
        Hs = np.interp(sa % 360, az_h, np.r_[H[j], H[j][0]])
        frac = np.clip((se - Hs + R_SOL_DEG) / (2 * R_SOL_DEG), 0, 1)
        er, ar = np.radians(se), np.radians(sa)
        sol = np.stack([np.cos(er) * np.sin(ar), np.cos(er) * np.cos(ar), np.sin(er)], axis=1)
        cos_i = np.clip(sol @ n_enu[j], 0, None)
        inc = S0 / r_ua ** 2 * cos_i * frac
        alb = albedo_foote(np.arccos(np.clip(cos_i, 0, 1)))
        Qabs[j] = inc * (1 - alb)
        Qref += F[j] * alb * inc

    if len(x) == 0:   # el punto no ve terreno vecino: aporte del terreno nulo
        np.savez_compressed(destino, Qg=np.zeros((0, len(S)), np.float32), Fg=np.zeros(0),
                            Qref=Qref.astype(np.float32), F_total=0.0, n_facetas=0, n_vistas=0,
                            r_ua=r_ua.astype(np.float32))
        return f"{nombre}: 0 facetas vistas, sin aporte del terreno, {time.time() - t0:.0f} s"

    # grupos de facetas parecidas (rasgos: media, máximo, horas con Sol, 12 medias mensuales)
    meses = np.array_split(np.arange(len(S)), 12)
    rasgos = np.column_stack([Qabs.mean(1), Qabs.max(1), (Qabs > 0).mean(1) * 100] +
                             [Qabs[:, m].mean(1) for m in meses])
    Xr = (rasgos - rasgos.mean(0)) / (rasgos.std(0) + 1e-9)
    et = _kmedias(Xr, F, K_GRUPOS)
    grupos = sorted(set(et))
    Qg = np.array([np.average(Qabs[et == g], axis=0, weights=F[et == g]) for g in grupos], dtype=np.float32)
    Fg = np.array([F[et == g].sum() for g in grupos])
    np.savez_compressed(destino, Qg=Qg, Fg=Fg, Qref=Qref.astype(np.float32), F_total=F.sum(),
                        n_facetas=len(x), n_vistas=int(usar.sum()), r_ua=r_ua.astype(np.float32))
    return (f"{nombre}: {usar.sum()} facetas vistas, factor de vista del terreno {F.sum():.4f}, "
            f"{len(grupos)} grupos, {time.time() - t0:.0f} s")


def fase_geometria():
    hz, ms = _motor()
    SALIDA.mkdir(exist_ok=True)
    S, _E = ms.efemerides(ANIOS, desde=DESDE)
    for p in puntos():
        print(geometria_punto(p, S, hz, ms), flush=True)


# ---------------------------------------------------------------- fase 2: térmica
def _heat1d(Q):
    from heat1d import planets
    from heat1d.config import Configurator
    from heat1d.profile import Profile
    from heat1d.fourier_solver import solve_fourier_matrix
    P = planets.Moon
    cfg = Configurator(b=B_PERFIL)
    prof = Profile(P, lat=np.radians(-89.0), config=cfg)
    T = solve_fourier_matrix(np.asarray(Q, dtype=float), 3600.0, prof.z, np.diff(prof.z), prof.kc, prof.rho,
                             P, P.Qb, chi=cfg.chi)
    return T[:, 0].astype(np.float32)


def _trabajo(nombre, etiqueta, Q):
    destino = SALIDA / f"T_{nombre}_{etiqueta}.npy"
    if not destino.exists():
        np.save(destino, _heat1d(Q))
    return nombre, etiqueta


def _flujo_directo(nombre):
    d = np.genfromtxt(AQUI / "luz" / f"luz_{nombre}.csv", delimiter=",", names=True)
    cos_i, frac, r = d["cos_incidencia_pendiente"], d["fraccion_disco_visible"], d["dist_sol_ua"]
    return S0 / r ** 2 * cos_i * frac * (1 - albedo_foote(np.arccos(np.clip(cos_i, 0, 1))))


def _infrarrojo(n, g, eps):
    """Infrarrojo del terreno absorbido por el punto (W/m^2, hora a hora)."""
    if len(g["Qg"]) == 0:
        return np.zeros(len(g["Qref"]))
    Tg = np.array([np.load(SALIDA / f"T_{n}_g{k:02d}.npy") for k in range(len(g["Qg"]))], dtype=float)
    return eps * (g["Fg"][:, None] * eps * SIGMA * Tg ** 4).sum(0)


def fase_termica(procesos):
    from heat1d import planets
    eps = planets.Moon.emissivity
    ps = [p["punto"] for p in puntos()]
    geo = {n: np.load(SALIDA / f"{n}.npz") for n in ps}
    trabajos = []
    for n in ps:
        trabajos.append((n, "solo_albedo", _flujo_directo(n)))
        trabajos += [(n, f"g{k:02d}", geo[n]["Qg"][k]) for k in range(len(geo[n]["Qg"]))]
    pendientes = [t for t in trabajos if not (SALIDA / f"T_{t[0]}_{t[1]}.npy").exists()]
    print(f"{len(trabajos)} corridas de heat1d ({len(pendientes)} pendientes) con {procesos} procesos", flush=True)
    with ProcessPoolExecutor(max_workers=procesos) as ex:
        fut = [ex.submit(_trabajo, *t) for t in pendientes]
        for i, f in enumerate(as_completed(fut), 1):
            print(f"  [{i}/{len(pendientes)}] {' '.join(f.result())}", flush=True)
    # temperatura del punto con el terreno: depende de los grupos, así que va en una segunda ronda
    segunda = []
    for n in ps:
        g = geo[n]
        ir = _infrarrojo(n, g, eps)
        segunda.append((n, "albedo_terreno", _flujo_directo(n) + (1 - A_DIFUSO) * g["Qref"] + ir))
    pendientes = [t for t in segunda if not (SALIDA / f"T_{t[0]}_{t[1]}.npy").exists()]
    with ProcessPoolExecutor(max_workers=procesos) as ex:
        fut = [ex.submit(_trabajo, *t) for t in pendientes]
        for i, f in enumerate(as_completed(fut), 1):
            print(f"  punto con terreno [{i}/{len(pendientes)}] {' '.join(f.result())}", flush=True)
    escribir_resultado(ps, geo, eps)


def escribir_resultado(ps, geo, eps):
    ref = {p["punto"]: p for p in puntos()}
    filas = []
    for n in ps:
        Ta = np.load(SALIDA / f"T_{n}_solo_albedo.npy")
        Tt = np.load(SALIDA / f"T_{n}_albedo_terreno.npy")
        g = geo[n]
        ir = _infrarrojo(n, g, eps)
        dm, dx = float(ref[n]["Tavg_K"]), float(ref[n]["Tmax_K"])
        fila = dict(punto=n, factor_vista_terreno=round(float(g["F_total"]), 4),
                    flujo_terreno_medio_Wm2=round(float(((1 - A_DIFUSO) * g["Qref"] + ir).mean()), 2),
                    Tmedia_solo_albedo=round(float(Ta.mean()), 1), Tmax_solo_albedo=round(float(Ta.max()), 1),
                    Tmedia=round(float(Tt.mean()), 1), Tmax=round(float(Tt.max()), 1),
                    diviner_media=dm, diviner_max=dx)
        fila["dif_media"] = round(fila["Tmedia"] - dm, 1)
        fila["dif_max"] = round(fila["Tmax"] - dx, 1)
        fila["aprueba"] = abs(fila["dif_media"]) <= 15 and abs(fila["dif_max"]) <= 20
        filas.append(fila)
    with open(AQUI / "resultado_prueba2.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader(); w.writerows(filas)
    aprueban = sum(f["aprueba"] for f in filas)
    print("\npunto           dif_media  dif_max  aprueba")
    for f in filas:
        print(f"{f['punto']:<15} {f['dif_media']:>9} {f['dif_max']:>8}  {'sí' if f['aprueba'] else 'no'}")
    print(f"\n{aprueban}/{len(filas)} puntos aprueban. La prueba pasa con 8 o más: "
          f"{'PASA' if aprueban >= 8 else 'NO PASA'}. Detalle: resultado_prueba2.csv")


if __name__ == "__main__":
    fase = sys.argv[1] if len(sys.argv) > 1 else ""
    if fase == "geometria":
        fase_geometria()
    elif fase == "termica":
        fase_termica(int(sys.argv[2]) if len(sys.argv) > 2 else max(1, (os.cpu_count() or 2) - 1))
    else:
        print(__doc__)
