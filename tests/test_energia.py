"""Pruebas del informe que NO necesitan datos de la NASA: corren en GitHub Actions.
Energía para la noche (contra Oleson et al. 2022), avisos de dominio y versión del código."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

def test_energia_contra_oleson_2022():
    # Oleson, Colozza y Uguccini 2022 (NTRS 20220018215): noche lunar de 354 h, ~40 W, 90 % de descarga, ~200 Wh/kg -> ~20 kWh / ~100 kg con margen
    import numpy as np, informe_sitio as g
    q = {'pw': np.zeros(354, dtype='<f4'), 'sv': np.zeros(354, dtype=np.uint8)}
    e = g.energia(q, 0, 354, p_noche=40, dod=0.9, wh_kg=200)
    assert abs(e['kwh'] - 15.73) < 0.01 and abs(e['kg'] - 78.7) < 0.1      # sin margen: por debajo de las cifras de la NASA, mismo orden
    assert not e['recarga'] and e['h_noche'] == 354


def test_energia_recarga_con_sol():
    import numpy as np, informe_sitio as g
    sv = np.r_[np.zeros(100), np.ones(100)].astype(np.uint8)
    pw = np.where(sv, 1361.0, 0.0).astype('<f4')            # 1 m2 al 30 % -> ~408 W con Sol
    e = g.energia({'pw': pw, 'sv': sv}, 0, 200, p_noche=40)
    assert abs(e['kwh'] - 40 * 100 / 0.9 / 1000) < 1e-6 and e['recarga']


def test_avisos_de_dominio():
    import informe_sitio as g
    assert g.avisos_dominio(-89.8, 5.0) == []
    assert g.avisos_dominio(-84.6, 5.0) == ['av_lat']          # fuera de los mapas de la NASA (85-90 S)
    assert g.avisos_dominio(-89.8, 1.0) == ['av_alt']          # bajo 2 m: no validado (Glaser 2018 a ras del suelo)
    assert g.avisos_dominio(None, 2.0) == []
    for idioma in ('es', 'en'):
        for k in ('av_lat', 'av_alt', 'version'):
            assert k in g.T[idioma]


def test_commit_del_codigo():
    import informe_sitio as g
    c = g.commit_codigo()
    assert c == 'desconocido' or len(c.split()[0]) >= 7
