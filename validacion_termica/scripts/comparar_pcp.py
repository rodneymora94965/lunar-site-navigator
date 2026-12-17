import json, csv, numpy as np, sys
pcp = json.load(open(sys.argv[1]))
sol = np.genfromtxt(sys.argv[2], delimiter=",", names=True)
binl = (np.floor(sol["lon_subsolar_deg"] / 3.75).astype(int) % 96) + 1
est = np.where(sol["lat_subsolar_deg"] < 0, "sum", "win")
clave = np.array([e + str(b) for e, b in zip(est, binl)])
ref = {}
filas = []
for n in pcp:
    T = np.mean([np.load(f"res4/{n}_{k}_Tsup.npy") for k in range(9)], axis=0)
    mod, div = [], []
    for k, v in pcp[n].items():
        sel = clave == k
        if sel.any():
            mod.append(T[sel].mean()); div.append(v[0])
    mod, div = np.array(mod), np.array(div)
    dm, dx = mod.mean() - div.mean(), mod.max() - div.max()
    filas.append(dict(punto=n, bins_comparados=len(mod), modelo_media=round(mod.mean(), 1), diviner_media=round(div.mean(), 1),
                      dif_media=round(dm, 1), modelo_max=round(mod.max(), 1), diviner_max=round(div.max(), 1), dif_max=round(dx, 1),
                      corr_ciclo=round(float(np.corrcoef(mod, div)[0, 1]), 3),
                      aprueba=bool(abs(dm) <= 15 and abs(dx) <= 20)))
w = csv.DictWriter(open(sys.argv[3], "w", newline=""), fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
for f in filas: print(f)
print(sum(f["aprueba"] for f in filas), "/", len(filas))
