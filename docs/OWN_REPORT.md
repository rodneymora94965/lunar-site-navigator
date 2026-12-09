# Make your own lunar site report (free)

*[Español](INFORME_PROPIO.md)*

With this repository and public NASA data you can generate, on your own computer, the same site report Solaris Core uses. It is free and needs no account or contact with us.

**What you get** (an HTML or PDF of about 6 pages, plus an hour-by-hour CSV):

- when it is best to arrive at your point over a year;
- how much of the time there is sunlight, Earth in view, and both at once;
- the longest night during the mission;
- the battery needed to survive the night;
- direct-to-Earth (DSN) link hours and data rate;
- how robust the result is, and what the report does not say.

**Before you start**

- Windows, macOS or Linux, with Python 3.10 or newer.
- About 250 MB free (1 GB if your point is far from the pole; see step 3).
- About 15 minutes the first time. After that, each report takes a few seconds.
- Coverage: south pole, from about −80° latitude to the pole.

## Step 1. Get the code

With git:

```
git clone https://github.com/rodneymora94965/lunar-site-navigator.git
```

Or without git: on GitHub, **Code → Download ZIP**, and unzip it. The folder is called `lunar-site-navigator`.

## Step 2. Install the libraries

Inside the `lunar-site-navigator` folder:

```
python -m pip install -r requirements.txt
```

## Step 3. Download the NASA data

**Next to** `lunar-site-navigator` (not inside it), create a folder `luna_polo_sur` with two subfolders, `datos` and `kernels`:

```
your_folder/
  lunar-site-navigator/
  luna_polo_sur/
    datos/
    kernels/
```

To use another location, set the `LUNAR_SOURCE_DIR` variable.

**SPICE kernels (NAIF/JPL), about 45 MB, in `luna_polo_sur/kernels`:**

```
cd luna_polo_sur/kernels
curl -L -O https://naif.jpl.nasa.gov/pub/naif/generic_kernels/lsk/naif0012.tls
curl -L -O https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de440s.bsp
curl -L -O https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/pck00011.tpc
curl -L -O https://naif.jpl.nasa.gov/pub/naif/generic_kernels/fk/satellites/moon_de440_250416.tf
curl -L -O https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/moon_pa_de440_200625.bpc
```

**LOLA 80 m elevation map (NASA PGDA), 189 MB, in `luna_polo_sur/datos`:**

```
cd ../datos
curl -L -O https://pgda.gsfc.nasa.gov/data/LOLA_20mpp/LDEM_80S_80MPP_ADJ.TIF
```

**Only if your point is more than 104 km from the pole** (latitude north of about −86.6°), also download the 120 m map (822 MB):

```
curl -L -O https://pgda.gsfc.nasa.gov/data/LOLA_20mpp/LDEM_60S_120MPP_ADJ.TIF
```

**Optional: 5 m maps.** If your point falls in one of NASA's high-resolution sites, download its `*_final_adj_5mpp_surf.tif` map from [pgda.gsfc.nasa.gov/data/LOLA_5mpp](https://pgda.gsfc.nasa.gov/data/LOLA_5mpp/) into `datos`. It is picked up automatically, no renaming needed. For example, Site04 (Shackleton rim): `https://pgda.gsfc.nasa.gov/data/LOLA_5mpp/Site04/Site04_final_adj_5mpp_surf.tif`.

**To check the downloads** (MD5 of the files this guide was tested with):

| File | Size | MD5 |
|---|---|---|
| naif0012.tls | 5 KB | `25a2fff30b0dedb4d76c06727b1895b1` |
| de440s.bsp | 32.7 MB | `3917ee56769db332790c751e2168843d` |
| pck00011.tpc | 131 KB | `3c0bdc01bb4101d6242cf96ece67a586` |
| moon_de440_250416.tf | 19 KB | `3556dde4bb7ca54a89917c301e650bbf` |
| moon_pa_de440_200625.bpc | 12.9 MB | `9f48a8c4cf1c955ac5d3a7d77a127e42` |
| LDEM_80S_80MPP_ADJ.TIF | 189 MB | `553e840f769805963c7b854727cd6286` |
| LDEM_60S_120MPP_ADJ.TIF | 822 MB | `5685ab4990f263eda2bb33882d6406b8` |

On Windows: `certutil -hashfile file MD5`. On macOS or Linux: `md5sum file` (or `md5 file`).

## Step 4. Compute the data for your site

From the `lunar-site-navigator` folder, with your point's latitude and longitude (degrees; negative latitude in the south):

```
python src/datos_informe.py --punto "My site" -89.80 45.0 --salida my_site.json
```

It takes about 10 seconds per point. It computes the terrain horizon and the Sun and Earth hour by hour for 19 years, from 1 November 2026.

- To compare sites, repeat `--punto` (up to 4 in total). The app's sites can be requested by number, for example `--sitio 456`.
- The panel or antenna height is 5 m by default. Change it with `--altura 2`.

**Check:** with the example point (−89.80, 45.0) you should get Sun 39.84%, Earth 51.32% and both 23.09%. If you do, everything is installed correctly.

## Step 5. Generate the report

```
python src/informe_sitio.py --datos my_site.json --principal "My site" --llegada 2030-06-21 --dias 14 --idioma en --salida my_report
```

You get `my_report.html` and `my_report.csv`. Open the HTML in your browser; to get a PDF, print it to PDF from the browser, or install Playwright once and the PDF is made automatically:

```
python -m pip install playwright
python -m playwright install chromium
```

**Useful options**

| Option | What it does | Default |
|---|---|---|
| `--llegada YYYY-MM-DD` | planned arrival date (00:00 UTC) | required |
| `--dias` | surface mission days | 14 |
| `--idioma en` | report in English | Spanish |
| `--potencia-noche-w` | survival power without sunlight, W | 40 |
| `--potencia-dia-w` | power with sunlight, W | same as night |
| `--wh-kg` and `--dod` | battery specific energy and depth of discharge | 200 and 0.9 |
| `--bateria-kwh` | your battery: gives a "makes it / falls short" verdict | no verdict |
| `--potencia-w`, `--ganancia`, `--tope-mbps` | X-band radio: power, antennas (dBi) and maximum rate | 15 W; 25.5 and 6.9 dBi; 2 Mbps |

`python src/informe_sitio.py --help` lists them all.

## Keep in mind

- It is for **comparing** sites and dates, not certifying them. The sections "How robust the result is" and "What this report does not say" in each report explain the limits.
- Energy is a balance, not a thermal model.
- It is not a NASA product and is not endorsed by NASA; it uses public NASA data.

## Need more?

Solaris Core offers, on request, custom analysis (your lander's real data, many sites, 5 m maps, review and explanation of the numbers) and workshops for schools, universities and clubs. Contact us at [solariscore.com.co/en/lunar-analysis](https://solariscore.com.co/en/lunar-analysis).
