# Thermal validation against Diviner (Dec 2026)

Scripts, data and the preregistration record behind the second Lunar Site Navigator note:
*Surface Temperatures at Lunar South Polar Sites: Testing a 1D Thermal Model against Direct Diviner Measurements*.

The illumination comes from the Navigator engine in `../src` (unchanged). Ground temperature comes from
[heat1d](https://github.com/phayne/heat1d) v0.4.1 (Hayne et al. 2017, MIT), with the incidence-dependent
albedo of Foote et al. (2020, Eq. 9).

## What is here

| File | What it is |
|---|---|
| `CRITERIO_PREREGISTRADO.md` | Preregistration record, in Spanish: criteria written before each run, the results of tests 1–4 as obtained, and the clarifications added afterwards. |
| `diagnostico_referencia_PRP_16dic.md` | How the Polar Resource Product lookup was checked, and the error found in it. |
| `figura_rnaas_termica.png` | Figure 1 of the note. |
| `scripts/luz_para_heat1d.py` | Hourly illumination at each site (test 1). |
| `scripts/prueba2_terreno.py` | Test 2: Foote albedo plus heating by neighboring terrain (view factors from 240 m facets). |
| `scripts/luz_subpuntos.py` | Hourly illumination at a 3 × 3 grid of sub-points, 300 m apart (tests 3 and 4). |
| `scripts/heat1d_subpuntos.py` | heat1d at each sub-point. |
| `scripts/extraer_pcp_navegador.js` | Extraction of the Diviner Polar Cumulative Product (diurnal, by subsolar longitude) with HTTP range requests from the PDS Geosciences Node. |
| `scripts/comparar_pcp.py` | Test 4: model against the PCP, linear average (preregistered). |
| `scripts/bolometrico_y_figura.py` | Post hoc radiance (T⁴) average and Figure 1. |
| `datos/` | The 11 sites, the extracted Diviner values (PRP and PCP), the subsolar point of the model year and the results of each test. |

## Results in one paragraph

Against direct Diviner measurements (PCP, 240 m, 2009–2019) the preregistered test did not pass (3/11 sites).
The diurnal cycle is reproduced (correlation ≥ 0.9 at 10 of 11 sites). Averaging the model as a bolometric
temperature (decided after seeing the data, reported as post hoc) the mean agrees at all 11 sites
(−7.3 to +8.5 K, RMS 5.1 K); the daytime maximum is underestimated by 18–33 K at 7 sites. The Polar Resource
Product is model output, not a measurement, so tests 1–3 compared model against model.

## Reproducing

1. Illumination (needs the Navigator terrain and SPICE kernels, see the main README):
   `python scripts/luz_subpuntos.py`
2. heat1d (about 1.5 min per sub-point): `python scripts/heat1d_subpuntos.py`
3. Comparison: `python scripts/comparar_pcp.py datos/diviner_pcp_diurno_3x3.json datos/sol_subsolar_2009.csv resultado.csv`
   and `python scripts/bolometrico_y_figura.py`.

Scripts were written for the author's folders; adjust the paths at the top of each one.

AI assistance (Claude, Anthropic) was used for code, data extraction and drafting; all choices and results
were reviewed by the author. License: MIT, as the rest of the repository. Diviner data: NASA PDS
(Williams et al. 2019; Paige et al. 2010).
