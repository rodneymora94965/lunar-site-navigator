#!/usr/bin/env python3
"""Datos hora a hora para el informe de sitio, calculados con el motor (src/motor_sitio.py).

Produce un JSON con la MISMA estructura que antes se sacaba de la app con Playwright (extraer.py),
para que analisis.py / generar.py funcionen igual, pero para CUALQUIER coordenada y con:
  - mapas de 5 m donde existan (los que esten en luna_polo_sur/datos),
  - la altura del panel/antena que se pida (--altura, por defecto 5 m como la app),
  - rangos al mover el punto +-100 m (siempre).

Uso:
  python src/datos_informe.py --sitio 456 --sitio 14                (sitios de la app, por id)
  python src/datos_informe.py --punto "Mi sitio" -89.5 120.3        (cualquier coordenada)
  python src/datos_informe.py --sitio 456 --altura 2 --salida datos_motor.json
"""
import argparse, base64, csv, json, sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import horizon2 as hz  # noqa: E402
import motor_sitio as m  # noqa: E402

AU_KM = 149597870.7
SUN_R_KM = 696000.0
S0 = 1361.0
T0_MS = 1793491200000  # 2026-11-01T00:00Z, igual que la app


def disc_fraction(mg, r):
    """Igual que CORE.discFraction de la app: fraccion visible de un disco de radio r con el centro mg grados sobre el horizonte."""
    d = np.clip(np.abs(mg) / r, 0, 1)
    seg = (np.arccos(d) - d * np.sqrt(1 - d * d)) / np.pi
    f = np.where(mg >= 0, 1 - seg, seg)
    return np.where(mg >= r, 1.0, np.where(mg <= -r, 0.0, f))


def longest_false(mask):
    return hz.longest_false(mask.astype(bool), 1.0)  # en horas


def b64(a):
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()


def sitios_app():
    d = json.loads((ROOT / "data" / "data.json").read_text(encoding="utf-8"))
    return {s["id"]: s for s in d["sites"]}


def calcular(nombre_es, nombre_en, lat, lon, x=None, y=None, altura=m.HOBS, margen=0.0, area=None, slope=None, sid=None, mapas=True):
    if x is None:
        x, y = hz.xy_from_latlon(lat, lon)
    T, info = m.cargar_terreno(x, y, usar_finos=mapas)
    azs, H = hz.horizon(T, x, y, altura)
    S, E = m.efemerides()
    SA, SE = hz.az_el(S, lat, lon)
    TA, TE = hz.az_el(E, lat, lon)
    hi = lambda a: np.interp(a % 360, np.r_[azs, 360.0], np.r_[H, H[0]])
    rs = SE - hi(SA)
    rt = TE - hi(TA)
    sd = np.linalg.norm(S, axis=1) / AU_KM
    f = disc_fraction(rs, np.degrees(np.arctan(SUN_R_KM / (sd * AU_KM))))
    pw = S0 / sd ** 2 * f * np.maximum(0.0, np.cos(np.radians(SE)))
    sv = (rs > 0).astype(np.uint8)
    tv = (rt > margen).astype(np.uint8)
    n = len(sv)
    stat = dict(sun=100 * sv.mean(), earth=100 * tv.mean(), both=100 * (sv & tv).mean(),
                night=longest_false(sv) / 24, noearth=longest_false(tv) / 24, pm=float(pw.mean()))
    # rangos +-100 m con la misma rejilla y paso de 3 h que la app
    S3, E3 = S[::3], E[::3]
    g = []
    for dy in m.OFFS:
        for dx in m.OFFS:
            la, lo = hz.latlon_from_xy(x + dx, y + dy)
            a2, H2 = hz.horizon(T, x + dx, y + dy, altura)
            sa, se = hz.az_el(S3, la, lo)
            ta, te = hz.az_el(E3, la, lo)
            a_, b_ = hz.above(sa, se, a2, H2), hz.above(ta, te, a2, H2, margin=margen)
            g.append([100 * a_.mean(), 100 * b_.mean(), 100 * (a_ & b_).mean(), hz.longest_false(a_, 1 / 8)])
    g = np.round(np.array(g), 1)
    rng = {k: [float(g[:, i].min()), float(g[:, i].max())] for i, k in enumerate(("sun", "earth", "both", "night"))}
    return dict(id=sid or nombre_es, es=nombre_es, en=nombre_en, lat=lat, lon=lon, area=area, slope=slope, rng=rng,
                hzmax=float(H.max()), stat=stat, terreno=info, altura=altura, n=n,
                sv=b64(sv), tv=b64(tv), SE=b64(SE.astype("<f4")), SA=b64(SA.astype("<f4")), rs=b64(rs.astype("<f4")),
                TE=b64(TE.astype("<f4")), TA=b64(TA.astype("<f4")), rt=b64(rt.astype("<f4")), f=b64(f.astype("<f4")),
                pw=b64(pw.astype("<f4")))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sitio", action="append", default=[], help="id de un sitio de la app (repetible)")
    p.add_argument("--punto", nargs=3, action="append", default=[], metavar=("NOMBRE", "LAT", "LON"), help="cualquier coordenada (repetible)")
    p.add_argument("--altura", type=float, default=m.HOBS, help="altura del panel/antena sobre el suelo en m (app: 5)")
    p.add_argument("--margen", type=float, default=0.0, help="elevacion minima de la Tierra sobre el terreno (grados)")
    p.add_argument("--como-app", action="store_true", help="usar solo los mapas de 5 m de la app publicada (para comparar)")
    p.add_argument("--salida", default="datos_app.json")
    a = p.parse_args()
    app = sitios_app()
    out = dict(T0=T0_MS, N=None, margin=a.margen, hobs=a.altura, fuente="motor_sitio.py", sites={})
    for sid in a.sitio:
        s = app[sid]
        r = calcular(s["es"], s["en"], s["lat"], s["lon"], s["x"], s["y"], a.altura, a.margen, s.get("area"), s.get("slope"), sid, "app" if a.como_app else True)
        out["sites"][sid] = r
        print(sid, {k: round(v, 2) for k, v in r["stat"].items()}, r["terreno"], flush=True)
    for nom, lat, lon in a.punto:
        r = calcular(nom, nom, float(lat), float(lon), altura=a.altura, margen=a.margen, sid=nom, mapas="app" if a.como_app else True)
        out["sites"][nom] = r
        print(nom, {k: round(v, 2) for k, v in r["stat"].items()}, r["terreno"], flush=True)
    out["N"] = next(iter(out["sites"].values()))["n"] if out["sites"] else 0
    Path(a.salida).write_text(json.dumps(out), encoding="utf-8")
    print("guardado", a.salida)


if __name__ == "__main__":
    main()
