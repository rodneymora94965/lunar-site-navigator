"""Calculo de enlace (link budget) Luna -> Tierra. Ecuaciones estandar de diseno (JPL/DSN):
Pt = P_tx + perdidas_tx + G_tx - perdida_apuntamiento - L_espacio - L_atm + G_rx - L_apunt_rx - L_pol
No = 10 log10(k T_sys)   ;   Eb/No = Pt/No + supresion_datos - 10 log10(R)   ;   margen = Eb/No - umbral
"""
import math
K_DBM = -198.5991  # 10*log10(1.380649e-23 W/K) + 30  -> dBm/Hz/K
C = 299_792.458    # km/s

def espacio_db(range_km, f_mhz):
    return 20 * math.log10(4 * math.pi * range_km * 1e3 * f_mhz * 1e6 / (C * 1e3))

def noise_dbm_hz(tsys_k):
    return K_DBM + 10 * math.log10(tsys_k)

def enlace(p_dbm, f_mhz, range_km, g_tx, g_rx, tsys_k, rate_bps=None, perd_tx=0.0, apunt_tx=0.0,
           atm=0.0, apunt_rx=0.0, pol=0.0, supr_datos=0.0, umbral_ebno=None, multitrayecto=0.0):
    ls = espacio_db(range_km, f_mhz)
    pt = p_dbm + perd_tx + g_tx + apunt_tx - ls + atm + g_rx + apunt_rx + pol + multitrayecto
    no = noise_dbm_hz(tsys_k)
    r = dict(espacio_db=ls, pt_dbm=pt, no_dbm_hz=no, pt_no=pt - no)
    if rate_bps:
        r['ebno'] = r['pt_no'] + supr_datos - 10 * math.log10(rate_bps)
        if umbral_ebno is not None:
            r['margen'] = r['ebno'] - umbral_ebno
    return r

def tasa_max(pt_no, umbral_ebno, margen_db, supr_datos=0.0):
    """Tasa de datos maxima (bps) que deja el margen pedido."""
    return 10 ** ((pt_no + supr_datos - umbral_ebno - margen_db) / 10)
