#!/usr/bin/env python3
"""Motor para CUALQUIER coordenada del polo sur (fase 5, dic-2026).

Usa el mismo trazado de rayos y la misma geometria que la app (src/horizon2.py y src/precalc.py),
pero en vez de los sitios precalculados acepta cualquier punto y cualquier conjunto de mapas de terreno:
  - uno o varios mapas finos (5 m, productos LOLA de PGDA), en orden de preferencia;
  - el mapa ancho de 80 m (hasta 304 km del polo);
  - el mapa lejano de 120 m (completo o un recorte), solo fuera de la extension del de 80 m.
Las extensiones se leen de cada GeoTIFF (no hay constantes fijas), asi que agregar un mapa de 5 m
nuevo es solo agregar su archivo.

Uso:
  python src/motor_sitio.py --lat -89.69654 --lon -120.8512             (resumen de 19 anios)
  python src/motor_sitio.py --x 1234 --y -5678 --sensibilidad           (con rangos de +-100 m)
  python src/motor_sitio.py --lat ... --lon ... --desde 2030-06-21 --horas 336 --csv salida.csv
Variables: LUNAR_SOURCE_DIR (carpeta con datos/ y kernels/), PRECALC_CACHE.
"""
import argparse, json, math, os, sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import horizon2 as hz  # noqa: E402

SRC = Path(os.environ.get("LUNAR_SOURCE_DIR", ROOT.parent / "luna_polo_sur")).resolve()
CACHE = Path(os.environ.get("PRECALC_CACHE", ROOT / ".cache"))
T0 = "2026-11-01"
HOBS = 5.0
KERNELS = ["naif0012.tls", "de440s.bsp", "pck00011.tpc", "moon_de440_250416.tf", "moon_pa_de440_200625.bpc"]
RADIO_RAYOS = 215000.0  # mismo radio de lectura que precalc.terrain()
OFFS = np.arange(-100, 101, 25.0)
APP_FINOS = ("Site04_surf.tif",)  # mapas de 5 m de la app publicada (data.json)


# ------------------------------------------------------------------ terreno
def _ventana(path, center, radius):
    """Lee la parte del raster que cubre un circulo; devuelve (Z, x0, y0, d) o None si no se toca."""
    import rasterio
    from rasterio.windows import Window
    with rasterio.open(path) as f:
        t = f.transform
        d = t.a
        assert abs(t.e + d) < 1e-9 and t.b == 0 and t.d == 0, f"{path}: pixel no cuadrado o rotado"
        x0, y0 = t.c, t.f
        if center is None:
            return (f.read(1).astype(np.float32), x0, y0, d)
        hw = int(radius / d) + 2
        c = int((center[0] - x0) / d)
        r = int((y0 - center[1]) / d)
        r0, c0 = max(r - hw, 0), max(c - hw, 0)
        r1, c1 = min(r + hw, f.height), min(c + hw, f.width)
        if r1 <= r0 or c1 <= c0:
            return None
        Z = f.read(1, window=Window(c0, r0, c1 - c0, r1 - r0)).astype(np.float32)
        nd = f.nodata
        if nd is not None:
            Z[Z == nd] = np.nan
        return (Z, x0 + c0 * d, y0 - r0 * d, d)


def _extension(path):
    import rasterio
    with rasterio.open(path) as f:
        t = f.transform
        return t.c, t.f, t.c + f.width * t.a, t.f + f.height * t.e  # xmin, ymax, xmax, ymin


class Terreno:
    """Igual que horizon2.Terrain, pero con una lista de mapas finos y extensiones leidas del archivo."""

    def __init__(self, finos, ancho, lejano, ext_ancho):
        self.finos = [f for f in finos if f is not None]
        self.ancho = ancho
        self.lejano = lejano
        self.ext_ancho = ext_ancho  # (xmin, ymax, xmax, ymin) del de 80 m
        self.d_ancho = ancho[3] if ancho else 0.0

    def z(self, x, y):
        a = np.full(np.shape(x), np.nan)
        for F in self.finos:
            a = np.where(np.isnan(a), hz.bil(*F, x, y), a)
        if self.ancho is None:
            return a
        a = np.where(np.isnan(a), hz.bil(*self.ancho, x, y), a)
        if self.lejano is None:
            return a
        xmin, ymax, xmax, ymin = self.ext_ancho
        half = min(abs(xmin), xmax, ymax, abs(ymin))
        fuera = (np.abs(x) >= half - self.d_ancho) | (np.abs(y) >= half - self.d_ancho)
        return np.where(np.isnan(a) & fuera, hz.bil(*self.lejano, x, y), a)


def archivos_terreno(datos=None):
    """Busca los mapas en la carpeta datos/: finos = *5mpp*surf*.tif y Site04_surf.tif;
    ancho = LDEM_80S_80MPP_ADJ.TIF; lejano = LDEM_60S_120MPP_ADJ.TIF o un recorte LDEM_120m_*.tif."""
    d = Path(datos or (SRC / "datos"))
    finos = sorted(set(d.glob("*5mpp*surf*.tif")) | set(d.glob("Site04_surf.tif")))
    # Site04 primero: es el que usa la app, asi el resultado de sus sitios no cambia
    finos.sort(key=lambda p: (p.name != "Site04_surf.tif", p.name))
    ancho = d / "LDEM_80S_80MPP_ADJ.TIF"
    lejanos = [d / "LDEM_60S_120MPP_ADJ.TIF"] + sorted(d.glob("LDEM_120m_*.tif"))
    lejano = next((p for p in lejanos if p.exists()), None)
    return finos, ancho, lejano


def cargar_terreno(x, y, radius=RADIO_RAYOS, datos=None, usar_finos=True):
    finos, ancho, lejano = archivos_terreno(datos)
    if usar_finos is False:
        finos = []
    elif usar_finos == "app":  # solo los mapas que usa la app publicada (para comparar cifras)
        finos = [p for p in finos if p.name in APP_FINOS]
    elif not isinstance(usar_finos, bool):  # lista de nombres de archivo
        finos = [p for p in finos if p.name in set(usar_finos)]
    F = [_ventana(p, (x, y), radius) for p in finos]
    A = _ventana(ancho, (x, y), radius)
    ext = _extension(ancho)
    L = None
    if max(abs(x), abs(y)) + radius > min(abs(ext[0]), ext[2]):
        if lejano is None:
            raise FileNotFoundError("Este punto necesita el mapa de 120 m (mas alla de 304 km del polo) y no esta en datos/.")
        xmin, ymax, xmax, ymin = _extension(lejano)
        if not (xmin <= x - radius and x + radius <= xmax and ymin <= y - radius and y + radius <= ymax):
            raise ValueError(f"El recorte de 120 m ({lejano.name}) no cubre {radius/1000:.0f} km alrededor del punto.")
        L = _ventana(lejano, (x, y), radius)
    usados = [p.name for p, f in zip(finos, F) if f is not None and not np.isnan(hz.bil(*f, np.array([x]), np.array([y])))[0]]
    return Terreno(F, A, L, ext), dict(fino_en_el_punto=usados, lejano=(lejano.name if L else None))


# ------------------------------------------------------------------ efemerides
def efemerides(anios=19.0, desde=T0):
    n = int(round(anios * 365.25 * 24))
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"eph_{n}.npz" if desde == T0 else CACHE / f"eph_{desde}_{n}.npz"
    if not f.exists():
        import spiceypy as sp
        for k in KERNELS:
            sp.furnsh(str(SRC / "kernels" / k))
        et0 = sp.str2et(desde + " 00:00:00 UTC")
        S, E = np.empty((n, 3)), np.empty((n, 3))
        for i in range(n):
            et = et0 + i * 3600.0
            S[i] = sp.spkpos("SUN", et, "MOON_ME", "LT+S", "MOON")[0]
            E[i] = sp.spkpos("EARTH", et, "MOON_ME", "LT+S", "MOON")[0]
        np.savez(f, S=S, E=E)
    d = np.load(f)
    return d["S"], d["E"]


# ------------------------------------------------------------------ calculo
def resumen(S, E, lat, lon, azs, H):
    sa, se = hz.az_el(S, lat, lon)
    ta, te = hz.az_el(E, lat, lon)
    a, b = hz.above(sa, se, azs, H), hz.above(ta, te, azs, H)
    return dict(sol=100 * a.mean(), tierra=100 * b.mean(), ambos=100 * (a & b).mean(),
                noche_max_d=hz.longest_false(a, 1 / 24), sin_tierra_max_d=hz.longest_false(b, 1 / 24)), (sa, se, ta, te, a, b)


def analizar(lat=None, lon=None, x=None, y=None, anios=19.0, sensibilidad=False, datos=None, usar_finos=True):
    if x is None:
        x, y = hz.xy_from_latlon(lat, lon)
    if lat is None:
        lat, lon = hz.latlon_from_xy(x, y)
    T, info = cargar_terreno(x, y, datos=datos, usar_finos=usar_finos)
    azs, H = hz.horizon(T, x, y, HOBS)
    S, E = efemerides(anios)
    r10 = resumen(S[:int(round(10 * 365.25 * 24))], E[:int(round(10 * 365.25 * 24))], lat, lon, azs, H)[0]
    r19, _ = resumen(S, E, lat, lon, azs, H)
    out = dict(lat=lat, lon=lon, x=x, y=y, z0=float(T.z(np.array([x]), np.array([y]))[0]),
               dist_polo_km=math.hypot(x, y) / 1000, terreno=info, horizonte_max=float(H.max()),
               anios_10=r10, anios_19=r19, horizonte=[round(float(v), 3) for v in H])
    if sensibilidad:
        S3, E3 = S[::3], E[::3]
        g = []
        for dy in OFFS:
            for dx in OFFS:
                la, lo = hz.latlon_from_xy(x + dx, y + dy)
                a2, H2 = hz.horizon(T, x + dx, y + dy, HOBS)
                sa, se = hz.az_el(S3, la, lo)
                ta, te = hz.az_el(E3, la, lo)
                a, b = hz.above(sa, se, a2, H2), hz.above(ta, te, a2, H2)
                g.append([100 * a.mean(), 100 * b.mean(), 100 * (a & b).mean(), hz.longest_false(a, 1 / 8)])
        g = np.array(g)
        out["rango_100m"] = {k: [round(float(g[:, i].min()), 1), round(float(g[:, i].max()), 1)] for i, k in enumerate(("sol", "tierra", "ambos", "noche_max_d"))}
    return out, (azs, H)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--lat", type=float); p.add_argument("--lon", type=float)
    p.add_argument("--x", type=float); p.add_argument("--y", type=float)
    p.add_argument("--sensibilidad", action="store_true", help="rangos al mover el punto +-100 m (mas lento)")
    p.add_argument("--sin-finos", action="store_true", help="ignorar los mapas de 5 m (para comparar)")
    p.add_argument("--como-app", action="store_true", help="usar solo los mapas de 5 m de la app publicada (Site04)")
    p.add_argument("--json", help="guardar el resultado completo en este archivo")
    a = p.parse_args()
    if (a.lat is None or a.lon is None) and (a.x is None or a.y is None):
        p.error("da --lat y --lon, o --x y --y")
    r, _ = analizar(a.lat, a.lon, a.x, a.y, sensibilidad=a.sensibilidad, usar_finos=(False if a.sin_finos else "app" if a.como_app else True))
    if a.json:
        Path(a.json).write_text(json.dumps(r, indent=1), encoding="utf-8")
    s = r["anios_19"]
    print(f"Punto {r['lat']:.5f}, {r['lon']:.5f}  ({r['dist_polo_km']:.1f} km del polo, z={r['z0']:.0f} m)")
    print(f"Terreno de 5 m en el punto: {', '.join(r['terreno']['fino_en_el_punto']) or 'ninguno (usa 80 m)'}; 120 m: {r['terreno']['lejano'] or 'no hace falta'}")
    print(f"19 anios desde {T0}: Sol {s['sol']:.1f} %, Tierra {s['tierra']:.1f} %, ambos {s['ambos']:.1f} %, "
          f"noche mas larga {s['noche_max_d']:.1f} d, sin Tierra {s['sin_tierra_max_d']:.1f} d")
    if "rango_100m" in r:
        print("Al mover +-100 m:", r["rango_100m"])


if __name__ == "__main__":
    main()
