"""heat1d en los 9 subpuntos de cada punto (albedo de Foote et al. 2020, sin terreno vecino). Lee luz_sub/luz_<punto>_<k>.csv (de luz_subpuntos.py) y guarda en res4/ un json con la media de superficie, la máxima y la media a 2 cm, y la serie horaria de superficie (_Tsup.npy). Usado en las pruebas 3 y 4."""
import json, sys
from pathlib import Path
import numpy as np
from heat1d import planets
from heat1d.config import Configurator
from heat1d.profile import Profile
from heat1d.fourier_solver import solve_fourier_matrix

S0 = 1361.0
def albedo_foote(i_rad):
    i = np.degrees(i_rad)
    return 1.3299e-5 * i ** 2 - 1.0248e-4 * i + 0.14382

P = planets.Moon
cfg = Configurator(b=20)
prof = Profile(P, lat=np.radians(-89.0), config=cfg)
z = prof.z
OUT = Path("res4"); OUT.mkdir(exist_ok=True)
for f in sorted(Path("luz_sub").glob("luz_*_[0-8].csv")):
    nombre = f.stem[4:]
    dest = OUT / f"{nombre}.json"
    if dest.exists():
        continue
    d = np.genfromtxt(f, delimiter=",", names=True)
    cos_i, frac, r = d["cos_incidencia_pendiente"], d["fraccion_disco_visible"], d["dist_sol_ua"]
    Q = S0 / r ** 2 * cos_i * frac * (1 - albedo_foote(np.arccos(np.clip(cos_i, 0, 1))))
    T = solve_fourier_matrix(Q, 3600.0, z, np.diff(z), prof.kc, prof.rho, P, P.Qb, chi=cfg.chi)
    t2 = np.array([np.interp(0.02, z, T[i]) for i in range(T.shape[0])])
    res = dict(Tsup_media=float(T[:, 0].mean()), Tsup_max=float(T[:, 0].max()), T2cm_media=float(t2.mean()),
               sol_pct=float((frac > 0).mean() * 100))
    json.dump(res, open(dest, "w")); np.save(OUT / f"{nombre}_Tsup.npy", T[:, 0].astype(np.float32))
    print(nombre, {k: round(v, 1) for k, v in res.items()}, flush=True)
print("FIN", flush=True)
