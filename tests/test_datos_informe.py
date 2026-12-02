"""El generador de datos del informe (src/datos_informe.py) da las mismas cifras que la app.

Con los mismos mapas que la app (solo Site04 de 5 m), el sitio 456 debe reproducir las cifras de 19 anios
de data/data.json y auditoria/resultados_sitios.csv, y los rangos de +-100 m exactos.
Comprobado ademas (dic-2026, fuera de esta prueba) contra los datos hora a hora sacados de la app:
diferencias de 0,0005 grados en Sol y Tierra y de 0,0055 grados en el margen sobre el horizonte
(redondeo del horizonte guardado en data.json); 27 a 77 horas de 166 554 cambian de estado en el borde.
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

import datos_informe as di  # noqa: E402


def test_sitio_456_como_la_app():
    s = di.sitios_app()["456"]
    r = di.calcular(s["es"], s["en"], s["lat"], s["lon"], s["x"], s["y"], sid="456", mapas="app")
    ref = {x["id"]: x for x in csv.DictReader(open(ROOT / "auditoria" / "resultados_sitios.csv", encoding="utf-8"))}["456"]
    for k, kk in (("sun", "sun_19y"), ("earth", "earth_19y"), ("both", "both_19y"), ("night", "night_19y"), ("noearth", "noearth_19y")):
        assert abs(r["stat"][k] - float(ref[kk])) <= 0.02, (k, r["stat"][k], ref[kk])
    assert r["rng"] == {k: [float(v) for v in s["rng"][k]] for k in r["rng"]}
    sv = np.frombuffer(base64.b64decode(r["sv"]), np.uint8)
    assert len(sv) == r["n"] and abs(100 * sv.mean() - r["stat"]["sun"]) < 1e-9
