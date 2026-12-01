"""Valida la implementacion reproduciendo las tablas de diseno publicadas por JPL:
TDA Progress Report 42-127D (1996), Apendice A, Fig. A-3 (orbitador, HGA) y Fig. A-4 (aterrizador, LGA),
banda X 8429.94 MHz, 2.67 UA, DSN 34 m, elevacion 25 grados.
Se usan los valores de la columna 'media' de la tabla (la que suma al Pt publicado):
  orbitador: perdida de circuito tx -1.20, apuntamiento de la nave -0.33 (valor que aparece en la tabla)
  aterrizador: perdida de circuito tx -1.40, polarizacion -0.12.
Supresion de datos de telemetria tomada de la tabla: -0.04 dB (orbitador) y -2.29 dB (aterrizador).
En el orbitador la tabla tiene 0,10 dB de perdida adicional entre Pt/No y Eb/No que la extraccion
del PDF no permite atribuir; se acepta esa diferencia y se documenta."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from enlace import enlace, espacio_db, noise_dbm_hz
import pytest

ATERRIZADOR = dict(p_dbm=44.31, perd_tx=-1.40-0.65, g_tx=9.20, range_km=399_432_000, f_mhz=8429.94, atm=-0.14, g_rx=68.28,
                   apunt_rx=-0.10, pol=-0.12, tsys_k=26.60, rate_bps=40, supr_datos=-2.29, umbral_ebno=2.81)
PUB_ATERRIZADOR = dict(espacio_db=282.99, pt_dbm=-163.61, no_dbm_hz=-184.36, pt_no=20.75, ebno=2.44, margen=-0.37)
ORBITADOR = dict(p_dbm=44.31, perd_tx=-1.20-0.20, g_tx=38.66, apunt_tx=-0.33, range_km=399_432_000, f_mhz=8429.94, atm=-0.14,
                 g_rx=68.08, apunt_rx=-0.10, pol=-0.04, tsys_k=35.65, rate_bps=20000, supr_datos=-0.04, umbral_ebno=2.81)
PUB_ORBITADOR = dict(espacio_db=282.99, pt_dbm=-133.96, no_dbm_hz=-183.09, pt_no=49.13, ebno=5.98, margen=3.17)

def test_aterrizador_todas_las_lineas():
    r = enlace(**ATERRIZADOR)
    for k, v in PUB_ATERRIZADOR.items():
        assert abs(r[k] - v) <= 0.02, (k, round(r[k], 3), v)

def test_orbitador_potencia_y_ruido():
    r = enlace(**ORBITADOR)
    for k in ('espacio_db', 'pt_dbm', 'no_dbm_hz', 'pt_no'):
        assert abs(r[k] - PUB_ORBITADOR[k]) <= 0.02, (k, round(r[k], 3), PUB_ORBITADOR[k])
    for k in ('ebno', 'margen'):   # 0,10 dB sin atribuir en la tabla extraida
        assert abs(r[k] - PUB_ORBITADOR[k]) <= 0.12, (k, round(r[k], 3), PUB_ORBITADOR[k])

def test_espacio_luna_ka_legs():
    # NASA FLR (IEEE Aerospace/Big Sky 2022) Tabla 1: LEGS 18 m, 426 000 km, 234 dB en banda Ka
    assert abs(espacio_db(426_000, 26_250) - 233.4) < 0.6

def test_ruido_basico():
    assert abs(noise_dbm_hz(290) - (-174.0)) < 0.05
