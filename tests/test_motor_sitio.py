"""Regresion del motor para cualquier coordenada (src/motor_sitio.py) contra lo publicado en la app.

Para cada sitio de data/data.json recalcula el horizonte y las cifras de 19 anios con el motor nuevo
y exige que coincidan con data.json y auditoria/resultados_sitios.csv. Usa solo los mapas
de 5 m de la app (Site04): los mapas de 5 m nuevos cambian, a proposito, algunas cifras. Necesita los mapas y kernels
(LUNAR_SOURCE_DIR); si no estan, la prueba se salta.
"""
import base64, csv, json, os, sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
SRC = Path(os.environ.get("LUNAR_SOURCE_DIR", ROOT.parent / "luna_polo_sur"))
pytest.importorskip("rasterio"); pytest.importorskip("spiceypy")
if not (SRC / "datos" / "LDEM_80S_80MPP_ADJ.TIF").exists() or not (SRC / "kernels" / "de440s.bsp").exists():
    pytest.skip("faltan los mapas o los kernels (ver scripts/obtener_datos.md)", allow_module_level=True)

import motor_sitio as m  # noqa: E402

DATA = json.loads((ROOT / "data" / "data.json").read_text(encoding="utf-8"))
SITES = {s["id"]: s for s in DATA["sites"]}
RES = {r["id"]: r for r in csv.DictReader(open(ROOT / "auditoria" / "resultados_sitios.csv", encoding="utf-8"))}


def necesita_120(s):
    return max(abs(s["x"]), abs(s["y"])) + m.RADIO_RAYOS > 304000


@pytest.mark.parametrize("sid", sorted(SITES))
def test_mismo_horizonte_y_cifras_que_la_app(sid):
    s = SITES[sid]
    datos = m.archivos_terreno()
    if necesita_120(s) and datos[2] is None:
        pytest.skip("necesita el mapa de 120 m")
    r, (azs, H) = m.analizar(lat=s["lat"], lon=s["lon"], x=s["x"], y=s["y"], usar_finos="app")
    Happ = np.frombuffer(base64.b64decode(s["hz"]), dtype="<i2") / 100.0
    assert np.abs(H - Happ).max() <= 0.006, f"horizonte difiere hasta {np.abs(H - Happ).max():.3f} grados"
    ref = RES[sid]
    for k_new, k_old in (("sol", "sun_19y"), ("tierra", "earth_19y"), ("ambos", "both_19y"),
                         ("noche_max_d", "night_19y"), ("sin_tierra_max_d", "noearth_19y")):
        assert abs(r["anios_19"][k_new] - float(ref[k_old])) <= 0.02, (sid, k_new, r["anios_19"][k_new], ref[k_old])
