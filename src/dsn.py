"""Visibilidad de la Luna desde los tres complejos de la DSN (elevacion y distancia topocentrica).
Efemeride lunar: astropy 'builtin' (ERFA). Validada contra JPL Horizons en test_dsn.py."""
import numpy as np, warnings
from astropy.utils import iers
iers.conf.auto_download = False
from astropy.time import Time
from astropy.coordinates import EarthLocation, AltAz, get_body, solar_system_ephemeris
import astropy.units as u
warnings.filterwarnings('ignore')
# Coordenadas aproximadas de una antena de cada complejo (lon E, lat, altura km)
COMPLEJOS = {'Goldstone': (243.1105, 35.4259, 1.0), 'Madrid': (355.7520, 40.4313, 0.8), 'Canberra': (148.9813, -35.4024, 0.7)}
def luna_desde(complejo, utc_list):
    lon, lat, h = COMPLEJOS[complejo]
    loc = EarthLocation(lon=lon*u.deg, lat=lat*u.deg, height=h*u.km)
    t = Time(utc_list, scale='utc')
    with solar_system_ephemeris.set('builtin'):
        m = get_body('moon', t, loc)
    aa = m.transform_to(AltAz(obstime=t, location=loc))
    return aa.alt.deg, aa.distance.to(u.km).value
