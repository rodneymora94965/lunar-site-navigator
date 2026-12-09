"""Pruebas del generador general de informes (src/informe_sitio.py).
Necesitan un JSON de datos: el de la app (extraer.py) o el del motor (python src/datos_informe.py --sitio 456 --sitio 14 --sitio 1358 --sitio 964).
Ruta en la variable DATOS_INFORME (por defecto .cache/datos_informe_test.json); sin ese archivo la prueba se salta."""
import json, os, re, sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
DATOS = Path(os.environ.get('DATOS_INFORME', ROOT / '.cache' / 'datos_informe_test.json'))
pytestmark = pytest.mark.skipif(not DATOS.exists(), reason=f'falta {DATOS}')


def correr(tmp_path, *extra, nombre='inf'):
    import informe_sitio as g
    return g.main(['--datos', str(DATOS), *extra, '--sin-pdf', '--salida', str(tmp_path / nombre)])


def test_reproduce_informe_456(tmp_path):
    r = correr(tmp_path, '--principal', '456', '--llegada', '2030-06-21', '--dias', '14')
    # mismas conclusiones que el informe de ejemplo del 30-nov y el calendario de la app
    assert r['mejor'] == '2030-08-07'
    assert round(r['P']['sun']) == 4 and round(r['P']['night'], 1) == 13.4
    assert round(r['B']['both']) == 73 and round(r['B']['night'], 1) == 3.2
    # con datos de la app: 189 y 287 h; con datos del motor puede cambiar 1-2 h en el borde (27-77 de 166 554 horas cambian)
    assert abs(r['enlace_h'][0] - 189) <= 3 and abs(r['enlace_h'][1] - 287) <= 3
    csv = (tmp_path / 'inf.csv').read_text(encoding='utf-8').splitlines()
    filas = [l for l in csv if not l.startswith('#')]
    assert len(filas) == 1 + 2 * 4 * 336          # cabecera + 2 misiones x 4 sitios x 336 h
    assert len(filas[0].split(',')) == len(filas[1].split(','))


def test_ingles_sin_espanol(tmp_path):
    correr(tmp_path, '--principal', '456', '--llegada', '2030-06-21', '--idioma', 'en', nombre='en')
    t = re.sub(r'<svg.*?</svg>|<style>.*?</style>', '', (tmp_path / 'en.html').read_text(encoding='utf-8'), flags=re.S)
    assert not re.findall(r'\w*[áéíóúñ¿]\w*', t)
    assert not re.findall(r'\{[a-z_]+\}', t)


def test_otro_sitio_y_duracion(tmp_path):
    r = correr(tmp_path, '--principal', '14', '--comparar', '456', '--llegada', '2031-03-02', '--dias', '28', nombre='s14')
    assert r['plan'] == '2031-03-02' and r['B']['both'] >= r['P']['both']
    csv = [l for l in (tmp_path / 's14.csv').read_text(encoding='utf-8').splitlines() if not l.startswith('#')]
    assert len(csv) == 1 + 2 * 2 * 28 * 24


def test_varias_alturas(tmp_path):
    d = json.loads(DATOS.read_text(encoding='utf-8')); d['hobs'] = 2.0
    otro = tmp_path / 'd2.json'; otro.write_text(json.dumps(d), encoding='utf-8')
    import informe_sitio as g
    r = g.main(['--datos', str(DATOS), '--datos', str(otro), '--principal', '456', '--llegada', '2030-06-21', '--sin-pdf', '--salida', str(tmp_path / 'h')])
    assert sorted(r['alturas']) == [2.0, 5.0]
    assert 'Altura del panel o la antena' in (tmp_path / 'h.html').read_text(encoding='utf-8')


def test_fecha_fuera_de_rango(tmp_path):
    with pytest.raises(ValueError):
        correr(tmp_path, '--principal', '456', '--llegada', '2050-01-01')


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


def test_seccion_energia(tmp_path):
    r = correr(tmp_path, '--principal', '456', '--llegada', '2030-06-21', '--dias', '14', '--bateria-kwh', '10', nombre='e')
    # prototipo del 9-dic: 14,1 kWh en la prevista (4 % de Sol) y la mejor llegada pide menos
    assert abs(r['energia']['P']['kwh'] - 14.1) < 0.2 and not r['energia']['P']['recarga']
    assert r['energia']['B']['kwh'] < r['energia']['P']['kwh']
    t = (tmp_path / 'e.html').read_text(encoding='utf-8')
    assert 'Energía para la noche' in t and 'no llega' in t and 'Aviso:' in t
