# Model card · Zonas con terremotos (`sismico`)

> Generado por `python -m cpd.modelos` el 13/12/2026. No editar a mano: se sobrescribe al volver a ejecutar.

## En una frase

Dice qué zonas de unos 25 km tendrán algún terremoto de magnitud 3 o más en 12 meses, con un **8,0 % menos de error** que la
mejor regla sencilla (p = 0,001) y mejor en **7 de las 7 ventanas** examinadas.

![Examen y calibración](../../docs/figuras/modelos/sismico_examen.png)

## Por qué ahora sí

La versión anterior, retirada el 12/12/2026, aprendía de 52 provincias al año y acertaba poco más que la historia de cada
una. Esta usa la posición de cada terremoto: 2.403 celdas de 0,25° y 21.627 ejemplos. Sirve para **elegir la zona dentro de la
provincia**; para la provincia entera, la historia ya bastaba.

## Datos

- 46.039 terremotos del EMSC (2015-01-01 a 2026-11-13), de ellos 5.519 de magnitud 3 o más. El 44 % de estos
  son de la erupción de La Palma (septiembre-diciembre de 2021).
- Aprende de la península ibérica, el norte de África y Canarias; se examina solo en las **967 zonas con suelo español**.
- El tiempo se corta en ventanas de 12 meses que acaban el último día con datos. Cada ventana solo mira las anteriores.

## Candidatos

| Modelo | Log-loss ×1000 (validación / prueba) | ROC-AUC | Zonas con terremoto entre las 100 primeras |
|---|---|---|---|
| Combinación de los 3 mejores **(elegido)** | 125,7 / 135,0 | 0,840 / 0,830 | 53 / 50 % |
| Gradient boosting (ML) | 126,9 / 135,0 | 0,835 / 0,824 | 51 / 50 % |
| Regresión logística (ML) | 127,2 / 137,2 | 0,846 / 0,819 | 53 / 42 % |
| Random forest (ML) | 127,3 / 136,8 | 0,828 / 0,818 | 50 / 47 % |
| Terremotos pasados a 30 km | 136,7 / 152,4 | 0,830 / 0,809 | 45 / 42 % |
| Frecuencia histórica de la zona | 137,7 / 148,0 | 0,747 / 0,721 | 50 / 45 % |
| Igual que el último año | 150,7 / 163,5 | 0,572 / 0,532 | 43 / 50 % |

**Log-loss:** error de una probabilidad; castiga más estar muy seguro y fallar. **ROC-AUC:** si se toma una zona que tembló y otra que
no, con qué frecuencia el modelo pone más alta la primera (0,83 en la prueba). No se da un % de acierto: en 12 meses solo
tiembla el 4 % de las zonas, y decir siempre «no» acertaría un 96 % sin servir de nada.

## Ventana a ventana

| 12 meses | Zonas con terremoto | AUC del modelo | AUC de la regla | Menos error |
|---|---|---|---|---|
| 2019-11-16 a 2020-11-14 | 39 | 0,862 | 0,866 | 7,3 % |
| 2020-11-15 a 2021-11-14 | 41 | 0,824 | 0,820 | 5,7 % |
| 2021-11-15 a 2022-11-14 | 45 | 0,808 | 0,803 | 2,2 % |
| 2022-11-15 a 2023-11-14 | 35 | 0,837 | 0,824 | 11,6 % |
| 2023-11-15 a 2024-11-13 | 31 | 0,843 | 0,820 | 11,8 % |
| 2024-11-14 a 2025-11-13 | 17 | 0,868 | 0,848 | 12,3 % |
| 2025-11-14 a 2026-11-13 (prueba) | 38 | 0,830 | 0,809 | 11,4 % |

La regla es «terremotos pasados a 30 km». En el orden de las zonas las dos se parecen; donde más gana el modelo es en **dar una probabilidad más ajustada**.

## ¿Se puede creer la probabilidad?

| Probabilidad que dio | Zonas | Media prevista | Tuvieron alguno |
|---|---|---|---|
| 0-2 % | 3.134 | 1,0 % | 0,5 % |
| 2-5 % | 1.967 | 3,1 % | 2,5 % |
| 5-10 % | 828 | 7,0 % | 5,2 % |
| 10-20 % | 524 | 13,7 % | 10,7 % |
| 20-40 % | 241 | 28,0 % | 21,2 % |
| 40-100 % | 75 | 49,2 % | 40,0 % |

El orden es bueno, pero el modelo exagera un poco en todos los grupos: conviene leer la probabilidad como un máximo.

## Qué mira

| Grupo de variables | Empeora al barajarlo |
|---|---|
| Terremotos alrededor | 32,8 % |
| Terremotos fuertes cercanos | 1,1 % |
| Posición en el mapa | 0,4 % |
| Historia de la propia zona | -0,1 % |

Lo que pesa son los terremotos de alrededor. La historia de la propia zona no añade nada más, porque la densidad a 15 km ya la contiene.

## Los próximos 12 meses (2026-11-14 a 2027-11-13)

Zona tranquila: menos de un 5 % de probabilidad (supuesto). Las 15 provincias con más probabilidad:

| Provincia | Probabilidad de alguno | Superficie en zona tranquila | Norma NCSE-02 (g) |
|---|---|---|---|
| Granada | 99 % | 10 % | 0,25 |
| Málaga | 98 % | 0 % | 0,21 |
| Murcia | 97 % | 15 % | 0,16 |
| Almería | 93 % | 0 % | 0,14 |
| Cádiz | 90 % | 3 % | 0,08 |
| Sevilla | 83 % | 66 % | 0,08 |
| Jaén | 81 % | 54 % | 0,12 |
| Lugo | 72 % | 54 % | 0,04 |
| Navarra | 66 % | 55 % | 0,07 |
| Alicante/Alacant | 64 % | 23 % | 0,16 |
| Lleida | 62 % | 64 % | 0,07 |
| León | 60 % | 83 % | 0,04 |
| Valencia/València | 57 % | 75 % | 0,07 |
| Albacete | 57 % | 84 % | 0,07 |
| Córdoba | 55 % | 70 % | 0,10 |

Comparada con la norma oficial, la probabilidad por provincia ordena parecido (Spearman 0,58) sin haberla visto.

## Limitaciones

- **No predice terremotos**: ni el día, ni la fuerza. Dice dónde son más frecuentes los pequeños.
- Un terremoto de magnitud 3 se nota, pero no daña un edificio. El peligro para la obra lo mide la norma NCSE-02, que es la que usa el mapa.
- Las zonas vecinas se parecen y no son casos independientes: por eso el contraste compara ventanas completas, no zonas.
- Desde 2015 solo hay 22 de magnitud 5 o más en toda la zona estudiada: no se puede aprender ni comprobar nada sobre ellos.
- La probabilidad de una provincia cuenta los epicentros dentro de su territorio. En Ceuta y Melilla sale muy baja porque son
  muy pequeñas, no porque no noten los terremotos de alrededor.

## Uso previsto y uso no previsto

Previsto: comparar zonas dentro de una provincia antes de pedir un estudio del terreno. **No previsto:** calcular la
estructura del edificio ni cambiar la clase de una provincia.

## Reproducción

`.\.venv\Scripts\python.exe -m cpd.modelos --solo sismico` (semilla 42; menos de un minuto). Código: `src/cpd/modelos/sismico.py`. La tabla
`terremotos` sale de `python -m cpd.fuentes.actualizar --historia`. Salidas: `data/curated/modelos/sismico.json`, `metricas_sismico.csv`,
`sismico_celdas.csv` y `sismico_provincia.csv`.
