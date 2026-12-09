#!/usr/bin/env python3
"""Informe de sitio lunar, general: cualquier sitio, fecha de llegada, duracion, alturas e idioma.

Entrada: uno o mas JSON con datos hora a hora (src/datos_informe.py, o el formato extraido de la app).
  Cada JSON es una altura de panel/antena (campo "hobs"). El primero es la altura principal del informe.
Salida: <salida>.html, <salida>.pdf (si hay Playwright) y <salida>.csv

Ejemplos:
  python informe_sitio.py --datos datos_5m.json --principal 456 --llegada 2030-06-21 --dias 14
  python informe_sitio.py --datos d5.json --datos d2.json --datos d1.json --principal "Mi sitio" --llegada 2031-03-02 --dias 28 --idioma en
"""
import argparse, base64, csv, datetime as dt, io, json, math, sys
from pathlib import Path
import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
UTC = dt.timezone.utc
SOL, TIE, AMB, GRIS, TXT = '#d98e04', '#2f6db5', '#2e8b57', '#9aa3ad', '#1f2933'
EFF, AREA = 0.30, 1.0  # mismos valores por defecto de la app
# Comparaciones directas publicadas que tenemos por sitio (de la app). Sin entrada => no se inventa nada.
VALIDACION_SITIO = {'456': dict(lroc=15, pgda=23)}

# ---------------------------------------------------------------- textos
T = {
 'es': dict(
  mes=['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'],
  dec=',', kicker='Solaris Core · Informe de sitio lunar', titulo='{sitio}: ¿cuándo conviene llegar?',
  meta='Misión de {dias} días en superficie · llegada prevista {plan} · panel/antena a {h} m · emitido {hoy}',
  ej='EJEMPLO', corto='Respuesta corta:',
  r_mala='con la llegada prevista ({plan}), {sitio} tiene Sol el {sun} % de la misión y una noche más larga de {night} días.',
  r_buena='con la llegada prevista ({plan}), {sitio} tiene Sol y Tierra a la vez el {both} % del tiempo y una noche más larga de {night} días.',
  r_mejor='Llegando el <b>{mejor}</b>, el mismo sitio tiene Sol y Tierra a la vez el <b>{both} %</b> del tiempo, Sol el {sun} % y una noche más larga de {night} días. Es la mejor llegada de {anio} para una misión de {dias} días en este sitio.',
  r_igual='La fecha prevista ya es la mejor llegada de {anio} para una misión de {dias} días en este sitio.',
  r_alt='Si la fecha no se puede mover, en la fecha prevista el sitio cercano con más Sol y Tierra es {alt} ({both} %); revise su rango ±100 m en la sección de solidez antes de cambiar de sitio.',
  k1='Tiempo con Sol y Tierra (prevista → mejor)', k2='Tiempo con Sol', k3='Noche más larga dentro de la misión', k4='Potencia media del modelo, panel de 1 m² al 30 %',
  s1='1. Calendario de llegadas en {anio}', s1p='Cada punto es una misión de {dias} días que empieza ese día a las 00:00 UTC. La altura es el porcentaje del tiempo con Sol y Tierra visibles a la vez.',
  f1lab='% del tiempo con Sol y Tierra', f1prev='Fecha prevista', f1mej='Mejor fecha', f1ley='Verde: {sitio} · gris: sitios cercanos',
  f1cap='Figura 1. Las ventanas buenas se repiten cada mes lunar; su altura cambia con la temporada.',
  s2='2. Comparación con sitios cercanos', t1='<b>Tabla 1.</b> Llegada prevista, {plan}, {dias} días.', t2='<b>Tabla 2.</b> Mejor llegada para {sitio}, {mejor}, {dias} días.',
  t3='<b>Tabla 3.</b> Mejor llegada de {anio} para cada sitio, por tiempo con Sol y Tierra.',
  enc=['Sitio', 'Sol %', 'Tierra %', 'Ambos %', 'Noche más larga (d)', 'Más tiempo sin Tierra (d)', 'Potencia media (W)'],
  enc3=['Sitio', 'Su mejor llegada', 'Ambos %', 'Noche más larga (d)'],
  capt='Porcentajes sobre las {h} horas de la misión. Sol visible: centro del disco sobre el horizonte local. Tierra visible: centro sobre el horizonte local. La potencia usa la fracción de disco visible y un panel vertical que sigue al Sol en azimut.',
  s3='3. Hora a hora durante la misión', fila=['Sol', 'Tierra', 'Ambos'], f2a='Llegada prevista: {d}', f2b='Mejor llegada: {d}', xdias='Días desde la llegada (00:00 UTC)',
  f2cap='Figura 2. Estado de cada hora en {sitio}. Color: visible; gris claro: oculto por el terreno o bajo el horizonte.',
  ygrad='Grados sobre el horizonte local', hzlab='horizonte del terreno',
  f3cap='Figura 3. Mejor llegada: cuántos grados están el Sol y la Tierra por encima (o por debajo) del horizonte del terreno. El Sol llega como máximo a {smax}° sobre el terreno: con un margen pequeño, unos metros de diferencia en el terreno o en la altura del panel cambian el resultado.',
  t4='<b>Tabla 4.</b> Ventanas con Sol y Tierra a la vez, mejor llegada ({mejor}).', enc4=['Empieza', 'Termina', 'Horas'],
  t4cap='La ventana más larga dura {h} horas. Las horas se cuentan en pasos de 1 h.', t4none='No hay ventanas con Sol y Tierra a la vez en esta misión.',
  sh='Altura del panel o la antena', th='<b>Tabla {n}.</b> {sitio} según la altura, llegada prevista y mejor llegada.',
  ench=['Altura', 'Ambos % (prevista)', 'Noche (d, prevista)', 'Ambos % (mejor)', 'Noche (d, mejor)', 'Sol % en 19 años'],
  shcap='Cada altura se calcula con su propio horizonte. Unos metros de mástil pueden cambiar mucho la luz en el polo sur.',
  s4='{n}. Comunicaciones directas con la Tierra',
  s4p='Con la Tierra sobre el terreno y al menos una antena de 34 m de la DSN viendo la Luna a más de {elev}°, hay enlace posible <b>{hP} horas</b> en la fecha prevista y <b>{hB} horas</b> en la mejor fecha, de las {h} de la misión. Algún complejo de la DSN ve la Luna {dsn} de {h} horas.',
  t5='<b>Tabla {n}.</b> Tasa de datos y volumen en la misión, banda X, {w} W, margen de {m} dB.',
  enc5=['Antena', 'Rebote en el suelo', 'Tasa (prevista)', 'GB (prevista)', 'Tasa (mejor)', 'GB (mejor)'],
  ant='Antena de {g} dBi', reb0='sin rebote', reb1='peor caso (−{mp} dB)',
  t5cap='Tasa: la mayor de las horas con enlace, con un tope de {tope} Mbps que depende del radio. Volumen: suma de todas las horas con enlace, como si la DSN estuviera asignada todo ese tiempo; en la práctica la DSN se comparte y se agenda.',
  s4dec='<b>Lo que decide el resultado</b> no suele ser la potencia: lo deciden las horas con Tierra visible y el rebote de la señal en el suelo, porque desde el polo sur la Tierra se ve a menos de {emax}° de altura. JPL usa 20 a 25 dB como peor caso en banda X por debajo de unos 12°; no hay un modelo validado para un sitio concreto, por eso la tabla da los dos extremos.',
  sup='<b>Supuestos:</b> {f} MHz; {w} W de salida y {perd} dB de pérdidas; {ants}; {apunt} dB de apuntamiento; DSN de 34 m con 68,2 dBi y 26,6 K, más 83 K de ruido de la Luna en su borde (JPL); codificación convolucional (7,1/2) con umbral de 2,81 dB; distancia real de cada hora desde el complejo que ve la Luna más alta. <b>Validación:</b> la calculadora reproduce línea por línea la tabla de diseño publicada por JPL para un aterrizador en banda X (TDA PR 42-127D, ±0,01 dB), y la posición de la Luna vista desde Goldstone coincide con JPL Horizons (menos de 0,001° y 2 km).',
  se='{n}. Energía para la noche',
  sep='Balance de energía hora a hora: con Sol, el panel ({area} m² al {eff} %) carga la batería y el módulo consume {pd} W; sin Sol consume {pn} W para sobrevivir. La batería necesaria es el mayor déficit acumulado dividido por la profundidad de descarga ({dod} %), y la masa usa {whkg} Wh/kg. Se supone que el módulo aterriza con la batería llena. Los valores por defecto son los de un aterrizador genérico de la NASA; conviene poner los del módulo real.',
  q_plan='Llegada prevista', q_mej='Mejor llegada', se_plan='<b>Llegada prevista:</b> hace falta una batería de <b>{kwh} kWh</b> (unos {kg} kg); {rec}',
  se_mej='<b>Mejor llegada:</b> <b>{kwh} kWh</b> (unos {kg} kg); {rec}',
  se_cero='<b>{q}:</b> no hace falta batería para la noche: el Sol se ve todo el tiempo de la misión.', se_si='al final de la misión el panel ya la volvió a llenar.', se_no='al final de la misión le faltan {f} kWh para estar llena (termina en sombra; el siguiente periodo de Sol la recupera).', se_no2='al final de la misión le faltan {f} kWh para estar llena: el Sol de la misión no alcanza a recuperarla.',
  se_osc='<b>Aviso:</b> en la llegada prevista hay Sol solo el {sun} % del tiempo. La misión vive casi solo de la carga con que aterriza.',
  se_bat='<b>Con la batería indicada de {b} kWh</b> el módulo {v} en la llegada prevista y {v2} en la mejor llegada.', se_ok='llega', se_nok='no llega (faltan {x} kWh)',
  te='<b>Tabla {n}.</b> Batería necesaria para {dias} días, por sitio.', ence=['Sitio', 'Prevista: kWh', 'Prevista: kg', 'Mejor: kWh', 'Mejor: kg'],
  se_ref='<b>Referencias:</b> con este mismo cálculo, una noche lunar completa (354 h) a 40 W pide 15,7 kWh y unos 79 kg a 200 Wh/kg. La NASA (Oleson et al. 2022, NTRS 20220018215) estima unos 20 kWh y 100 kg, con margen, para un aterrizador genérico. El rover VIPER de la NASA aguantaba como máximo 50 horas de oscuridad continua. SLIM, de JAXA, no se diseñó para la noche y aun así sobrevivió tres: sobrevivir sin diseño es suerte, no un plan.',
  av_lat='<b>Aviso:</b> el punto está a {lat}° de latitud, fuera de la zona donde podemos comparar con mapas de la NASA (de 85° S al polo). Sus cifras no están validadas contra mediciones ni contra otros cálculos.',
  av_alt='<b>Aviso:</b> panel o antena a {h} m. Por debajo de 2 m el modelo no está validado: frente a Gläser et al. 2018 da menos luz que lo publicado a ras del suelo.',
  version='Código: commit {c}',
  s5='{n}. Qué tan firme es el resultado',
  b_rng='<b>Al mover el punto ±100 m</b>, el Sol de {sitio} en todo el periodo de 19 años va de {s0} a {s1} %, y Sol con Tierra de {b0} a {b1} %.',
  b_val='<b>Contra mapas de la NASA:</b> el modelo da {m} % de Sol en este sitio; LROC (imágenes 2010-2011) da {l} % y PGDA (cálculo de la NASA con LOLA, promedio de 18,6 años) da {p} %.',
  b_noval='<b>Contra mapas de la NASA:</b> para este punto no tenemos una comparación directa publicada; la validación general del método está en la línea siguiente.',
  b_gen='<b>Método validado</b> contra mapas de la NASA (LROC y PGDA, correlación 0,985 y 0,965 en 121 celdas) y contra Barker et al. 2021 en el Site 1 (a 5 m, diferencia de −0,6 a +2,0 puntos). En los sitios de la app el modelo tiende a dar más luz que LROC, unos 7 puntos en promedio. Entre estudios publicados hay hasta 25 puntos de diferencia en un mismo lugar.',
  b_eph='<b>Efemérides:</b> la posición del Sol y la Tierra coincide con JPL Horizons en 20 fechas y 3 sitios, con diferencia menor a 0,0001°.',
  s6='{n}. Método',
  m1='Posición del Sol y la Tierra: SPICE (NAIF/JPL), efemérides DE440 y marco lunar MOON_ME, cada hora durante 19 años desde el 1 nov 2026.',
  m2='Horizonte: trazado de rayos sobre el terreno LOLA hacia 360 direcciones y hasta 200 km, con curvatura lunar y sin refracción. Terreno en el punto: {terreno}; 80 m alrededor y 120 m a más de 304 km del polo.',
  m3='Sin ajustes ni factores de calibración.', t5m='mapa de 5 m ({m})', t80='mapa de 80 m (no hay 5 m en este punto)', tdesc='según los datos de entrada',
  s7='{n}. Lo que este informe no dice',
  l1='<b>No certifica el sitio.</b> Sirve para comparar sitios y fechas. No incluye temperatura, polvo, pendientes de seguridad ni riesgos de aterrizaje.',
  l2='<b>El cálculo de enlace es de diseño, no de operación.</b> No modela la asignación real de horas de la DSN, la difracción en el borde del terreno ni un modelo de rebote propio del sitio; da los extremos.',
  l3='<b>Un punto no es un sitio.</b> Las tablas son para el punto exacto; la sección de solidez da los rangos al mover ±100 m.',
  l4='<b>La altura del panel o la antena cambia las cifras.</b> Este informe usa {h} m{otras}.', l4o=' y compara {hs} m',
  l5='<b>El Sol cuenta como punto</b> en los porcentajes. Contar su borde da valores algo más altos.',
  l6='No es un producto de la NASA ni está avalado por ella. Usa datos públicos de la NASA.',
  l7='<b>La energía es un balance, no un modelo térmico.</b> No dice si la batería o la electrónica aguantan el frío de la noche (unos −170 °C): la potencia para sobrevivir debe incluir los calentadores del módulo.',
  s8='{n}. Datos entregados',
  d1='El archivo <b>{csv}</b> trae, hora a hora, las dos misiones (prevista y mejor) para todos los sitios: elevación, azimut y margen del Sol y la Tierra sobre el terreno, si son visibles, fracción del disco solar visible, potencia del modelo y, para {sitio}, el complejo DSN, si hay enlace posible y la tasa de cada antena.',
  pie='Solaris Core · Roney Rigg Mora · solariscore.com.co · Datos: NASA SPICE/NAIF (DE440), LOLA/LRO, LROC y PGDA (PDS); enlace: tablas de diseño y reportes de JPL (TDA/IPN) y JPL Horizons. Código abierto (MIT): github.com/rodneymora94965/lunar-site-navigator. Informe preparado con ayuda de IA y verificado con las pruebas del proyecto.',
  csv_head=['mision', 'utc', 'sitio', 'lat', 'lon', 'sol_elev_deg', 'sol_az_deg', 'sol_margen_deg', 'sol_visible', 'disco_visible_pct', 'potencia_w', 'tierra_elev_deg', 'tierra_az_deg', 'tierra_margen_deg', 'tierra_visible', 'dsn_complejo', 'dsn_luna_elev_deg', 'enlace_posible'],
  csv_rate='tasa_bps_{g}dBi_sin_rebote', csv_rate2='tasa_bps_{g}dBi_peor_caso', mis=('prevista', 'mejor'),
  csv_c=['# Lunar Site Navigator - informe de sitio (Solaris Core). Salida del modelo, no mediciones. Sirve para comparar sitios, no para certificarlos.',
         '# Paso 1 h, panel/antena a {h} m. Sol y Tierra visibles = centro sobre el horizonte local. Potencia: panel de 1 m2 al 30 %, que sigue al Sol en azimut.',
         '# Enlace (solo sitio principal): supuestos en la seccion de comunicaciones del PDF. Linea de vista y tasa de diseno; no es la asignacion real de la DSN.']),
}
T['en'] = dict(T['es'], **dict(
  mes=['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
  dec='.', kicker='Solaris Core · Lunar site report', titulo='{sitio}: when is the best time to arrive?',
  meta='{dias}-day surface mission · planned arrival {plan} · panel/antenna at {h} m · issued {hoy}',
  ej='EXAMPLE', corto='Short answer:',
  r_mala='with the planned arrival ({plan}), {sitio} has sunlight {sun}% of the mission and a longest night of {night} days.',
  r_buena='with the planned arrival ({plan}), {sitio} has Sun and Earth at once {both}% of the time and a longest night of {night} days.',
  r_mejor='Arriving on <b>{mejor}</b>, the same site has Sun and Earth at once <b>{both}%</b> of the time, sunlight {sun}% and a longest night of {night} days. It is the best {anio} arrival for a {dias}-day mission at this site.',
  r_igual='The planned date is already the best {anio} arrival for a {dias}-day mission at this site.',
  r_alt='If the date cannot move, the nearby site with the most Sun and Earth on the planned date is {alt} ({both}%); check its ±100 m range in the robustness section before switching sites.',
  k1='Time with Sun and Earth (planned → best)', k2='Time with sunlight', k3='Longest night during the mission', k4='Model mean power, 1 m² panel at 30%',
  s1='1. Arrival calendar for {anio}', s1p='Each point is a {dias}-day mission starting that day at 00:00 UTC. The height is the percentage of time with Sun and Earth both in view.',
  f1lab='% of time with Sun and Earth', f1prev='Planned date', f1mej='Best date', f1ley='Green: {sitio} · grey: nearby sites',
  f1cap='Figure 1. Good windows repeat every lunar month; their height changes with the season.',
  s2='2. Comparison with nearby sites', t1='<b>Table 1.</b> Planned arrival, {plan}, {dias} days.', t2='<b>Table 2.</b> Best arrival for {sitio}, {mejor}, {dias} days.',
  t3='<b>Table 3.</b> Best {anio} arrival for each site, by time with Sun and Earth.',
  enc=['Site', 'Sun %', 'Earth %', 'Both %', 'Longest night (d)', 'Longest without Earth (d)', 'Mean power (W)'],
  enc3=['Site', 'Its best arrival', 'Both %', 'Longest night (d)'],
  capt='Percentages over the {h} hours of the mission. Sun visible: disc centre above the local horizon. Earth visible: centre above the local horizon. Power uses the visible fraction of the disc and a vertical panel tracking the Sun in azimuth.',
  s3='3. Hour by hour during the mission', fila=['Sun', 'Earth', 'Both'], f2a='Planned arrival: {d}', f2b='Best arrival: {d}', xdias='Days since arrival (00:00 UTC)',
  f2cap='Figure 2. State of each hour at {sitio}. Colour: visible; light grey: hidden by terrain or below the horizon.',
  ygrad='Degrees above local horizon', hzlab='terrain horizon',
  f3cap='Figure 3. Best arrival: how many degrees the Sun and Earth are above (or below) the terrain horizon. The Sun reaches at most {smax}° above the terrain: with a small margin, a few metres of difference in terrain or panel height change the result.',
  t4='<b>Table 4.</b> Windows with Sun and Earth at once, best arrival ({mejor}).', enc4=['Starts', 'Ends', 'Hours'],
  t4cap='The longest window lasts {h} hours. Hours are counted in 1 h steps.', t4none='There are no windows with Sun and Earth at once in this mission.',
  sh='Panel or antenna height', th='<b>Table {n}.</b> {sitio} by height, planned and best arrival.',
  ench=['Height', 'Both % (planned)', 'Night (d, planned)', 'Both % (best)', 'Night (d, best)', 'Sun % over 19 years'],
  shcap='Each height uses its own horizon. A few metres of mast can change the light a lot at the south pole.',
  s4='{n}. Direct-to-Earth communications',
  s4p='With Earth above the terrain and at least one DSN 34 m antenna seeing the Moon above {elev}°, a link is possible for <b>{hP} hours</b> on the planned date and <b>{hB} hours</b> on the best date, out of the mission\'s {h}. Some DSN complex sees the Moon {dsn} of {h} hours.',
  t5='<b>Table {n}.</b> Data rate and volume over the mission, X-band, {w} W, {m} dB margin.',
  enc5=['Antenna', 'Ground multipath', 'Rate (planned)', 'GB (planned)', 'Rate (best)', 'GB (best)'],
  ant='{g} dBi antenna', reb0='none', reb1='worst case (−{mp} dB)',
  t5cap='Rate: the highest over the link hours, capped at {tope} Mbps, which depends on the radio. Volume: sum over all link hours, as if the DSN were allocated all that time; in practice the DSN is shared and scheduled.',
  s4dec='<b>What decides the result</b> is usually not power: it is the hours with Earth in view and ground multipath, because from the south pole Earth stays below {emax}° elevation. JPL uses 20 to 25 dB as an X-band worst case below about 12°; there is no validated model for a specific site, so the table gives both extremes.',
  sup='<b>Assumptions:</b> {f} MHz; {w} W output and {perd} dB losses; {ants}; {apunt} dB pointing loss; DSN 34 m with 68.2 dBi and 26.6 K, plus 83 K of lunar limb noise (JPL); (7,1/2) convolutional coding with a 2.81 dB threshold; actual range each hour from the complex seeing the Moon highest. <b>Validation:</b> the calculator reproduces line by line JPL\'s published X-band lander design control table (TDA PR 42-127D, ±0.01 dB), and the Moon position seen from Goldstone matches JPL Horizons (under 0.001° and 2 km).',
  se='{n}. Energy for the night',
  sep='Hour-by-hour energy balance: with sunlight the panel ({area} m2 at {eff}%) charges the battery and the lander draws {pd} W; without sunlight it draws {pn} W to survive. The required battery is the largest accumulated deficit divided by the depth of discharge ({dod}%), and the mass uses {whkg} Wh/kg. The lander is assumed to land with a full battery. Defaults are those of a generic NASA lander; use the real lander values.',
  q_plan='Planned arrival', q_mej='Best arrival', se_plan='<b>Planned arrival:</b> a battery of <b>{kwh} kWh</b> is needed (about {kg} kg); {rec}',
  se_mej='<b>Best arrival:</b> <b>{kwh} kWh</b> (about {kg} kg); {rec}',
  se_cero='<b>{q}:</b> no battery is needed for the night: the Sun is in view for the whole mission.', se_si='by the end of the mission the panel has refilled it.', se_no='by the end of the mission it is {f} kWh short of full (it ends in shadow; the next sunlit period refills it).', se_no2='by the end of the mission it is still {f} kWh short of full: the mission sunlight cannot recover it.',
  se_osc='<b>Warning:</b> on the planned arrival there is sunlight only {sun}% of the time. The mission lives almost entirely on the charge it lands with.',
  se_bat='<b>With the given {b} kWh battery</b> the lander {v} on the planned arrival and {v2} on the best arrival.', se_ok='makes it', se_nok='falls short ({x} kWh missing)',
  te='<b>Table {n}.</b> Battery needed for {dias} days, by site.', ence=['Site', 'Planned: kWh', 'Planned: kg', 'Best: kWh', 'Best: kg'],
  se_ref='<b>References:</b> with this same calculation, a full lunar night (354 h) at 40 W needs 15.7 kWh and about 79 kg at 200 Wh/kg. NASA (Oleson et al. 2022, NTRS 20220018215) estimates about 20 kWh and 100 kg, with margin, for a generic lander. The NASA VIPER rover could endure at most 50 hours of continuous darkness. JAXA SLIM was not designed for the night and still survived three: surviving without design is luck, not a plan.',
  av_lat='<b>Warning:</b> the point is at {lat}° latitude, outside the area where we can compare with NASA maps (85° S to the pole). Its figures are not validated against measurements or other computations.',
  av_alt='<b>Warning:</b> panel or antenna at {h} m. Below 2 m the model is not validated: against Glaser et al. 2018 it gives less light than published at ground level.',
  version='Code: commit {c}',
  s5='{n}. How robust the result is',
  b_rng='<b>Moving the point ±100 m</b>, the sunlight of {sitio} over the 19-year period ranges from {s0} to {s1}%, and Sun with Earth from {b0} to {b1}%.',
  b_val='<b>Against NASA maps:</b> the model gives {m}% sunlight at this site; LROC (2010-2011 images) gives {l}% and PGDA (NASA computation from LOLA, 18.6-year average) gives {p}%.',
  b_noval='<b>Against NASA maps:</b> we have no published direct comparison for this point; the method\'s general validation is in the next line.',
  b_gen='<b>Method validated</b> against NASA maps (LROC and PGDA, correlation 0.985 and 0.965 over 121 cells) and against Barker et al. 2021 at Site 1 (at 5 m, difference from −0.6 to +2.0 points). At the app\'s sites the model tends to give more light than LROC, about 7 points on average. Published studies differ by up to 25 points at the same place.',
  b_eph='<b>Ephemerides:</b> Sun and Earth positions match JPL Horizons on 20 dates at 3 sites, with differences below 0.0001°.',
  s6='{n}. Method',
  m1='Sun and Earth positions: SPICE (NAIF/JPL), DE440 ephemerides and the MOON_ME lunar frame, hourly for 19 years from 1 Nov 2026.',
  m2='Horizon: ray tracing over LOLA terrain in 360 directions out to 200 km, with lunar curvature and no refraction. Terrain at the point: {terreno}; 80 m around it and 120 m beyond 304 km from the pole.',
  m3='No adjustments or calibration factors.', t5m='5 m map ({m})', t80='80 m map (no 5 m coverage at this point)', tdesc='as given in the input data',
  s7='{n}. What this report does not say',
  l1='<b>It does not certify the site.</b> It is for comparing sites and dates. It does not cover temperature, dust, safe slopes or landing hazards.',
  l2='<b>The link calculation is for design, not operations.</b> It does not model actual DSN scheduling, diffraction at the terrain edge or a site-specific multipath model; it gives the extremes.',
  l3='<b>A point is not a site.</b> The tables are for the exact point; the robustness section gives the ranges when moving ±100 m.',
  l4='<b>Panel or antenna height changes the figures.</b> This report uses {h} m{otras}.', l4o=' and compares {hs} m',
  l5='<b>The Sun counts as a point</b> in the percentages. Counting its limb gives somewhat higher values.',
  l6='It is not a NASA product and is not endorsed by NASA. It uses public NASA data.',
  l7='<b>Energy is a balance, not a thermal model.</b> It does not say whether the battery or electronics withstand the night cold (about −170 °C): the survival power must include the lander heaters.',
  s8='{n}. Data delivered',
  d1='The file <b>{csv}</b> holds, hour by hour, both missions (planned and best) for all sites: elevation, azimuth and margin of the Sun and Earth above the terrain, whether they are visible, visible fraction of the solar disc, model power and, for {sitio}, the DSN complex, whether a link is possible and the rate for each antenna.',
  pie='Solaris Core · Roney Rigg Mora · solariscore.com.co · Data: NASA SPICE/NAIF (DE440), LOLA/LRO, LROC and PGDA (PDS); link: JPL design tables and reports (TDA/IPN) and JPL Horizons. Open source (MIT): github.com/rodneymora94965/lunar-site-navigator. Report prepared with AI assistance and checked with the project tests.',
  csv_head=['mission', 'utc', 'site', 'lat', 'lon', 'sun_elev_deg', 'sun_az_deg', 'sun_margin_deg', 'sun_visible', 'disc_visible_pct', 'power_w', 'earth_elev_deg', 'earth_az_deg', 'earth_margin_deg', 'earth_visible', 'dsn_complex', 'dsn_moon_elev_deg', 'link_possible'],
  csv_rate='rate_bps_{g}dBi_no_multipath', csv_rate2='rate_bps_{g}dBi_worst_case', mis=('planned', 'best'),
  csv_c=['# Lunar Site Navigator - site report (Solaris Core). Model output, not measurements. For comparing sites, not certifying them.',
         '# 1 h step, panel/antenna at {h} m. Sun and Earth visible = centre above local horizon. Power: 1 m2 panel at 30%, tracking the Sun in azimuth.',
         '# Link (main site only): assumptions in the communications section of the PDF. Line of sight and design rate; not actual DSN allocation.']))

# ---------------------------------------------------------------- datos
class Datos:
    CAMPOS8 = ('sv', 'tv')
    CAMPOSF = ('SE', 'SA', 'rs', 'TE', 'TA', 'rt', 'f', 'pw')

    def __init__(self, ruta):
        d = json.loads(Path(ruta).read_text(encoding='utf-8'))
        self.T0 = dt.datetime.fromtimestamp(d['T0'] / 1000, UTC)
        self.hobs = float(d.get('hobs', 5.0))
        self.sites = {}
        for sid, s in d['sites'].items():
            q = {k: np.frombuffer(base64.b64decode(s[k]), dtype=np.uint8) for k in self.CAMPOS8}
            q.update({k: np.frombuffer(base64.b64decode(s[k]), dtype='<f4') for k in self.CAMPOSF})
            q['meta'] = {k: s.get(k) for k in ('es', 'en', 'lat', 'lon', 'rng', 'stat', 'terreno', 'area', 'slope')}
            self.sites[str(sid)] = q
        self.N = len(next(iter(self.sites.values()))['sv'])

    def idx(self, d):
        i = int(round((d - self.T0).total_seconds() / 3600))
        if i < 0 or i >= self.N:
            raise ValueError(f'La fecha {d:%Y-%m-%d} está fuera de los datos ({self.T0:%Y-%m-%d} + {self.N} h).')
        return i

    def fecha(self, i):
        return self.T0 + dt.timedelta(hours=i)


def largo_falso(m):
    best = cur = 0
    for v in m:
        cur = 0 if v else cur + 1
        best = max(best, cur)
    return best


def corridas(mask, a):
    out, i, n = [], 0, len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j < n and mask[j]:
                j += 1
            out.append((a + i, a + j)); i = j
        else:
            i += 1
    return out


def ventana(q, a, h):
    sv, tv = q['sv'][a:a + h].astype(bool), q['tv'][a:a + h].astype(bool)
    both = sv & tv
    return dict(sun=100 * sv.mean(), earth=100 * tv.mean(), both=100 * both.mean(), night=largo_falso(sv) / 24,
                noearth=largo_falso(tv) / 24, pm=float(q['pw'][a:a + h].mean()), sv=sv, tv=tv, both_mask=both)


def calendario(D, sid, anio, dias):
    out, d = [], dt.datetime(anio, 1, 1, tzinfo=UTC)
    while d.year == anio:
        try:
            w = ventana(D.sites[sid], D.idx(d), dias * 24)
            if D.idx(d) + dias * 24 <= D.N:
                out.append((d, w['sun'], w['earth'], w['both'], w['night']))
        except ValueError:
            pass
        d += dt.timedelta(days=1)
    if not out:
        raise ValueError(f'No hay datos para el año {anio}.')
    return out


def commit_codigo():
    """Commit corto del repositorio que genera el informe (+ si hay cambios sin guardar); 'desconocido' sin git."""
    import subprocess
    try:
        c = subprocess.run(['git', '-C', str(AQUI.parent), 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True, timeout=10).stdout.strip()
        if not c:
            return 'desconocido'
        sucio = subprocess.run(['git', '-C', str(AQUI.parent), 'status', '--porcelain', '--untracked-files=no'], capture_output=True, text=True, timeout=10).stdout.strip()
        return c + (' + cambios locales' if sucio else '')
    except Exception:
        return 'desconocido'


def avisos_dominio(lat, hobs):
    """Claves de aviso cuando el punto o la altura quedan fuera del dominio validado (docs/VERIFICACION_VALIDACION.md)."""
    out = []
    if lat is not None and float(lat) > -85.0:
        out.append('av_lat')
    if hobs < 2.0:
        out.append('av_alt')
    return out


# ---------------------------------------------------------------- energia para la noche
def energia(q, a, h, p_noche=40.0, p_dia=None, dod=0.9, wh_kg=200.0, area=AREA, eff=EFF):
    """Balance de energia hora a hora (no termico). Con Sol el panel carga y el modulo consume p_dia;
    sin Sol consume p_noche. Supone aterrizaje con bateria llena. Bateria = mayor deficit / profundidad de descarga."""
    p_dia = p_noche if p_dia is None else p_dia
    sol = np.asarray(q['pw'][a:a + h], dtype=float) * area * eff
    sv = np.asarray(q['sv'][a:a + h]).astype(bool)
    neto = np.where(sv, p_dia, p_noche) - sol   # Wh por hora (paso de 1 h); con el centro del Sol oculto el borde visible aun da algo de potencia
    d = dmax = 0.0
    for x in neto:
        d = max(0.0, d + x); dmax = max(dmax, d)
    kwh = dmax / dod / 1000
    return dict(kwh=kwh, kg=kwh * 1000 / wh_kg, falta_kwh=d / 1000, recarga=d <= 0.01 * dmax + 1e-9,
                sun=100 * sv.mean(), h_noche=largo_falso(sv))


# ---------------------------------------------------------------- enlace (solo sitio principal)
def enlace_mision(D, sid, a, h, sup):
    from enlace import enlace, tasa_max
    from dsn import luna_desde, COMPLEJOS
    q = D.sites[sid]
    utc = [D.fecha(i).strftime('%Y-%m-%dT%H:%M') for i in range(a, a + h)]
    E, R = [], []
    for c in COMPLEJOS:
        e, r = luna_desde(c, utc); E.append(e); R.append(r)
    E, R = np.vstack(E), np.vstack(R)
    k = np.argmax(E, axis=0); el = E[k, range(h)]; rg = R[k, range(h)]
    tierra = q['tv'][a:a + h].astype(bool); dsn_ok = el >= sup['elev_min']; ok = tierra & dsn_ok
    tasas = {}
    for g in sup['ganancias']:
        for mp in (0.0, sup['multitrayecto']):
            t = np.zeros(h)
            for j in np.where(ok)[0]:
                r = enlace(p_dbm=10 * math.log10(sup['w'] * 1e3), perd_tx=sup['perd'], g_tx=g, apunt_tx=sup['apunt'], range_km=float(rg[j]),
                           f_mhz=sup['f'], atm=-0.14, g_rx=68.2, apunt_rx=-0.1, pol=-0.1, tsys_k=26.6 + 83.0, multitrayecto=-mp)
                t[j] = min(tasa_max(r['pt_no'], 2.81, sup['margen'], -0.5), sup['tope'])
            tasas[(g, mp)] = t
    nombres = list(COMPLEJOS)
    return dict(ok=ok, h_enlace=int(ok.sum()), h_dsn=int(dsn_ok.sum()), complejo=[nombres[i] for i in k], el_dsn=el, tasas=tasas)


# ---------------------------------------------------------------- informe
def construir(a):
    L = T[a.idioma]
    def num(x, n=0): return f'{x:.{n}f}'.replace('.', L['dec'])
    def lista_y(xs): return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + (' y ' if a.idioma == 'es' else ' and ') + xs[-1]
    def fecha(d, hora=False):
        t = f'{d.day} {L["mes"][d.month - 1]} {d.year}'
        return t + (f', {d:%H:%M} UTC' if hora else '')
    def nombre(sid):
        m = D.sites[sid]['meta']; return m['en'] if a.idioma == 'en' and m.get('en') else m['es']

    DS = [Datos(p) for p in a.datos]
    D = DS[0]
    P = str(a.principal)
    if P not in D.sites:
        raise SystemExit(f'El sitio principal {P!r} no está en {a.datos[0]}. Sitios: {list(D.sites)}')
    otros = [s for s in (a.comparar or [s for s in D.sites if s != P]) if s in D.sites and s != P][:3]
    IDS = [P] + otros
    plan = dt.datetime.strptime(a.llegada, '%Y-%m-%d').replace(tzinfo=UTC)
    anio = a.anio or plan.year
    H = a.dias * 24

    cal = {s: calendario(D, s, anio, a.dias) for s in IDS}
    best = {s: max(cal[s], key=lambda r: r[3]) for s in IDS}
    mejor = best[P][0]
    aP, aB = D.idx(plan), D.idx(mejor)
    W = {s: {'P': ventana(D.sites[s], aP, H), 'B': ventana(D.sites[s], aB, H), 'Bs': ventana(D.sites[s], D.idx(best[s][0]), H)} for s in IDS}
    wP, wB = W[P]['P'], W[P]['B']

    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'Inter', 'font.size': 9, 'axes.edgecolor': '#c5ccd3', 'axes.labelcolor': TXT,
                         'xtick.color': '#52606d', 'ytick.color': '#52606d', 'axes.spines.top': False, 'axes.spines.right': False, 'svg.fonttype': 'none'})
    def svg(fig):
        b = io.StringIO(); fig.savefig(b, format='svg', bbox_inches='tight'); plt.close(fig); s = b.getvalue(); return s[s.find('<svg'):]

    # figura 1
    fig, ax = plt.subplots(figsize=(7.2, 2.7))
    for s in IDS:
        xs, ys = [r[0] for r in cal[s]], [r[3] for r in cal[s]]
        ax.plot(xs, ys, color=AMB if s == P else GRIS, lw=1.8 if s == P else 0.8, alpha=1 if s == P else 0.8, zorder=3 if s == P else 2)
    ax.scatter([plan, mejor], [wP['both'], wB['both']], color=[TXT, AMB], s=22, zorder=4)
    ax.annotate(f'{L["f1prev"]}\n{fecha(plan)}: {num(wP["both"])} %', (plan, wP['both']), xytext=(-8, 26), textcoords='offset points', ha='right', fontsize=8, color=TXT,
                arrowprops=dict(arrowstyle='-', color=TXT, lw=0.6))
    ax.annotate(f'{L["f1mej"]}\n{fecha(mejor)}: {num(wB["both"])} %', (mejor, wB['both']), xytext=(10, -4), textcoords='offset points', ha='left', fontsize=8, color=AMB, fontweight='bold')
    ax.set_ylim(0, 100); ax.set_ylabel(L['f1lab'])
    ax.set_xlim(dt.datetime(anio, 1, 1), dt.datetime(anio, 12, 31))
    ax.set_xticks([dt.datetime(anio, m, 1) for m in range(1, 13)]); ax.set_xticklabels(L['mes'])
    ax.grid(axis='y', color='#e4e7eb', lw=0.6)
    ax.text(1.0, 1.02, L['f1ley'].format(sitio=nombre(P)), transform=ax.transAxes, ha='right', fontsize=8, color='#52606d')
    FIG1 = svg(fig)

    # figura 2
    def bandas(ax, w, titulo):
        h = np.arange(len(w['sv'])) / 24
        for k, (m, c) in enumerate([(w['sv'], SOL), (w['tv'], TIE), (w['both_mask'], AMB)]):
            y = 2 - k
            ax.fill_between(h, y - 0.38, y + 0.38, where=m, color=c, step='post', lw=0)
            ax.fill_between(h, y - 0.38, y + 0.38, where=~m, color='#eef1f4', step='post', lw=0)
        ax.set_yticks([2, 1, 0]); ax.set_yticklabels(L['fila'])
        ax.set_xlim(0, a.dias); ax.spines['left'].set_visible(False); ax.tick_params(axis='y', length=0)
        ax.set_title(titulo, loc='left', fontsize=9, color=TXT, fontweight='bold')
    fig, axs = plt.subplots(2, 1, figsize=(7.2, 2.9), sharex=True)
    bandas(axs[0], wP, L['f2a'].format(d=fecha(plan))); bandas(axs[1], wB, L['f2b'].format(d=fecha(mejor)))
    axs[1].set_xlabel(L['xdias']); fig.tight_layout(h_pad=1.2)
    FIG2 = svg(fig)

    # figura 3
    q = D.sites[P]; sl = slice(aB, aB + H); hh = np.arange(H) / 24
    fig, ax = plt.subplots(figsize=(7.2, 2.4))
    ax.axhline(0, color=TXT, lw=0.8)
    ax.plot(hh, q['rs'][sl], color=SOL, lw=1.4); ax.plot(hh, q['rt'][sl], color=TIE, lw=1.4)
    ax.set_xlim(0, a.dias); ax.set_xlabel(L['xdias']); ax.set_ylabel(L['ygrad']); ax.grid(axis='y', color='#e4e7eb', lw=0.6)
    ax.text(0.2, ax.get_ylim()[1] * 0.92, L['fila'][0], color=SOL, fontweight='bold', fontsize=8.5, va='top')
    ax.text(0.2, float(np.min(q['rt'][sl])) + 0.6, L['fila'][1], color=TIE, fontweight='bold', fontsize=8.5)
    ax.text(a.dias * 0.99, -0.15, L['hzlab'], ha='right', va='top', fontsize=7.5, color='#52606d', bbox=dict(fc='white', ec='none', pad=1))
    FIG3 = svg(fig)
    smax = float(np.max(q['rs'][sl]))

    def tabla(enc, filas):
        h = '<table class="num"><thead><tr>' + ''.join(f'<th>{c}</th>' for c in enc) + '</tr></thead><tbody>'
        return h + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in f) + '</tr>' for f in filas) + '</tbody></table>'
    def fila(s, w):
        return [nombre(s), num(w['sun']), num(w['earth']), num(w['both']), num(w['night'], 1), num(w['noearth'], 1), num(w['pm'] * AREA * EFF)]
    T1 = tabla(L['enc'], [fila(s, W[s]['P']) for s in IDS])
    T2 = tabla(L['enc'], [fila(s, W[s]['B']) for s in IDS])
    T3 = tabla(L['enc3'], [[nombre(s), fecha(best[s][0]), num(best[s][3]), num(W[s]['Bs']['night'], 1)] for s in IDS])
    VB = [(fecha(D.fecha(i), True), fecha(D.fecha(j), True), j - i) for i, j in corridas(wB['both_mask'], aB)]
    T4 = tabla(L['enc4'], [list(v) for v in VB]) if VB else ''
    largo = max(VB, key=lambda v: v[2])[2] if VB else 0
    n_tab = 5

    # alturas
    SEC_H = ''
    if len(DS) > 1:
        filas_h = []
        for Dk in sorted(DS, key=lambda x: x.hobs):
            if P not in Dk.sites:
                raise SystemExit(f'El sitio {P!r} falta en los datos de {Dk.hobs} m.')
            qk = Dk.sites[P]; p_, b_ = ventana(qk, Dk.idx(plan), H), ventana(qk, Dk.idx(mejor), H)
            filas_h.append([f'{num(Dk.hobs, 1 if Dk.hobs % 1 else 0)} m', num(p_['both']), num(p_['night'], 1), num(b_['both']), num(b_['night'], 1), num(100 * qk['sv'].mean())])
        SEC_H = f'<h2 class="brk">{L["sh"]}</h2><p>{L["th"].format(n=n_tab, sitio=nombre(P))}</p>{tabla(L["ench"], filas_h)}<p class="cap">{L["shcap"]}</p>'
        n_tab += 1

    # enlace
    sup = dict(f=8450, w=a.potencia_w, perd=-1.5, apunt=-0.5, ganancias=a.ganancia, elev_min=10.0, margen=3.0, multitrayecto=20.0, tope=a.tope_mbps * 1e6)
    LP, LB = enlace_mision(D, P, aP, H, sup), enlace_mision(D, P, aB, H, sup)
    def tasa(v): return (num(v / 1e6, 1) + ' Mbps') if v >= 1e6 else (num(v / 1e3) + ' kbps')
    def gb(t): x = t.sum() * 3600 / 8 / 1e9; return num(x, 1) if x < 10 else num(x)
    filas5 = []
    for g in sup['ganancias']:
        for mp in (0.0, sup['multitrayecto']):
            tP, tB = LP['tasas'][(g, mp)], LB['tasas'][(g, mp)]
            filas5.append([L['ant'].format(g=num(g, 1)), L['reb0'] if mp == 0 else L['reb1'].format(mp=int(mp)),
                           tasa(tP.max()), gb(tP), tasa(tB.max()), gb(tB)])
    emax = max(float(np.max(q['TE'][aP:aP + H])), float(np.max(q['TE'][aB:aB + H])))
    ants = ', '.join(L['ant'].format(g=num(g, 1)) for g in sup['ganancias'])
    brk = '' if SEC_H else ' class="brk"'  # sin barra invertida en el f-string: funciona desde Python 3.10
    SEC_L = (f'<h2{brk}>{L["s4"].format(n=4)}</h2><p>{L["s4p"].format(elev=num(sup["elev_min"]), hP=LP["h_enlace"], hB=LB["h_enlace"], h=H, dsn=LB["h_dsn"])}</p>'
             f'<p>{L["t5"].format(n=n_tab, w=num(sup["w"]), m=num(sup["margen"]))}</p>{tabla(L["enc5"], filas5)}'
             f'<p class="cap">{L["t5cap"].format(tope=num(a.tope_mbps, 1 if a.tope_mbps % 1 else 0))}</p><p>{L["s4dec"].format(emax=num(math.ceil(emax)))}</p>'
             f'<p class="cap">{L["sup"].format(f=sup["f"], w=num(sup["w"]), perd=num(-sup["perd"], 1), ants=ants, apunt=num(-sup["apunt"], 1))}</p>')

    li = lambda xs: '<ul>' + ''.join(f'<li>{x}</li>' for x in xs) + '</ul>'
    # energia para la noche
    ek = dict(p_noche=a.potencia_noche_w, p_dia=a.potencia_dia_w, dod=a.dod, wh_kg=a.wh_kg)
    E = {s: (energia(D.sites[s], aP, H, **ek), energia(D.sites[s], aB, H, **ek)) for s in IDS}
    eP, eB = E[P]
    def rec(e): return L['se_si'] if e['recarga'] else L['se_no' if e['falta_kwh'] < 0.5 * e['kwh'] * a.dod else 'se_no2'].format(f=num(e['falta_kwh'], 1))
    def lin(e, k, q): return L['se_cero'].format(q=L[q]) if e['kwh'] < 0.05 else L[k].format(kwh=num(e['kwh'], 1), kg=num(e['kg']), rec=rec(e))
    pe = [lin(eP, 'se_plan', 'q_plan'), lin(eB, 'se_mej', 'q_mej')]
    if eP['sun'] < 5:
        pe.append(L['se_osc'].format(sun=num(eP['sun'])))
    if a.bateria_kwh:
        def ver(e): return L['se_ok'] if e['kwh'] <= a.bateria_kwh else L['se_nok'].format(x=num(e['kwh'] - a.bateria_kwh, 1))
        pe.append(L['se_bat'].format(b=num(a.bateria_kwh, 1), v=ver(eP), v2=ver(eB)))
    pdia = a.potencia_noche_w if a.potencia_dia_w is None else a.potencia_dia_w
    TE = tabla(L['ence'], [[nombre(s), num(E[s][0]['kwh'], 1), num(E[s][0]['kg']), num(E[s][1]['kwh'], 1), num(E[s][1]['kg'])] for s in IDS])
    SEC_E = (f'<h2>{L["se"].format(n=5)}</h2><p>{L["sep"].format(area=num(AREA), eff=num(100 * EFF), pd=num(pdia), pn=num(a.potencia_noche_w), dod=num(100 * a.dod), whkg=num(a.wh_kg))}</p>'
             + li(pe) + f'<p>{L["te"].format(n=n_tab + 1, dias=a.dias)}</p>{TE}<p class="cap">{L["se_ref"]}</p>')

    # solidez
    m = q['meta']; r = m.get('rng') or {}
    sol19 = 100 * q['sv'].mean()
    b = []
    if r.get('sun'):
        b.append(L['b_rng'].format(sitio=nombre(P), s0=num(r['sun'][0]), s1=num(r['sun'][1]), b0=num(r['both'][0]), b1=num(r['both'][1])))
    v = VALIDACION_SITIO.get(P)
    b.append(L['b_val'].format(m=num(sol19), l=v['lroc'], p=v['pgda']) if v else L['b_noval'])
    b += [L['b_gen'], L['b_eph']]
    ter = m.get('terreno') or {}
    finos = ter.get('fino_en_el_punto') if isinstance(ter, dict) else None
    terreno = (L['t5m'].format(m=', '.join(finos)) if finos else L['t80']) if isinstance(ter, dict) and 'fino_en_el_punto' in ter else L['tdesc']
    otras = sorted({Dk.hobs for Dk in DS} - {D.hobs})
    l4 = L['l4'].format(h=num(D.hobs, 1 if D.hobs % 1 else 0), otras=L['l4o'].format(hs=lista_y([num(x, 1 if x % 1 else 0) for x in otras])) if otras else '')
    csv_name = Path(a.salida).name + '.csv'

    if wB['both'] - wP['both'] < 0.5:
        resumen2 = L['r_igual'].format(anio=anio, dias=a.dias)
    else:
        resumen2 = L['r_mejor'].format(mejor=fecha(mejor), both=num(wB['both']), sun=num(wB['sun']), night=num(wB['night'], 1), anio=anio, dias=a.dias)
    alt = max(otros, key=lambda s: W[s]['P']['both']) if otros else None
    resumen3 = L['r_alt'].format(alt=nombre(alt), both=num(W[alt]['P']['both'])) if alt and W[alt]['P']['both'] > wP['both'] + 5 else ''
    r1 = (L['r_mala'] if wP['both'] < 30 else L['r_buena']).format(plan=fecha(plan), sitio=nombre(P), sun=num(wP['sun']), both=num(wP['both']), night=num(wP['night'], 1))
    hoy = dt.date.today()
    av = avisos_dominio(q['meta'].get('lat'), D.hobs)
    AV = ''.join('<p>' + L[k].format(lat=num(float(q['meta']['lat']), 2), h=num(D.hobs, 1 if D.hobs % 1 else 0)) + '</p>' for k in av)
    version = commit_codigo()
    hobs_txt = num(D.hobs, 1 if D.hobs % 1 else 0)

    css = open(AQUI / 'informe.css', encoding='utf-8').read()
    html = f'''<!doctype html><html lang="{a.idioma}"><head><meta charset="utf-8"><title>{L["kicker"]} · {nombre(P)}</title><style>{css}</style></head><body>
<div class="kicker">{L["kicker"]}</div><h1>{L["titulo"].format(sitio=nombre(P))}</h1>
<div class="meta">{'<span class="ej">' + L['ej'] + '</span> &nbsp;' if a.ejemplo else ''}{L["meta"].format(dias=a.dias, plan=fecha(plan), h=hobs_txt, hoy=fecha(hoy))}{(' · ' + a.cliente) if a.cliente else ''}</div>
<div class="box"><p><b>{L["corto"]}</b> {r1}</p><p>{resumen2}</p>{'<p>' + resumen3 + '</p>' if resumen3 else ''}{AV}</div>
<div class="kpis">
<div class="kpi"><b>{num(wP['both'])} % → {num(wB['both'])} %</b><span>{L["k1"]}</span></div>
<div class="kpi"><b>{num(wP['sun'])} % → {num(wB['sun'])} %</b><span>{L["k2"]}</span></div>
<div class="kpi"><b>{num(wP['night'], 1)} → {num(wB['night'], 1)} d</b><span>{L["k3"]}</span></div>
<div class="kpi"><b>{num(wP['pm'] * EFF)} → {num(wB['pm'] * EFF)} W</b><span>{L["k4"]}</span></div></div>
<h2>{L["s1"].format(anio=anio)}</h2><p>{L["s1p"].format(dias=a.dias)}</p><figure>{FIG1}</figure><p class="cap">{L["f1cap"]}</p>
<h2 class="brk">{L["s2"]}</h2><p>{L["t1"].format(plan=fecha(plan), dias=a.dias)}</p>{T1}<p>{L["t2"].format(sitio=nombre(P), mejor=fecha(mejor), dias=a.dias)}</p>{T2}
<p>{L["t3"].format(anio=anio)}</p>{T3}<p class="cap">{L["capt"].format(h=H)}</p>
<h2 class="brk">{L["s3"]}</h2><figure>{FIG2}</figure><p class="cap">{L["f2cap"].format(sitio=nombre(P))}</p>
<figure>{FIG3}</figure><p class="cap">{L["f3cap"].format(smax=num(smax, 1))}</p>
<p>{L["t4"].format(mejor=fecha(mejor))}</p>{T4 or '<p>' + L['t4none'] + '</p>'}{'<p class="cap">' + L['t4cap'].format(h=largo) + '</p>' if VB else ''}
{SEC_H}
{SEC_L}
{SEC_E}
<h2>{L["s5"].format(n=6)}</h2>{li(b)}
<h2>{L["s6"].format(n=7)}</h2>{li([L["m1"], L["m2"].format(terreno=terreno), L["m3"]])}
<h2>{L["s7"].format(n=8)}</h2>{li([L["l1"], L["l2"], L["l3"], l4, L["l5"], L["l7"], L["l6"]])}
<h2>{L["s8"].format(n=9)}</h2><p>{L["d1"].format(csv=csv_name, sitio=nombre(P))}</p>
<div class="pie">{L["pie"]} {L["version"].format(c=version)}.</div></body></html>'''

    # CSV
    with open(a.salida + '.csv', 'w', newline='', encoding='utf-8') as fh:
        for c in L['csv_c']:
            fh.write(c.format(h=hobs_txt) + '\n')
        wr = csv.writer(fh)
        cols = list(L['csv_head'])
        for g in sup['ganancias']:
            cols += [L['csv_rate'].format(g=g), L['csv_rate2'].format(g=g)]
        wr.writerow(cols)
        for etq, a0, LK in ((L['mis'][0], aP, LP), (L['mis'][1], aB, LB)):
            for s in IDS:
                qq = D.sites[s]; mm = qq['meta']
                for k, i in enumerate(range(a0, a0 + H)):
                    row = [etq, D.fecha(i).strftime('%Y-%m-%dT%H:%MZ'), s, mm['lat'], mm['lon']] + \
                          [f'{float(qq[c][i]):.3f}' for c in ('SE', 'SA', 'rs')] + [int(qq['sv'][i]), f"{100 * float(qq['f'][i]):.1f}", f"{float(qq['pw'][i]) * AREA * EFF:.2f}"] + \
                          [f'{float(qq[c][i]):.3f}' for c in ('TE', 'TA', 'rt')] + [int(qq['tv'][i])]
                    if s == P:
                        row += [LK['complejo'][k], f"{LK['el_dsn'][k]:.2f}", int(LK['ok'][k])]
                        for g in sup['ganancias']:
                            row += [f"{LK['tasas'][(g, 0.0)][k]:.0f}", f"{LK['tasas'][(g, sup['multitrayecto'])][k]:.0f}"]
                    else:
                        row += [''] * (3 + 2 * len(sup['ganancias']))
                    wr.writerow(row)
    Path(a.salida + '.html').write_text(html, encoding='utf-8')
    resumen = dict(principal=P, plan=str(plan.date()), mejor=str(mejor.date()), P={k: round(float(v), 2) for k, v in wP.items() if np.ndim(v) == 0},
                   B={k: round(float(v), 2) for k, v in wB.items() if np.ndim(v) == 0}, enlace_h=(LP['h_enlace'], LB['h_enlace']), dsn_h=LB['h_dsn'],
                   ventanas=len(VB), ventana_larga_h=largo, alturas=[Dk.hobs for Dk in DS], avisos=av, commit=version,
                   energia={k: {c: (bool(v) if c == 'recarga' else round(float(v), 2)) for c, v in e.items()} for k, e in (('P', eP), ('B', eB))})
    return resumen


def pdf(html, salida):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print('Sin Playwright: se deja solo el HTML.'); return False
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(); pg.goto(Path(html).resolve().as_uri()); pg.wait_for_timeout(400)
        pg.pdf(path=salida, format='A4', print_background=True, prefer_css_page_size=True); b.close()
    return True


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--datos', action='append', required=True, help='JSON de datos hora a hora (repetible: una altura por archivo; el primero es la principal)')
    p.add_argument('--principal', required=True, help='id del sitio principal')
    p.add_argument('--comparar', action='append', help='ids de sitios a comparar (hasta 3; por defecto los demas del JSON)')
    p.add_argument('--llegada', required=True, help='fecha de llegada prevista AAAA-MM-DD (00:00 UTC)')
    p.add_argument('--dias', type=int, default=14)
    p.add_argument('--anio', type=int, help='ano del calendario de llegadas (por defecto el de --llegada)')
    p.add_argument('--idioma', choices=('es', 'en'), default='es')
    p.add_argument('--potencia-w', type=float, default=15.0)
    p.add_argument('--ganancia', type=float, action='append', help='ganancia de antena en dBi (repetible; por defecto 25,5 y 6,9)')
    p.add_argument('--tope-mbps', type=float, default=2.0, help='tasa maxima del radio')
    p.add_argument('--potencia-noche-w', type=float, default=40.0, help='consumo para sobrevivir sin Sol, W (por defecto 40: aterrizador generico de la NASA, Oleson et al. 2022)')
    p.add_argument('--potencia-dia-w', type=float, help='consumo con Sol, W (por defecto igual al de la noche)')
    p.add_argument('--dod', type=float, default=0.9, help='profundidad de descarga de la bateria (0-1)')
    p.add_argument('--wh-kg', type=float, default=200.0, help='energia especifica de la bateria, Wh/kg')
    p.add_argument('--bateria-kwh', type=float, help='bateria del modulo, kWh (opcional: da un veredicto llega / no llega)')
    p.add_argument('--cliente', default='', help='texto opcional en la cabecera (p. ej. nombre del equipo)')
    p.add_argument('--ejemplo', action='store_true', help='marcar como EJEMPLO')
    p.add_argument('--salida', default='informe_sitio')
    p.add_argument('--sin-pdf', action='store_true')
    a = p.parse_args(argv)
    a.ganancia = a.ganancia or [25.5, 6.9]
    r = construir(a)
    if not a.sin_pdf:
        pdf(a.salida + '.html', a.salida + '.pdf')
    print(json.dumps(r, ensure_ascii=False))
    return r


if __name__ == '__main__':
    main()
