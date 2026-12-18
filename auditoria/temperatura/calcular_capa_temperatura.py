import numpy as np, json, glob, csv
sol=np.genfromtxt('/home/claude/p3/sol_subsolar_2009.csv',delimiter=',',names=True)
binl=(np.floor(sol['lon_subsolar_deg']/3.75).astype(int)%96)+1
est=np.where(sol['lat_subsolar_deg']<0,'sum','win')
clave=np.array([e+str(b) for e,b in zip(est,binl)]); ks=np.unique(clave)
pcp=json.load(open('/home/claude/p3/pcp_diurno.json'))
reg={'rpcb':'PCB03','rhw':'HW02','rmma':'MMA01','rmmp':'MMP06','rmmo':'MMO01','rnr1':'NR107','rnr2':'NR208','rdgr2':'dGR203','rsp':'SP07'}
ids=['14','456','1358','964','1417','2298','1643','2238','616','1598','im2','shack','polo']+list(reg)
out=[]
for sid in ids:
    key=reg.get(sid,sid); val=key in pcp
    d='/home/claude/p3/res4' if val else '/home/claude/p5/res5'
    T4=(np.stack([np.load(f'{d}/{key}_{k}_Tsup.npy').astype(float) for k in range(9)])**4).mean(0)
    curva=np.array([T4[clave==k].mean()**0.25 for k in ks])
    sol_pct=np.mean([json.load(open(f'{d}/{key}_{k}.json'))['sol_pct'] for k in range(9)])
    r=dict(id=sid,fuente=key,T_media=round(float(curva.mean()),1),sol_pct=round(float(sol_pct),1),bins=len(ks))
    if val:
        m=[(T4[clave==k].mean()**0.25,v[0]) for k,v in pcp[key].items() if (clave==k).any()]
        m=np.array(m); r['dif_vs_diviner']=round(float(m[:,0].mean()-m[:,1].mean()),1)
    out.append(r)
w=csv.DictWriter(open('capa_temperatura.csv','w',newline=''),fieldnames=['id','fuente','T_media','sol_pct','bins','dif_vs_diviner']);w.writeheader();w.writerows(out)
for r in out: print(r)
