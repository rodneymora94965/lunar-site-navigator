# Saca tu propio informe de sitio lunar (gratis)

*[English](OWN_REPORT.md)*

Con este repositorio y datos públicos de la NASA puedes generar, en tu propia computadora, el mismo informe de sitio que usa Solaris Core. Es gratis y no necesita cuenta ni conexión con nosotros.

**Lo que obtienes** (HTML o PDF de unas 6 páginas, más un CSV hora a hora):

- cuándo conviene llegar a tu punto durante un año;
- cuánto tiempo hay Sol, Tierra visible y ambos a la vez;
- la noche más larga dentro de la misión;
- la batería necesaria para sobrevivir la noche;
- las horas de enlace directo con la Tierra (DSN) y la tasa de datos;
- qué tan firme es el resultado y lo que el informe no dice.

**Antes de empezar**

- Windows, macOS o Linux, con Python 3.10 o más nuevo.
- Unos 250 MB libres (1 GB si tu punto está lejos del polo; ver el paso 3).
- Unos 15 minutos la primera vez. Después, cada informe tarda unos segundos.
- Zona cubierta: polo sur, desde unos −80° de latitud hasta el polo.

## Paso 1. Bajar el código

Con git:

```
git clone https://github.com/rodneymora94965/lunar-site-navigator.git
```

O sin git: en GitHub, botón **Code → Download ZIP**, y descomprímelo. La carpeta se llama `lunar-site-navigator`.

## Paso 2. Instalar las librerías

Dentro de la carpeta `lunar-site-navigator`:

```
python -m pip install -r requirements.txt
```

## Paso 3. Bajar los datos de la NASA

Crea, **al lado** de `lunar-site-navigator` (no adentro), una carpeta `luna_polo_sur` con dos subcarpetas, `datos` y `kernels`:

```
tu_carpeta/
  lunar-site-navigator/
  luna_polo_sur/
    datos/
    kernels/
```

Si prefieres otra ubicación, indícala con la variable `LUNAR_SOURCE_DIR`.

**Kernels SPICE (NAIF/JPL), unos 45 MB, en `luna_polo_sur/kernels`:**

```
cd luna_polo_sur/kernels
curl -L -O https://naif.jpl.nasa.gov/pub/naif/generic_kernels/lsk/naif0012.tls
curl -L -O https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de440s.bsp
curl -L -O https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/pck00011.tpc
curl -L -O https://naif.jpl.nasa.gov/pub/naif/generic_kernels/fk/satellites/moon_de440_250416.tf
curl -L -O https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/moon_pa_de440_200625.bpc
```

**Mapa de relieve LOLA de 80 m (NASA PGDA), 189 MB, en `luna_polo_sur/datos`:**

```
cd ../datos
curl -L -O https://pgda.gsfc.nasa.gov/data/LOLA_20mpp/LDEM_80S_80MPP_ADJ.TIF
```

**Solo si tu punto está a más de 104 km del polo** (latitud más al norte de unos −86,6°), baja también el mapa de 120 m (822 MB):

```
curl -L -O https://pgda.gsfc.nasa.gov/data/LOLA_20mpp/LDEM_60S_120MPP_ADJ.TIF
```

**Opcional: mapas de 5 m.** Si tu punto cae en uno de los sitios de alta resolución de la NASA, puedes bajar su mapa `*_final_adj_5mpp_surf.tif` desde [pgda.gsfc.nasa.gov/data/LOLA_5mpp](https://pgda.gsfc.nasa.gov/data/LOLA_5mpp/) y ponerlo en `datos`. Se usa solo, sin cambiar el nombre. Por ejemplo, Site04 (borde de Shackleton): `https://pgda.gsfc.nasa.gov/data/LOLA_5mpp/Site04/Site04_final_adj_5mpp_surf.tif`.

**Para comprobar las descargas** (MD5 de los archivos con los que se probó esta guía):

| Archivo | Tamaño | MD5 |
|---|---|---|
| naif0012.tls | 5 KB | `25a2fff30b0dedb4d76c06727b1895b1` |
| de440s.bsp | 32,7 MB | `3917ee56769db332790c751e2168843d` |
| pck00011.tpc | 131 KB | `3c0bdc01bb4101d6242cf96ece67a586` |
| moon_de440_250416.tf | 19 KB | `3556dde4bb7ca54a89917c301e650bbf` |
| moon_pa_de440_200625.bpc | 12,9 MB | `9f48a8c4cf1c955ac5d3a7d77a127e42` |
| LDEM_80S_80MPP_ADJ.TIF | 189 MB | `553e840f769805963c7b854727cd6286` |
| LDEM_60S_120MPP_ADJ.TIF | 822 MB | `5685ab4990f263eda2bb33882d6406b8` |

En Windows: `certutil -hashfile archivo MD5`. En macOS o Linux: `md5sum archivo` (o `md5 archivo`).

## Paso 4. Calcular los datos de tu sitio

Desde la carpeta `lunar-site-navigator`, con la latitud y la longitud de tu punto (grados; latitud negativa en el sur):

```
python src/datos_informe.py --punto "Mi sitio" -89.80 45.0 --salida mi_sitio.json
```

Tarda unos 10 segundos por punto. Calcula el horizonte del terreno y el Sol y la Tierra hora a hora durante 19 años, desde el 1 de noviembre de 2026.

- Para comparar sitios, repite `--punto` (hasta 4 en total). Los sitios de la app se pueden pedir por número, por ejemplo `--sitio 456`.
- La altura del panel o la antena es de 5 m por defecto. Se cambia con `--altura 2`.

**Comprobación:** con el punto del ejemplo (−89,80; 45,0) debe salir Sol 39,84 %, Tierra 51,32 % y ambos 23,09 %. Si sale eso, todo está bien instalado.

## Paso 5. Generar el informe

```
python src/informe_sitio.py --datos mi_sitio.json --principal "Mi sitio" --llegada 2030-06-21 --dias 14 --salida mi_informe
```

Salen `mi_informe.html` y `mi_informe.csv`. Abre el HTML en el navegador; para tener el PDF, imprímelo como PDF desde el navegador, o instala Playwright una vez y el PDF sale solo:

```
python -m pip install playwright
python -m playwright install chromium
```

**Opciones útiles**

| Opción | Qué hace | Por defecto |
|---|---|---|
| `--llegada AAAA-MM-DD` | fecha de llegada prevista (00:00 UTC) | obligatoria |
| `--dias` | días de la misión en superficie | 14 |
| `--idioma en` | informe en inglés | español |
| `--potencia-noche-w` | consumo para sobrevivir sin Sol, W | 40 |
| `--potencia-dia-w` | consumo con Sol, W | igual al de la noche |
| `--wh-kg` y `--dod` | energía específica y descarga de la batería | 200 y 0,9 |
| `--bateria-kwh` | tu batería: da un veredicto "llega / no llega" | sin veredicto |
| `--potencia-w`, `--ganancia`, `--tope-mbps` | radio en banda X: potencia, antenas (dBi) y tasa máxima | 15 W; 25,5 y 6,9 dBi; 2 Mbps |

`python src/informe_sitio.py --help` las muestra todas.

## Qué tener en cuenta

- Sirve para **comparar** sitios y fechas, no para certificarlos. Las secciones "Qué tan firme es el resultado" y "Lo que este informe no dice" de cada informe explican los límites.
- La energía es un balance, no un modelo térmico.
- No es un producto de la NASA ni está avalado por ella; usa datos públicos de la NASA.

## ¿Necesitas más?

Solaris Core ofrece, por encargo, análisis a medida (datos reales de tu módulo, muchos sitios, mapas de 5 m, revisión y explicación de los números) y talleres para colegios, universidades y clubes. Escríbenos desde [solariscore.com.co/analisis-lunar](https://solariscore.com.co/analisis-lunar).
