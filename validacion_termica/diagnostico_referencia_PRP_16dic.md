# Diagnóstico de la referencia Diviner PRP (16-dic-2026, después de la prueba 2)

Lectura por rangos de dlre_prp_south.tab (registros de 210 bytes; cada registro es un triángulo de la malla,
con latitud/longitud de su centro). Para cada punto se leyeron los triángulos de alrededor y se midió la
distancia de cada centro al punto (estereográfica polar, R = 1737,4 km).

| punto | celda usada (m al punto) | triángulo más cercano (m) | Tavg/Tmax más cercano | Tavg dentro de 500 m (mín/media/máx) | Tmax dentro de 500 m | Tavg dentro de 1 km | Tmax dentro de 1 km |
|---|---|---|---|---|---|---|---|
| 14 | 62 | 62 | 130,1 / 249,7 | 100 / 123 / 147 | 203 / 244 / 290 | 84 / 128 / 152 | 203 / 258 / 299 |
| 456 | 183 | 131 | 90,5 / 193,5 | 91 / 95 / 97 | 194 / 204 / 208 | 71 / 92 / 101 | 176 / 205 / 228 |
| PCB03 | 713 | 213 | 137,3 / 233,9 | 135 / 142 / 150 | 230 / 240 / 253 | 135 / 149 / 164 | 230 / 251 / 274 |
| HW02 | 107 | 109 | 118,6 / 226,1 | 111 / 122 / 128 | 206 / 231 / 249 | 97 / 119 / 130 | 185 / 229 / 261 |
| MMA01 | 335 | 206 | 136,2 / 241,6 | 136 / 142 / 148 | 239 / 248 / 256 | 136 / 150 / 174 | 239 / 258 / 293 |
| MMP06 | 489 | 226 | 87,6 / 204,6 | 87 / 95 / 102 | 205 / 214 / 223 | 67 / 100 / 129 | 192 / 221 / 252 |
| MMO01 | 492 | 261 | 104,8 / 185,8 | 100 / 106 / 119 | 179 / 195 / 207 | 81 / 110 / 140 | 166 / 204 / 242 |
| NR107 | 460 | 239 | 130,9 / 223,0 | 130 / 132 / 134 | 222 / 224 / 228 | 128 / 136 / 148 | 219 / 232 / 251 |
| NR208 | 305 | 170 | 136,8 / 241,2 | 129 / 135 / 143 | 229 / 239 / 251 | 114 / 132 / 144 | 210 / 235 / 252 |
| dGR203 | 195 | 195 | 141,7 / 245,7 | 131 / 141 / 157 | 226 / 244 / 272 | 107 / 138 / 166 | 196 / 244 / 283 |
| SP07 | 193 | 47 | 92,3 / 180,7 | 92 / 103 / 124 | 181 / 211 / 240 | 92 / 112 / 131 | 181 / 229 / 257 |

## Lo que muestra
1. ERROR EN LA REFERENCIA DE LAS PRUEBAS 1 Y 2: en 5 puntos (PCB03, MMA01, MMP06, MMO01, NR107) la celda usada estaba a 335-713 m del punto, cuando hay centros de triángulo a 200-260 m. En PCB03 la diferencia es grande (117,7 usado contra 135-150 alrededor).
2. Diviner cambia mucho en distancias cortas: dentro de 1 km la temperatura media varía 20-70 K y la máxima 30-100 K. Un umbral de ±15/±20 K comparando un punto contra un triángulo es muy sensible a errores de posición de pocos cientos de metros.

## Reanálisis (POSTERIOR, no cambia el resultado prerregistrado de la prueba 2)
Con el triángulo más cercano como referencia, la prueba 2 daría 7/11 (aprobarían además MMP06 y MMO01; PCB03 seguiría aprobando). Seguiría sin pasar (hacen falta 8). NR107 (-52 K), dGR203 (-51 K), SP07 (+28 K) y NR208 (-26 K) siguen fallando. Se declara como análisis posterior.
