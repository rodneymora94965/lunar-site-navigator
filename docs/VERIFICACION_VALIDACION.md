# Informe de verificación y validación — Lunar Site Navigator

*[English](VERIFICATION_VALIDATION.md)*

**Versión evaluada:** repositorio `lunar-site-navigator`, la versión publicada junto con este informe (sobre el commit `21284c3`, 9 de diciembre de 2026) · **Autor:** Roney Rigg Mora, Solaris Core (ORCID 0009-0009-4912-3435) · **Fecha del informe:** 9 de diciembre de 2026

> **Qué es este documento.** Una autoevaluación de credibilidad del modelo, ordenada según los factores de la norma de la NASA para modelos y simulaciones, NASA-STD-7009B (aprobada el 5 de marzo de 2024). **No es una evaluación hecha ni avalada por la NASA**, y no la ha revisado todavía ninguna persona independiente (ver la sección 6). La norma no exige un nivel mínimo en cada factor; pide que se registre y se informe lo que hay. Eso es lo que hace este informe. No asignamos niveles numéricos: damos la evidencia de cada factor y lo que falta.

---

## 1. Resumen

| Qué se comprobó | Contra qué | Resultado | Estado |
|---|---|---|---|
| Posición del Sol y la Tierra | JPL Horizons, 20 fechas, 3 sitios | Diferencia máxima 0,00003° en elevación | Validado |
| Horizonte del terreno | Casos analíticos sintéticos | Dentro de la tolerancia | Verificado |
| % de Sol, 121 celdas (Site04) | LROC WAC, imágenes 2010-2011 | Sesgo −0,3; MAE 1,3; r 0,985 | Validado (cantidad de luz) |
| % de Sol y Tierra, 121 celdas | NASA PGDA, promedio de 18,6 años | Sol: sesgo −0,3; r 0,965. Tierra: sesgo −1,3; r 0,961 | Validado (cantidad) |
| % de Sol, 10 sitios planos | LROC WAC | Sesgo **+7,4** puntos | **El modelo da luz de más** |
| Hora y dirección de la luz | 5 fotogramas LROC con fecha (2009) | MCC medio 0,737 (mínimo fijado 0,5) | Aprueba, con límites |
| Iluminación, Site 1 | Barker et al. 2021 (NASA) | A 5 m: −0,6 a +2,0 puntos | Validado a 5 m |
| Iluminación, 4 zonas | Gläser et al. 2018 | A 2 m: 4 de 4 dentro del criterio. A ras del suelo: 0 de 3 | Validado a 2 m; **no a ras del suelo** |
| Motor nuevo frente a la app publicada | Los 22 sitios de la app | Horizonte ≤ 0,005°; cifras ≤ 0,02 puntos | Verificado |
| Cálculo de enlace | Tabla de diseño de JPL (TDA PR 42-127D) | ±0,01 dB | Verificado |
| Luna vista desde la DSN | JPL Horizons | < 0,001° y < 2 km (0,0011° con astropy 6.1) | Validado |
| Batería para la noche | Oleson et al. 2022 (NASA) | 15,7 kWh frente a ~20 kWh con margen | Coherente en magnitud |

**Conclusión.** El modelo es creíble para **comparar sitios y fechas de llegada** en el polo sur lunar. Las condiciones son terreno de 5 m o la zona que cubren los mapas de la NASA, y un panel o antena a 2 m o más del suelo. **No sirve para certificar un sitio.** Tampoco para decidir con una sola cifra cerca del suelo, ni en terreno plano elegido por su luz sin restarle unos puntos.

---

## 2. Uso previsto y límites de uso

**Para qué sirve.** Responde dos preguntas para un punto del polo sur de la Luna y una misión de pocos días o semanas:

- cuándo hay Sol para generar energía y cuándo hay línea de vista a la Tierra;
- qué fecha de llegada conviene.

El informe de sitio añade dos cálculos de diseño: la batería necesaria para las horas sin Sol y el enlace directo con la Red de Espacio Profundo (DSN).

**Dentro del dominio validado:**

- latitudes desde unos −85° hasta el polo, donde hay mapas de la NASA para comparar;
- con terreno de 5 m, solo en las zonas que lo tienen (Site04 y Site01 comprobados);
- panel o antena a **2 m o más** sobre el suelo;
- 19 años desde el 1 de noviembre de 2026, cada hora.

**Fuera del dominio validado.** El programa funciona en estos casos, pero el informe los marca con aviso:

- entre −80° y −85° de latitud, donde no hay mapa de la NASA para comparar;
- más de 104 km del polo sin el mapa de 120 m;
- alturas menores de 2 m.

**Usos no permitidos:**

- certificar un sitio de aterrizaje;
- evaluar riesgos de aterrizaje, pendientes o temperatura;
- diseño térmico, porque la energía es solo un balance;
- planificación real de la DSN.

---

## 3. Descripción del modelo y supuestos

- **Efemérides:** SPICE de NAIF/JPL, DE440s, marco lunar MOON_ME (`moon_de440_250416.tf`, `moon_pa_de440_200625.bpc`), paso de 1 h.
- **Terreno:** relieve LOLA.
  - Mapa de 5 m donde existe, 80 m hasta 304 km del polo y 120 m más allá.
  - Trazado de rayos en 360 direcciones hasta 200 km, con curvatura lunar.
- **Sol:** cuenta como punto, es decir, el centro del disco sobre el horizonte. La potencia usa la fracción del disco visible.
- **Tierra:** el centro del disco sobre el horizonte del terreno.
- **Otros supuestos:**
  - sin refracción;
  - observador a 5 m por defecto (se puede cambiar);
  - panel vertical que sigue al Sol en azimut, de 1 m² con 30 % de eficiencia;
  - sin factores de calibración.
- **Energía:** balance hora a hora. Valores por defecto:
  - 40 W para sobrevivir y 90 % de descarga;
  - 200 Wh/kg;
  - aterrizaje con la batería llena.
- **Enlace:** banda X, ecuaciones estándar de diseño, antenas de 34 m de la DSN y ruido lunar de 83 K. El rebote en el suelo se da como rango de 0 a 20 dB.

---

## 4. Evaluación de la capacidad del modelo

Los cinco factores de capacidad de NASA-STD-7009B.

### 4.1 Pedigrí de los datos

Todas las fuentes son públicas y se pueden descargar. Las direcciones, tamaños y MD5 están en `docs/INFORME_PROPIO.md`, comprobados el 9 de diciembre de 2026.

| Dato | Fuente | Referencia |
|---|---|---|
| Efemérides | NAIF/JPL, DE440s | Park et al. 2021, AJ 161, 105 |
| Relieve 80 m y 120 m | NASA PGDA, producto 90 | Barker et al. 2023, PSJ 4, 183 |
| Relieve 5 m | NASA PGDA, sitios de aterrizaje | Barker et al. 2021, PSS 203, 105119 |
| Iluminación medida | LROC WAC, `WAC_POLE_ILL_PCT_SOUTH_100M` (PDS) | Speyerer y Robinson 2013 |
| Iluminación calculada | NASA PGDA, `AVGVISIB_85S_060M_201608` | Mazarico et al. 2011 |
| Puntos de regiones candidatas | Wueller et al. 2026, Zenodo 17084058 | CC BY 4.0 |

**Errores de lectura encontrados y corregidos:**

1. Un GeoTIFF de navegación de 8 bits se leía como porcentaje. En realidad estaba estirado y saturaba cerca del 45 %.
2. Los mapas de PGDA se leían un píxel desplazado (unos 85 m).

Las dos lecturas viejas están documentadas y no se borraron (`auditoria/validacion/escala_lroc.md`, `RESUMEN_VALIDACION.md`).

**Pendiente:** confirmar byte a byte que el `Site04_surf.tif` de la app es el archivo publicado por PGDA.

### 4.2 Verificación (¿el código hace lo que dice?)

- **Pruebas automáticas:** 147 pruebas en 12 archivos (`tests/`). Corren solas en GitHub Actions con cada cambio, en Python 3.10 y 3.12. Sin los datos de la NASA pasan 136 y se saltan 11, las que necesitan esos datos. Con los datos también pasan las del motor y las del informe (comprobado el 9 de diciembre de 2026); solo se saltan 8 que piden el mapa de 120 m. Las 36 pruebas del navegador (Playwright) pasan. Cubren:
  - horizonte contra casos analíticos;
  - el JavaScript de la app contra Python;
  - efemérides;
  - el motor contra la app;
  - informe, energía, enlace, regiones y truncamiento del terreno.
- **Motor nuevo frente a la app publicada:** reproduce los 22 sitios con horizonte a 0,005° o menos y cifras a 0,02 puntos o menos.
- **Cálculo de enlace:** reproduce línea por línea la tabla de diseño de un aterrizador en banda X de JPL (TDA PR 42-127D, 1996), a ±0,01 dB. En la tabla del orbitador quedan 0,10 dB sin atribuir. Están documentados y no se ajustaron.
- **Energía:** la prueba fija el caso publicado por la NASA: 354 h a 40 W dan 15,7 kWh y 79 kg.
- **Reproducibilidad externa:** la guía pública se probó de punta a punta en un clon limpio. Con el punto −89,80 / 45,0 sale lo mismo que en la PC del autor: 39,84 % / 51,32 % / 23,09 %.
- **Debilidades:**
  - Las pruebas que necesitan los datos de la NASA (unos 1,3 GB) no corren en GitHub; se corren a mano en la PC del autor.
  - **La comparación de la Luna desde Goldstone depende de la versión de astropy.** Con astropy 8 (Python 3.12 o más nuevo) da 0,0002°. Con astropy 6.1, que es lo que se instala en Python 3.10, da 0,0011°, por encima del límite de 0,001° fijado. Para esa versión se acepta hasta 0,002° y queda documentado en la prueba. La causa no se investigó.

### 4.3 Validación (¿el modelo representa la realidad?)

**a) Contra imágenes de la Luna (LROC WAC, 2010-2011).** Es la única medición física disponible.

- En 121 celdas de Site04: sesgo −0,3 puntos, MAE 1,3, r 0,985, pendiente 1,00, sin calibrar.
- **En 10 sitios planos el modelo da unos 7 puntos de luz de más.** Parte se explica por la selección de terreno plano (otros bolsones planos dan +3,9) y por la resolución (5 m frente a 100 m). Una parte queda **sin explicar**.

**b) Contra el cálculo de la NASA (PGDA, 18,6 años).** Usa la misma fuente de relieve, así que es un método independiente pero **no una medición independiente**.

- Sol: r 0,965, MAE 1,6.
- Tierra: r 0,961, MAE 3,1.

**c) Hora y dirección de la luz.**

- Comparamos 5 fotogramas LROC con fecha, elegidos sin mirarlos.
- La sombra se separó con un umbral que no usa el modelo, en 6400 puntos.
- MCC de +0,474, +0,877, +0,815, +0,777 y +0,743; media 0,737 frente al mínimo fijado de 0,5.
- En los 5 supera a tres controles falsos, que van de −0,30 a +0,36.
- **Límites:** solo cubre 2009, Site04 y el Sol a 1,3–1,6° de altura. El primer fotograma queda por debajo de 0,5 por sí solo.

**d) Contra estudios publicados:**

- **Barker et al. 2021, Site 1, 7 zonas.** A 5 m, el promedio de zona queda entre −0,6 y +2,0 puntos. A 1 m, entre −3,4 y +8,0; esperable, porque Barker publica un percentil 1 (conservador).
- **Gläser et al. 2018, mismas coordenadas y fechas (2017-2037).** El criterio se fijó antes de correr: la cifra publicada debe caer dentro de nuestro rango ±100 m, con 5 puntos de tolerancia.
  - A 2 m: **4 de 4 cumplen**. Por ejemplo, Shackleton 85,5 % publicado frente a 84,1 % nuestro.
  - **A ras del suelo: 0 de 3.** Damos entre 13 y 33 puntos menos de luz. La causa probable es cómo se trata el terreno más cercano, pero no está demostrada.
  - Contexto: entre estudios publicados hay hasta 25 puntos de diferencia en el mismo lugar.

**e) Efemérides y DSN:** Sol y Tierra contra JPL Horizons (0,00003°); la Luna desde Goldstone contra Horizons (< 0,001°, < 2 km).

**Sin validar con mediciones:**

- la visibilidad de la Tierra (ninguna imagen la mide);
- la predicción para 2026-2045 (las imágenes son de 2009-2011);
- los puntos entre −80° y −85° (Peak near Cabeus B, Mons Mouton Plateau y Nobile Rim 2);
- la energía, que solo se comparó con una estimación de la NASA, no con una misión real.

**Diferencias abiertas:**

- **de Gerlache Rim 2:** LROC da 15,9 % frente a 56,5 % del modelo, mientras PGDA da 54,9 %.
- **Haworth:** PGDA da 36,9 % frente a 47,7 %.
- **Sitio 14:** el entorno moteado en PGDA sigue sin explicar.

### 4.4 Revisión técnica del desarrollo

- El desarrollo se revisó con asistentes de IA (Claude y Codex), con auditorías escritas (`auditoria/auditoria_codex.md`).
- Los criterios de aprobación se fijaron antes de correr las comparaciones y no se cambiaron después.
- **No ha habido revisión de una persona experta independiente.** Es la brecha más importante del informe (ver la sección 6).

### 4.5 Gestión del proceso y del producto

- **Control de versiones:** Git y GitHub, con historial completo.
- **Licencia y citación:** MIT; versión archivada en Zenodo (DOI 10.5281/zenodo.24791254); metadatos `CITATION.cff`.
- **Trazabilidad de cada cifra pública:**
  - fuentes en `docs/SOURCES.md` y `docs/entrega/fuentes_cifras.md`;
  - scripts de cálculo en `auditoria/scripts_calculo/`;
  - resultados en `auditoria/validacion/`.
- **Uso de IA:** declarado en el README y en `docs/entrega/declaracion_ia.md`.
- **Integración continua:** las pruebas corren solas en GitHub Actions (`.github/workflows/pruebas.yml`).
- **Débil:** no hay un registro formal de cambios por versión.

---

## 5. Evaluación de los resultados (cada informe de sitio)

Los seis factores de resultados, aplicados a un informe típico generado con `informe_sitio.py`.

### 5.1 Evaluación del uso

Cada informe declara:

- el terreno que usó en el punto (5 m o 80 m);
- la altura del panel o la antena;
- si el sitio tiene una comparación publicada (LROC/PGDA) o solo la validación general.

Además, el informe avisa por sí solo en la respuesta corta cuando el punto queda al norte de −85° (sin mapa de la NASA para comparar) o cuando el panel está a menos de 2 m (fuera del dominio validado). Una prueba fija los dos avisos.

### 5.2 Pedigrí de las entradas

- Las entradas son las coordenadas, la fecha, los días de misión y la altura, más los datos del módulo (consumo, batería, radio, antenas).
- Los valores por defecto tienen fuente publicada:
  - 40 W, 90 % y 200 Wh/kg, de Oleson et al. 2022;
  - banda X y antenas de la DSN, de JPL.
- El informe recomienda usar los valores del módulo real.

### 5.3 Caracterización de la incertidumbre

La incertidumbre se informa **de forma cuantitativa pero no formal**: no hay propagación de errores. Se informan estos rangos medidos:

| Fuente de incertidumbre | Tamaño | Cómo se obtuvo |
|---|---|---|
| Modelo frente a medición, terreno general | MAE 1,3–1,6 puntos de Sol | LROC y PGDA, 121 celdas |
| Modelo frente a medición, terreno plano | ~+7 puntos (da luz de más) | LROC, 10 sitios |
| Posición del punto | Por ejemplo, sitio 14: 33–58 % de Sol al mover ±100 m | Malla ±100 m en cada informe |
| Altura del panel | Por ejemplo, sitio 14: 42 % a 2 m, 49 % a 5 m, 57 % a 10 m | Recálculo por altura |
| Diferencia entre estudios publicados | Hasta 25 puntos en el mismo lugar | Gläser 2018, tabla 1 |
| Efemérides | Despreciable (< 0,0001°) | JPL Horizons |
| Rebote de la señal en el suelo | 0 a 20 dB | Rango de JPL; sin modelo por sitio |
| Batería | Sin incertidumbre propia: depende de las entradas del módulo | Declarado en el informe |

**No incluido en la incertidumbre:**

- el error propio del relieve LOLA;
- la diferencia entre un punto de 5 m y un píxel de 100 m más allá de lo medido;
- la temperatura;
- el polvo.

### 5.4 Robustez de los resultados

- **Al mover el punto ±100 m:** cada informe da el rango. El sitio 456 es robusto (Sol 20–22 %); el 14 no (33–58 %).
- **Resolución del terreno:** pasar de 80 m a 5 m cambia el punto en 0,5 puntos o menos, pero cambia los rangos de ±100 m. Por ejemplo, en Haworth el mínimo de Sol baja de 45,4 a 37,5.
- **Terreno más allá de 304 km:** agregarlo no cambió ninguna cifra en los 13 sitios.
- **Periodo:** 10 y 19 años dan resultados en `auditoria/resultados_sitios.csv`. Los 19 años cubren el ciclo nodal de 18,6 años.

### 5.5 Revisión técnica del uso

Igual que en 4.4: sin revisión humana independiente todavía.

### 5.6 Gestión del uso

- Cada informe trae el CSV hora a hora, los supuestos a la vista, la fecha de emisión y un aviso de qué no dice.
- Cualquiera puede repetirlo con la guía pública y el mismo código.
- El pie de cada informe dice con qué versión del código se generó (commit de Git, y si había cambios locales sin guardar).

---

## 6. Advertencias, brechas y plan

**Corregido el 9 de diciembre de 2026, antes de publicar este informe:** las pruebas corren solas en GitHub; el informe avisa por latitud y por altura bajo 2 m; el pie dice el commit del código. Las pruebas del navegador, que se creían desactualizadas, pasan las 36: el problema de noviembre era de otra copia de la app.

**Advertencias que todo resultado debe llevar:**

1. Sirve para comparar sitios y fechas, no para certificarlos.
2. En terreno plano el modelo puede dar unos 7 puntos de luz de más.
3. Por debajo de 2 m de altura no está validado (0 de 3 contra Gläser a ras del suelo).
4. La visibilidad de la Tierra solo está validada contra otro cálculo (PGDA), no contra mediciones.
5. Entre −80° y −85° no hay comparación con mapas de la NASA.
6. La energía es un balance, no un modelo térmico.
7. No es un producto de la NASA ni está avalado por ella.

**Brechas y lo que haremos:**

| Brecha | Plan |
|---|---|
| Sin revisión humana independiente | Pedir a una persona experta, con nombre, que revise y firme este informe |
| Las pruebas con datos de la NASA no corren en GitHub | Seguir corriéndolas a mano antes de cada versión, o publicar un juego de datos reducido |
| Luna desde la DSN: 0,0011° con astropy 6.1 (Python 3.10) | Investigar la causa |
| Diferencia a ras del suelo frente a Gläser | Investigar el trato del terreno cercano (primeros metros) |
| de Gerlache Rim 2, Haworth y sitio 14 | Diagnóstico propio; mantener los avisos mientras no se expliquen |
| Incertidumbre sin propagación formal | Usar los 100 clones de error del relieve de 5 m publicados por PGDA |
| Site04 de la app sin comprobar byte a byte | Comparar con el archivo de PGDA |

---

## 7. Quién lo hizo

Roney Rigg Mora es técnico en telecomunicaciones (ITCR, Telemática; CCNP Routing and Switching) y desarrollador independiente (Solaris Core, Costa Rica). El código, la documentación y este informe se hicieron con apoyo de IA (Claude y Codex) bajo su dirección. Cada cifra sale de un script del repositorio, y las pruebas fijan las principales.

---

## 8. Referencias

- NASA-STD-7009B, *Standard for Models and Simulations*, aprobada el 5 de marzo de 2024.
- Barker, M. K. et al. 2021, *Planetary and Space Science* 203, 105119.
- Barker, M. K. et al. 2023, *Planetary Science Journal* 4, 183.
- Gläser, P. et al. 2018, *Planetary and Space Science* 162 (preprint NTRS 20170007365).
- Mazarico, E. et al. 2011, *Icarus* 211, 1066–1081.
- Oleson, S., Colozza, A. y Uguccini, A. 2022, *Overnight Power & Thermal Solutions for Lunar Landers*, NTRS 20220018215.
- Park, R. S. et al. 2021, *Astronomical Journal* 161, 105.
- JPL, TDA Progress Report 42-127D (1996).
- Wueller, L. et al. 2026, *JGR Planets* 131(3), e2025JE009434; datos en Zenodo 17084058.
