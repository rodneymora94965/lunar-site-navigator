"""Análisis posterior bolométrico (promedio de T^4) y figura de la nota (17-dic-2026).
Uso: python bolometrico_y_figura.py   (desde la carpeta validacion_termica, con res4/ de heat1d_subpuntos.py)"""
import csv, json
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
pcp = json.load(open("datos/diviner_pcp_diurno_3x3.json"))
sol = np.genfromtxt("datos/sol_subsolar_2009.csv", delimiter=",", names=True)
binl = (np.floor(sol["lon_subsolar_deg"] / 3.75).astype(int) % 96) + 1
est = np.where(sol["lat_subsolar_deg"] < 0, "sum", "win")
clave = np.array([e + str(b) for e, b in zip(est, binl)])
def modelo_bol(n):
    return (np.array([np.load(f"res4/{n}_{k}_Tsup.npy").astype(float) for k in range(9)]) ** 4).mean(0)
filas = []
for n in ["14", "456", "PCB03", "HW02", "MMA01", "MMP06", "MMO01", "NR107", "NR208", "dGR203", "SP07"]:
    T4 = modelo_bol(n); mod, div = [], []
    for k, v in pcp[n].items():
        s = clave == k
        if s.any(): mod.append(T4[s].mean() ** 0.25); div.append(v[0])
    mod, div = np.array(mod), np.array(div)
    dm, dx = mod.mean() - div.mean(), mod.max() - div.max()
    filas.append(dict(punto=n, bins=len(mod), dif_media=round(dm, 1), dif_max=round(dx, 1),
                      rmse_ciclo=round(float(np.sqrt(((mod - div) ** 2).mean())), 1),
                      corr_ciclo=round(float(np.corrcoef(mod, div)[0, 1]), 3), cumpliria=bool(abs(dm) <= 15 and abs(dx) <= 20)))
w = csv.DictWriter(open("datos/analisis_posterior_bolometrico.csv", "w", newline=""), fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
lon = {"MMA01": -0.94365, "NR208": 57.8114, "dGR203": -71.6955}
fig, ax = plt.subplots(1, 3, figsize=(10, 3.6), sharey=True)
for a, (n, lp) in zip(ax, lon.items()):
    T4 = modelo_bol(n)
    for e, mk, col, lab in (("sum", "o", "C3", "southern summer"), ("win", "s", "C0", "southern winter")):
        xs, d, mb = [], [], []
        for b in range(1, 97):
            k = e + str(b)
            if k in pcp[n] and (clave == k).any():
                xs.append(((b - 0.5) * 3.75 - lp + 180) % 360 / 15); d.append(pcp[n][k][0]); mb.append(T4[clave == k].mean() ** 0.25)
        o = np.argsort(xs); xs = np.array(xs)[o]
        a.plot(xs, np.array(d)[o], mk, ms=3, color=col, alpha=.75, label=f"Diviner PCP, {lab}")
        a.plot(xs, np.array(mb)[o], "-", color=col, lw=1.4, label=f"model, {lab}")
    a.set_title(n); a.set_xlabel("local time (lunar hours)"); a.set_xlim(0, 24); a.set_xticks([0, 6, 12, 18, 24])
ax[0].set_ylabel("bolometric temperature (K)")
h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=4, fontsize=8, frameon=False)
plt.tight_layout(rect=(0, 0.08, 1, 1)); plt.savefig("figura_rnaas_termica.png", dpi=200)
