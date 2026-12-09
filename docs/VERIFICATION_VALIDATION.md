# Verification and validation report — Lunar Site Navigator

*[Español](VERIFICACION_VALIDACION.md)*

**Version assessed:** repository `lunar-site-navigator`, the version published with this report (commit `9986d84`, 9 December 2026) · **Author:** Roney Rigg Mora, Solaris Core (ORCID 0009-0009-4912-3435) · **Report date:** 9 December 2026

> **What this document is.** A self-assessment of the model's credibility, organized by the factors of NASA's standard for models and simulations, NASA-STD-7009B (approved 5 March 2024). **It is not an assessment made or endorsed by NASA**, and no independent person has reviewed it yet (see section 6). The standard does not require a minimum level for each factor. It asks that what exists be recorded and reported, and that is what this report does. We do not assign numerical levels: for each factor we give the evidence and what is missing.

---

## 1. Summary

| What was checked | Against | Result | Status |
|---|---|---|---|
| Sun and Earth positions | JPL Horizons, 20 dates, 3 sites | Maximum difference 0.00003° in elevation | Validated |
| Terrain horizon | Synthetic analytic cases | Within tolerance | Verified |
| Sunlight %, 121 cells (Site04) | LROC WAC, 2010-2011 images | Bias −0.3; MAE 1.3; r 0.985 | Validated (amount of light) |
| Sunlight and Earth %, 121 cells | NASA PGDA, 18.6-year average | Sun: bias −0.3; r 0.965. Earth: bias −1.3; r 0.961 | Validated (amount) |
| Sunlight %, 10 flat sites | LROC WAC | Bias **+7.4** points | **The model gives too much light** |
| Time and direction of the light | 5 dated LROC frames (2009) | Mean MCC 0.737 (preset minimum 0.5) | Passes, with limits |
| Illumination, Site 1 | Barker et al. 2021 (NASA) | At 5 m: −0.6 to +2.0 points | Validated at 5 m |
| Illumination, 4 areas | Gläser et al. 2018 | At 2 m: 4 of 4 within the criterion. At ground level: 0 of 3 | Validated at 2 m; **not at ground level** |
| New engine vs the published app | The app's 22 sites | Horizon ≤ 0.005°; figures ≤ 0.02 points | Verified |
| Link calculation | JPL design table (TDA PR 42-127D) | ±0.01 dB | Verified |
| Moon seen from the DSN | JPL Horizons | < 0.001° and < 2 km (0.0011° with astropy 6.1) | Validated |
| Battery for the night | Oleson et al. 2022 (NASA) | 15.7 kWh vs ~20 kWh with margin | Consistent in magnitude |

**Conclusion.** The model is credible for **comparing sites and arrival dates** at the lunar south pole. The conditions are 5 m terrain or the area covered by NASA maps, and a panel or antenna 2 m or more above the ground. **It is not suitable for certifying a site.** Nor is it suitable for deciding on a single figure close to the ground, or on flat terrain chosen for its light without taking off a few points.

---

## 2. Intended use and limits of use

**What it is for.** It answers two questions for a point near the Moon's south pole and a mission of a few days or weeks:

- when there is sunlight for power and when there is line of sight to Earth;
- which arrival date works best.

The site report adds two design calculations: the battery needed for the hours without sunlight, and the direct link with the Deep Space Network (DSN).

**Within the validated domain:**

- latitudes from about −85° to the pole, where there are NASA maps to compare with;
- with 5 m terrain, only in the areas that have it (Site04 and Site01 checked);
- panel or antenna **2 m or more** above the ground;
- 19 years from 1 November 2026, hourly.

**Outside the validated domain.** The program runs in these cases, but the report flags them with a warning:

- between −80° and −85° latitude, where there is no NASA map to compare with;
- more than 104 km from the pole without the 120 m map;
- heights below 2 m.

**Uses not permitted:**

- certifying a landing site;
- assessing landing hazards, slopes or temperature;
- thermal design, since energy is only a balance;
- actual DSN scheduling.

---

## 3. Model description and assumptions

- **Ephemerides:** NAIF/JPL SPICE, DE440s, MOON_ME lunar frame (`moon_de440_250416.tf`, `moon_pa_de440_200625.bpc`), 1 h step.
- **Terrain:** LOLA elevation.
  - 5 m map where it exists, 80 m out to 304 km from the pole and 120 m beyond.
  - Ray tracing in 360 directions out to 200 km, with lunar curvature.
- **Sun:** counted as a point, that is, the disc centre above the horizon. Power uses the visible fraction of the disc.
- **Earth:** the disc centre above the terrain horizon.
- **Other assumptions:**
  - no refraction;
  - observer at 5 m by default (adjustable);
  - vertical 1 m² panel at 30 % efficiency, tracking the Sun in azimuth;
  - no calibration factors.
- **Energy:** hour-by-hour balance. Defaults:
  - 40 W survival power and 90 % depth of discharge;
  - 200 Wh/kg;
  - landing with a full battery.
- **Link:** X band, standard design equations, DSN 34 m antennas and 83 K of lunar noise. Ground multipath is given as a 0 to 20 dB range.

---

## 4. Model capability assessment

The five capability factors of NASA-STD-7009B.

### 4.1 Data pedigree

All sources are public and downloadable. Links, sizes and MD5 checksums are in `docs/OWN_REPORT.md`, checked on 9 December 2026.

| Data | Source | Reference |
|---|---|---|
| Ephemerides | NAIF/JPL, DE440s | Park et al. 2021, AJ 161, 105 |
| 80 m and 120 m elevation | NASA PGDA, product 90 | Barker et al. 2023, PSJ 4, 183 |
| 5 m elevation | NASA PGDA, landing sites | Barker et al. 2021, PSS 203, 105119 |
| Measured illumination | LROC WAC, `WAC_POLE_ILL_PCT_SOUTH_100M` (PDS) | Speyerer and Robinson 2013 |
| Computed illumination | NASA PGDA, `AVGVISIB_85S_060M_201608` | Mazarico et al. 2011 |
| Points in candidate regions | Wueller et al. 2026, Zenodo 17084058 | CC BY 4.0 |

**Reading errors found and corrected:**

1. An 8-bit navigation GeoTIFF was read as a percentage. It was actually stretched and saturated at about 45 %.
2. The PGDA maps were read one pixel off (about 85 m).

Both old readings are documented and were not deleted (`auditoria/validacion/escala_lroc.md`, `RESUMEN_VALIDACION.md`).

**Pending:** confirm byte for byte that the app's `Site04_surf.tif` is the file PGDA publishes.

### 4.2 Verification (does the code do what it says?)

- **Automated tests:** 147 tests in 12 files (`tests/`).
  - They run automatically in GitHub Actions on every change, on Python 3.10 and 3.12.
  - Without the NASA data, 136 pass and the 11 that need that data are skipped.
  - With the data, the engine and report tests pass as well (checked on 9 December 2026); only 8 that need the 120 m map are skipped.
  - All 36 browser tests (Playwright) pass.
  - They cover:
    - horizon against analytic cases;
    - the app's JavaScript against Python;
    - ephemerides;
    - the engine against the app;
    - report, energy, link, regions and terrain truncation.
- **New engine vs the published app:** it reproduces the 22 sites with the horizon within 0.005° and the figures within 0.02 points.
- **Link calculation:** it reproduces line by line JPL's X-band lander design table (TDA PR 42-127D, 1996), within ±0.01 dB. In the orbiter table, 0.10 dB remains unattributed. It is documented and was not tuned away.
- **Energy:** a test fixes the case published by NASA: 354 h at 40 W gives 15.7 kWh and 79 kg.
- **External reproducibility:** the public guide was tested end to end on a clean clone. The point −89.80 / 45.0 gives the same result as on the author's PC: 39.84 % / 51.32 % / 23.09 %.
- **Weaknesses:**
  - The tests that need the NASA data (about 1.3 GB) do not run on GitHub; they are run by hand on the author's PC.
  - **The comparison of the Moon from Goldstone depends on the astropy version.** With astropy 8 (Python 3.12 or newer) it gives 0.0002°. With astropy 6.1, which is what installs on Python 3.10, it gives 0.0011°, above the preset 0.001° limit. For that version up to 0.002° is accepted, and this is documented in the test. The cause has not been investigated.

### 4.3 Validation (does the model represent reality?)

**a) Against images of the Moon (LROC WAC, 2010-2011).** This is the only physical measurement available.

- In 121 cells of Site04: bias −0.3 points, MAE 1.3, r 0.985, slope 1.00, uncalibrated.
- **At 10 flat sites the model gives about 7 points too much light.** Part of this is explained by choosing flat terrain (other flat pockets give +3.9) and by resolution (5 m vs 100 m). Part remains **unexplained**.

**b) Against NASA's computation (PGDA, 18.6 years).** It uses the same elevation source, so it is an independent method but **not an independent measurement**.

- Sun: r 0.965, MAE 1.6.
- Earth: r 0.961, MAE 3.1.

**c) Time and direction of the light.**

- We compared 5 dated LROC frames, chosen without looking at them.
- Shadow was separated with a threshold that does not use the model, at 6400 points.
- MCC of +0.474, +0.877, +0.815, +0.777 and +0.743; mean 0.737 against the preset minimum of 0.5.
- In all 5 it beats three false controls, which range from −0.30 to +0.36.
- **Limits:** it only covers 2009, Site04 and the Sun at 1.3–1.6° elevation. The first frame falls below 0.5 on its own.

**d) Against published studies:**

- **Barker et al. 2021, Site 1, 7 areas.** At 5 m, the area average is between −0.6 and +2.0 points. At 1 m, between −3.4 and +8.0; this is expected, because Barker publishes a 1st percentile (conservative).
- **Gläser et al. 2018, same coordinates and dates (2017-2037).** The criterion was set before running: the published figure must fall within our ±100 m range, with a 5-point tolerance.
  - At 2 m: **4 of 4 pass**. For example, Shackleton 85.5 % published vs 84.1 % ours.
  - **At ground level: 0 of 3.** We give 13 to 33 points less light. The likely cause is how the nearest terrain is handled, but it has not been demonstrated.
  - Context: published studies differ by up to 25 points at the same place.

**e) Ephemerides and DSN:** Sun and Earth against JPL Horizons (0.00003°); the Moon from Goldstone against Horizons (< 0.001°, < 2 km).

**Not validated against measurements:**

- Earth visibility (no image measures it);
- the 2026-2045 prediction (the images are from 2009-2011);
- points between −80° and −85° (Peak near Cabeus B, Mons Mouton Plateau and Nobile Rim 2);
- energy, which was only compared with a NASA estimate, not with a real mission.

**Open differences:**

- **de Gerlache Rim 2:** LROC gives 15.9 % against the model's 56.5 %, while PGDA gives 54.9 %.
- **Haworth:** PGDA gives 36.9 % against 47.7 %.
- **Site 14:** the speckled surroundings in PGDA remain unexplained.

### 4.4 Development technical review

- Development was reviewed with AI assistants (Claude and Codex), with written audits (`auditoria/auditoria_codex.md`).
- Acceptance criteria were set before running the comparisons and were not changed afterwards.
- **There has been no review by an independent human expert.** This is the most important gap in the report (see section 6).

### 4.5 Process and product management

- **Version control:** Git and GitHub, with full history.
- **Licence and citation:** MIT; version archived on Zenodo (DOI 10.5281/zenodo.24791254); `CITATION.cff` metadata.
- **Traceability of every public figure:**
  - sources in `docs/SOURCES.md` and `docs/entrega/fuentes_cifras.md`;
  - calculation scripts in `auditoria/scripts_calculo/`;
  - results in `auditoria/validacion/`.
- **AI use:** declared in the README and in `docs/entrega/declaracion_ia.md`.
- **Continuous integration:** the tests run automatically in GitHub Actions (`.github/workflows/pruebas.yml`).
- **Weak:** there is no formal per-version changelog.

---

## 5. Results assessment (each site report)

The six results factors, applied to a typical report generated with `informe_sitio.py`.

### 5.1 Use assessment

Each report states:

- the terrain used at the point (5 m or 80 m);
- the panel or antenna height;
- whether the site has a published comparison (LROC/PGDA) or only the general validation.

In addition, the report warns on its own, in the short answer, when the point is north of −85° (no NASA map to compare with) or when the panel is below 2 m (outside the validated domain). A test fixes both warnings.

### 5.2 Input pedigree

- The inputs are the coordinates, date, mission days and height, plus the lander data (power draw, battery, radio, antennas).
- The defaults have a published source:
  - 40 W, 90 % and 200 Wh/kg, from Oleson et al. 2022;
  - X band and DSN antennas, from JPL.
- The report recommends using the real lander values.

### 5.3 Uncertainty characterization

Uncertainty is reported **quantitatively but not formally**: there is no error propagation. These measured ranges are reported:

| Source of uncertainty | Size | How it was obtained |
|---|---|---|
| Model vs measurement, general terrain | MAE 1.3–1.6 points of sunlight | LROC and PGDA, 121 cells |
| Model vs measurement, flat terrain | ~+7 points (too much light) | LROC, 10 sites |
| Point position | For example, site 14: 33–58 % sunlight when moving ±100 m | ±100 m grid in each report |
| Panel height | For example, site 14: 42 % at 2 m, 49 % at 5 m, 57 % at 10 m | Recomputed per height |
| Difference between published studies | Up to 25 points at the same place | Gläser 2018, table 1 |
| Ephemerides | Negligible (< 0.0001°) | JPL Horizons |
| Ground multipath | 0 to 20 dB | JPL range; no site-specific model |
| Battery | No uncertainty of its own: it depends on the lander inputs | Stated in the report |

**Not included in the uncertainty:**

- the LOLA elevation's own error;
- the difference between a 5 m point and a 100 m pixel beyond what was measured;
- temperature;
- dust.

### 5.4 Results robustness

- **Moving the point ±100 m:** each report gives the range. Site 456 is robust (sunlight 20–22 %); site 14 is not (33–58 %).
- **Terrain resolution:** going from 80 m to 5 m changes the point by 0.5 points or less, but it changes the ±100 m ranges. For example, at Haworth the minimum sunlight drops from 45.4 to 37.5.
- **Terrain beyond 304 km:** adding it did not change any figure at the 13 sites.
- **Period:** 10-year and 19-year results are in `auditoria/resultados_sitios.csv`. The 19 years cover the 18.6-year nodal cycle.

### 5.5 Use/analysis technical review

As in 4.4: no independent human review yet.

### 5.6 Use process management

- Each report comes with the hourly CSV, the assumptions in view, the issue date and a notice of what it does not say.
- Anyone can repeat it with the public guide and the same code.
- The footer of each report states which code version generated it (Git commit, and whether there were unsaved local changes).

---

## 6. Warnings, gaps and plan

**Fixed on 9 December 2026, before publishing this report:**

- the tests run automatically on GitHub;
- the report warns about latitude and about heights below 2 m;
- the footer states the code commit.

The browser tests, thought to be outdated, all 36 pass: the November problem was in another copy of the app.

**Warnings every result must carry:**

1. It is for comparing sites and dates, not certifying them.
2. On flat terrain the model can give about 7 points too much light.
3. Below 2 m height it is not validated (0 of 3 against Gläser at ground level).
4. Earth visibility is only validated against another computation (PGDA), not against measurements.
5. Between −80° and −85° there is no comparison with NASA maps.
6. Energy is a balance, not a thermal model.
7. It is not a NASA product and is not endorsed by NASA.

**Gaps and what we will do:**

| Gap | Plan |
|---|---|
| No independent human review | Ask a named expert to review and sign this report |
| Tests with NASA data do not run on GitHub | Keep running them by hand before each version, or publish a reduced data set |
| Moon from the DSN: 0.0011° with astropy 6.1 (Python 3.10) | Investigate the cause |
| Ground-level difference against Gläser | Investigate the handling of the nearest terrain (first metres) |
| de Gerlache Rim 2, Haworth and site 14 | Our own diagnosis; keep the warnings until explained |
| Uncertainty without formal propagation | Use the 100 error clones of the 5 m elevation published by PGDA |
| App's Site04 not checked byte for byte | Compare with the PGDA file |

---

## 7. Who did it

Roney Rigg Mora is a telecommunications technician (ITCR, Telematics; CCNP Routing and Switching) and an independent developer (Solaris Core, Costa Rica). The code, documentation and this report were made with AI assistance (Claude and Codex) under his direction. Every figure comes from a script in the repository, and the tests fix the main ones.

---

## 8. References

- NASA-STD-7009B, *Standard for Models and Simulations*, approved 5 March 2024.
- Barker, M. K. et al. 2021, *Planetary and Space Science* 203, 105119.
- Barker, M. K. et al. 2023, *Planetary Science Journal* 4, 183.
- Gläser, P. et al. 2018, *Planetary and Space Science* 162 (preprint NTRS 20170007365).
- Mazarico, E. et al. 2011, *Icarus* 211, 1066–1081.
- Oleson, S., Colozza, A. and Uguccini, A. 2022, *Overnight Power & Thermal Solutions for Lunar Landers*, NTRS 20220018215.
- Park, R. S. et al. 2021, *Astronomical Journal* 161, 105.
- JPL, TDA Progress Report 42-127D (1996).
- Wueller, L. et al. 2026, *JGR Planets* 131(3), e2025JE009434; data on Zenodo 17084058.
