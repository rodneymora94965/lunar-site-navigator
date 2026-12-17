# Criterio de aprobación del modelo de temperatura (fijado ANTES de correr el modelo)

Fecha: 15-dic-2026. Decidido por Roney Rigg Mora. Este archivo no se cambia después de ver resultados;
si se cambia algo, se agrega una sección nueva con fecha y motivo.

## Qué se compara
- Modelo: heat1d (Hayne et al. 2017, JGR Planets 122, 2371; github.com/phayne/heat1d, commit 5b73a6c,
  licencia MIT) con la luz hora a hora del Lunar Site Navigator (Sol, horizonte y pendiente de cada punto).
- Referencia: Diviner Polar Resource Product, polo sur (LRO-L-DLRE-5-PRP-V2.0, doi:10.17189/1520650;
  Paige et al. 2010, Science 330, 479): temperatura media anual y máxima anual de la celda (~500 m)
  que contiene cada punto. Valores en diviner_prp_puntos.csv (leídos del archivo de PDS el 15-dic-2026).
- Puntos: 11 con Sol (sitios 14 y 456 y los puntos representativos de las 9 regiones de Artemis).

## Criterio
- Un punto aprueba si |T_media modelo − T_media Diviner| ≤ 15 K Y |T_max modelo − T_max Diviner| ≤ 20 K.
- El modelo aprueba si pasan 8 o más de los 11 puntos.
- El fondo de Shackleton (sombra permanente) se reporta aparte, sin criterio: el modelo no incluye el
  calor que reflejan e irradian las paredes del cráter y se espera que salga más frío (límite conocido).

## Cuidados declarados de antemano
- El PRP también es un ajuste de un modelo térmico a las observaciones de Diviner; no es una medición directa.
  La comparación directa con temperaturas observadas (Polar Cumulative Product, 240 m) será una segunda etapa.
- Los parámetros del regolito de heat1d se ajustaron con Diviner a escala global (Hayne et al. 2017), no en
  estos sitios: es una predicción con parámetros globales, no totalmente independiente.
- Diviner promedia una celda de ~500 m; el Navigator calcula un punto (observador a la altura configurada).

## RESULTADO (15-dic-2026, agregado después de correr; el criterio de arriba no se tocó)
- Configuración: heat1d 0.4.1 (Fourier-matrix, malla b=20, parámetros lunares por defecto de Hayne et al. 2017,
  albedo variable con el ángulo de Keihm 1984), luz hora a hora del 15-sep-2009 al 15-sep-2010 desde el suelo
  (observador a 0 m), pendiente medida con separación de 20 m. Detalle en resultado_prerregistrado_15dic.csv.
- **El modelo NO aprueba: 0 de 11 puntos con Sol pasan.** Sale sistemáticamente más frío que Diviner:
  media entre −9 y −73 K (salvo SP07, +2 K) y máxima entre −25 y −120 K.
- Fondo de Shackleton (aparte): 24 K constante contra 53/88 K de Diviner, como se esperaba sin el calor de las paredes.

## Causas posibles (a revisar como análisis POSTERIOR, declarado como tal; no cambian este resultado)
1. Escala: Diviner PRP da la temperatura de una faceta de ~500 m con su propia pendiente (DEM de Kaguya);
   nosotros usamos un punto con la pendiente a 20 m. Con el Sol a pocos grados, unos grados de pendiente
   cambian la máxima en decenas de kelvin.
2. Albedo a incidencia rasante: la fórmula de heat1d da albedo ~0,7 con el Sol a 86–87° de incidencia
   (la luz absorbida baja a ~27 %); fue ajustada en latitudes bajas y aquí se usa extrapolada.
3. Falta el calor del terreno vecino (luz reflejada e infrarrojo de laderas iluminadas), que el modelo
   de Paige et al. 2010 sí incluye.

## PRUEBA 2 — prerregistrada 15-dic-2026 (antes de correr)
- Mismos 11 puntos (sin Shackleton_fondo), referencia PRP Diviner. Pasa si >=8/11 cumplen media ±15 K y máx ±20 K.
- Cambio 1: albedo Foote et al. 2020 tierras altas A(i)=1.3299e-5 i^2 - 1.0248e-4 i + 0.14382 (i en grados; verificar coeficientes contra el PDF antes de correr).
- Cambio 2: terreno vecino, un rebote: luz dispersada (albedo de faceta x su insolación) + IR (eps*sigma*T^4); factores de vista desde LOLA, radio 10 km, facetas 240 m; T de facetas con el mismo modelo 1D, su pendiente y horizonte.
- Sin cambios: perfil H, b=20, emisividad, año simulado. Si falla se reporta tal cual; no se reajusta contra estos 11 puntos.
- Fuentes: Foote 2020 Icarus 336 113456; Paige 2020 LPSC 3002; A&A 2026 aa61899-26.

## PRUEBA 2 — ENMIENDA DE MÉTODO (16-dic-2026, antes de correr contra Diviner)
- Coeficientes de Foote et al. 2020 verificados en el artículo: Ec. (9), tierras altas (Apolo 16), i en grados, albedo hemisférico (bolométrico). Sus mediciones llegan a 75°; a 85-89° la fórmula también es una extrapolación (cuadrática suave: 0,24 a 87°).
- Implementación: prueba2_terreno.py. Facetas de 240 m hasta 10 km; horizonte de cada faceta en 36 azimuts hasta 150 km; línea de visión punto-faceta con 0,5 m sobre el suelo en ambos extremos y curvatura de la Luna.
- Correr heat1d en miles de facetas no es posible (unos 2 min por corrida). Las facetas vistas se agrupan en 24 grupos por k-medias (pesado por factor de vista; rasgos: media, máximo, horas con Sol y 12 medias mensuales de la luz absorbida). Se corre heat1d una vez por grupo con la luz media del grupo.
- Luz dispersada: se calcula faceta por faceta (sin agrupar). El punto la absorbe con el albedo de Foote a 60° (0,186), fijado como albedo para luz difusa.
- Emisividad 0,95 (la de heat1d) para emitir y absorber infrarrojo.
- Se informa además el punto con solo el albedo nuevo, para separar el efecto de cada cambio. El criterio de aprobación es el de la prueba 2 (albedo + terreno).
- Prueba del código (no contra Diviner): MMA01 con radio de 3 km dio 51 facetas vistas y factor de vista total 0,0006. Se espera que el terreno aporte poco en estos puntos casi planos; el cálculo se corre igual, como se prerregistró.

## PRUEBA 2 — RESULTADO (16-dic-2026)
- NO PASA: 5/11 puntos aprueban (hacían falta 8). Aprueban 14, 456, PCB03, HW02 y MMA01. Fallan MMP06, MMO01, NR107, NR208, dGR203 y SP07. Detalle: resultado_prueba2.csv.
- Mejora respecto de la prueba 1 (0/11): el albedo de Foote explica casi todo el cambio (sube la temperatura media 10-30 K en la mayoría de los puntos).
- El terreno vecino aporta muy poco: factor de vista 0 a 0,008, flujo medio 0 a 0,44 W/m^2, a lo sumo +3,7 K en la media y +0,7 K en la máxima. En estos puntos, casi planos y sobre lomas, no es la causa de las diferencias.
- Siguen muy fríos NR107 y dGR203 (-50 K en la media, -60 a -76 K en la máxima): el modelo les da mucha menos luz que la que indica Diviner. SP07 sale 26 K más caliente en la media.
- Corrida repartida entre la PC (puntos 14 y parte de 456 y PCB03) y el entorno de Claude (el resto), con el mismo código y la misma versión de heat1d (0.4.1).
- No se reajusta nada contra estos 11 puntos. Siguiente sospecha, a prerregistrar antes de probarla: la escala (un punto contra la celda de 500 m de Diviner) y la luz/horizonte en NR107 y dGR203.

## ACLARACIÓN SOBRE LA REFERENCIA DE LAS PRUEBAS 1 Y 2 (17-dic-2026)
- Al releer el PRP triángulo por triángulo se encontró que en 5 puntos (PCB03, MMA01, MMP06, MMO01, NR107) el valor de Diviner usado venía de un triángulo a 335-713 m del punto, cuando había otros a 200-260 m. Detalle: diagnostico_referencia_PRP_16dic.md.
- Los resultados prerregistrados de las pruebas 1 (0/11) y 2 (5/11) NO se cambian: se dejan como se obtuvieron y se agrega esta aclaración. Con el triángulo más cercano la prueba 2 daría 7/11 (análisis posterior, no cuenta como aprobado).
- Además, según la etiqueta del producto (dlre_prp_south.xml), temp_avg es la media anual a 2 cm bajo la superficie y temp_max la máxima en la superficie. En las pruebas 1 y 2 la media del modelo fue de superficie. Se corrige en la prueba 3.

## PRUEBA 3 — prerregistrada el 17-dic-2026 (antes de correr)
- Pregunta: ¿el modelo reproduce a Diviner cuando se comparan áreas del mismo tamaño y la misma magnitud?
- Modelo: heat1d (b = 20), albedo de Foote et al. 2020 (tierras altas), SIN terreno vecino (en la prueba 2 aportó <4 K). Luz con el motor del Navigator, mismo año (desde 2009-09-15).
- Área: 9 subpuntos en una grilla de 3x3 con separación de 300 m (en x, y del mapa) centrada en cada punto (todos a <=424 m). Media del modelo = promedio de los 9 subpuntos de la temperatura media anual a 2 cm de profundidad; máxima del modelo = promedio de las 9 máximas de superficie.
- Referencia: promedio de los triángulos del PRP con centro a <=500 m del punto (diviner_prp_area500m.csv, leído el 17-dic-2026 antes de correr el modelo).
- Criterio sin cambios: un punto aprueba si |dif media| <= 15 K y |dif máx| <= 20 K; la prueba pasa con 8 de 11.
- Si falla se reporta tal cual. NR107 y dGR203 se revisan aparte (luz y horizonte) como diagnóstico, sin cambiar el resultado.

## PRUEBA 3 — RESULTADO (17-dic-2026)
- NO PASA: 5/11 (hacían falta 8). Aprueban 456, PCB03, MMA01, MMO01 y SP07. Fallan 14, HW02, MMP06, NR107, NR208 y dGR203. Detalle: resultado_prueba3.csv.
- El modelo sale más frío en la media en 8 de 11 puntos (de -8 a -40 K); en la máxima la diferencia es menor.
- Dentro de cada área la luz cambia muchísimo entre subpuntos separados 300 m: el porcentaje de horas con Sol va de 0 a 50 % en NR107 y de 7 a 40 % en 14, HW02 y NR208. El modelo usa pendientes medidas cada 20 m sobre el mapa de 5 m; Diviner y el PRP trabajan con facetas de cientos de metros.
- NR107 y dGR203 mejoran al promediar el área (de -52 a -40 K y de -51 a -35 K) pero siguen muy fríos.
- No se reajusta nada contra estos 11 puntos. Pendiente revisar, antes de otra prueba, cómo se construyó el PRP (Paige et al. 2010): si sus temperaturas salen de un modelo térmico alimentado por Diviner y no de la medición directa, la comparación justa es contra el Polar Cumulative Product (medición directa, 240 m).

## NOTA SOBRE LA REFERENCIA PRP (17-dic-2026)
- Según la página oficial del producto (ODE, PDS Geosciences), las temperaturas del PRP "are produced from thermal model fits to Diviner north and south polar observations from the first year of mapping orbit as described in Paige et al. 2010", sobre una malla de 2.880.000 triángulos hecha con el altímetro de Kaguya.
- O sea: el PRP es un MODELO ajustado a Diviner, no la medición directa. Las pruebas 1 a 3 compararon nuestro modelo contra otro modelo, con otro relieve (Kaguya, facetas de unos 350 m, contra LOLA de 5 m en nuestros puntos).
- Los resultados prerregistrados de las pruebas 1 a 3 quedan como están. La validación contra la medición directa necesita el Polar Cumulative Product (PCP, 240 m).

## PRUEBA 4 — prerregistrada el 17-dic-2026 (antes de comparar): contra la MEDICIÓN DIRECTA de Diviner
- Referencia: Polar Cumulative Product, producto diurno por longitud subsolar (Williams et al. 2019): temperatura bolométrica medida, 240 m por píxel, 96 bins de 3,75° de longitud subsolar, separados en "verano" (latitud subsolar < 0) e "invierno" (> 0), compilado de 2009-07 a 2019-02. Archivos pcp_avg_tbol_pols_{sum,win}_slonNN_240.tab.
- Área de referencia: los píxeles de 240 m de una ventana de 3x3 alrededor de cada punto (hasta ±1,5 píxeles = ±360 m), promediados en cada bin.
- Modelo: el mismo de la prueba 3 (heat1d b = 20, albedo de Foote, sin terreno), temperatura de superficie hora a hora en los 9 subpuntos (grilla 3x3, 300 m), año desde 2009-09-15. Cada hora se asigna a su bin por la longitud y el signo de la latitud subsolar; se promedian subpuntos y horas del bin.
- Magnitudes a comparar, por punto, usando solo los bins que tengan dato en Diviner y en el modelo:
  (a) media sobre todos los bins (temperatura media del ciclo diurno, verano e invierno pesados igual);
  (b) máxima: el bin más caliente.
- Criterio sin cambios: un punto aprueba si |dif media| <= 15 K y |dif máx| <= 20 K; la prueba pasa con 8 de 11.
- Diferencias declaradas: Diviner promedia casi 10 años y nuestro modelo un año; Diviner mide la temperatura de brillo del píxel (mezcla de pendientes) y el modelo promedia 9 subpuntos.
- Si falla se reporta tal cual.

## PRUEBA 4 — RESULTADO (17-dic-2026): contra la medición directa (PCP)
- NO PASA: 3/11 (aprueban PCB03, NR208 y MMA01). Detalle: resultado_prueba4.csv.
- Lo que sí coincide: la forma del ciclo diurno (correlación 0,76 a 0,99; 0,9 o más en 10 de 11 puntos) y la temperatura media (dentro de ±15 K en 6 de 11; corregido 18-dic, antes decía 7 por error).
- Lo que falla: el modelo se queda corto en la máxima, de 20 a 83 K en 8 de 11 puntos.
- ANÁLISIS POSTERIOR (no cuenta como aprobado): Diviner mide temperatura BOLOMÉTRICA, que promedia la radiación (T^4) de todo lo que hay dentro del píxel; las partes soleadas pesan mucho más. Si el modelo se promedia igual (T^4 de los 9 subpuntos, después la raíz cuarta), la media coincide en los 11 puntos (de -7 a +9 K) y aprobarían 5/11. La máxima sigue corta 20-33 K en 6 puntos.
- Interpretación (a prerregistrar antes de probarla): falta la rugosidad por debajo de la escala del modelo. Dentro de un píxel de 240 m hay laderitas que miran al Sol y se calientan mucho más que el promedio; Paige et al. 2010 lo modelan con un parámetro de rugosidad. Una prueba 5 tendría que fijar antes cómo se promedia (bolométrico) y un modelo de rugosidad tomado de la literatura, sin ajustarlo a estos puntos.

## ANÁLISIS POSTERIOR BOLOMÉTRICO (17-dic-2026) — NO es una prueba prerregistrada
- Mismos datos de la prueba 4, sin correr nada nuevo; solo cambia cómo se promedia el modelo: T^4 de los 9 subpuntos y de las horas de cada bin, después raíz cuarta (así define Diviner la temperatura bolométrica). Detalle: analisis_posterior_bolometrico.csv.
- Temperatura media: coincide en los 11 puntos; diferencia de -7,3 a +8,5 K, promedio +2,7 K, error cuadrático medio 5,1 K.
- Máxima: corta de 18 a 33 K en 7 puntos; bien (±6 K) en PCB03, MMA01, MMP06 y NR208.
- Ciclo diurno: error cuadrático medio por bin de 8 a 23 K (37 K en el punto 14, junto al polo); correlación 0,76 a 0,99.
- Con el criterio de siempre cumplirían 5/11. Como se decidió después de ver los datos, no cuenta como aprobado; sirve para declarar el margen de la temperatura media (~±10 K) en la capa del Navigator y como hallazgo para la nota.
