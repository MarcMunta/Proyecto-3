# Model card · Precio de la luz (`precio_luz`)

> Generado por `python -m cpd.modelos` el 13/12/2026. No editar a mano: se sobrescribe al volver a ejecutar.

## En una frase

**El mismo método, con los mismos datos, acierta mucho para mañana y no sirve a un año.** Para mañana acierta un
**86,6 %** en validación y un **88,4 %** en la prueba (la mejor regla: 82,2 y 81,1 %). A un año, un
30,4 % y un 45,0 %, y no gana a una media reciente (p = 0,416).

![Acierto por plazo y últimos 90 días](../../docs/figuras/modelos/precio_luz_plazos.png)

## Hasta dónde llega

Cifras en validación / prueba. El modelo gana a la mejor regla hasta **7 días vista**, justo hasta donde llega la previsión del tiempo.

| Días vista | Modelo | Acierto | Mejor regla sin entrenar | Sin el tiempo de ese día | Con el tiempo mal previsto | p-valor | ¿Gana a la regla? |
|---|---|---|---|---|---|---|---|
| 1 | Ridge (ML) | 86,6 / 88,4 % | Repetir el precio de hoy: 82,2 / 81,1 % | 82,3 / 82,4 % | 85,5 / 86,5 % | < 0,001 | sí |
| 2 | Combinación de los 3 mejores | 84,1 / 85,4 % | Media de los últimos 7 días: 75,7 / 73,5 % | 77,9 / 75,4 % | 82,6 / 82,5 % | < 0,001 | sí |
| 3 | Combinación de los 3 mejores | 82,4 / 84,3 % | Media de los últimos 7 días: 74,4 / 72,2 % | 75,8 / 72,9 % | 80,7 / 81,3 % | < 0,001 | sí |
| 4 | Combinación de los 3 mejores | 81,0 / 83,6 % | Media de los últimos 7 días: 73,5 / 71,2 % | 74,1 / 71,7 % | 79,1 / 80,9 % | < 0,001 | sí |
| 5 | Gradient boosting (ML) | 79,8 / 81,2 % | Media de los últimos 7 días: 72,7 / 70,4 % | 72,2 / 71,6 % | 78,3 / 78,3 % | < 0,001 | sí |
| 6 | Gradient boosting (ML) | 79,2 / 80,2 % | Media de los últimos 7 días: 72,1 / 69,9 % | 71,9 / 68,8 % | 77,7 / 77,1 % | < 0,001 | sí |
| 7 | Gradient boosting (ML) | 78,1 / 79,8 % | Media de los últimos 7 días: 71,6 / 69,6 % | 71,7 / 70,0 % | 76,7 / 78,0 % | < 0,001 | sí |
| 14 | Combinación de los 3 mejores | 67,2 / 68,4 % | Media de los últimos 28 días: 69,4 / 66,2 % | — | — | 0,873 | no |
| 30 | Ridge (ML) | 66,2 / 61,4 % | Media de los últimos 28 días: 64,9 / 62,8 % | — | — | 0,230 | no |
| 90 | Extra trees (ML) | 53,4 / 59,9 % | Media de los últimos 28 días: 57,6 / 43,8 % | — | — | 0,853 | no |
| 180 | Combinación de los 3 mejores | 23,9 / 44,0 % | Media de los últimos 28 días: 45,3 / 37,6 % | — | — | 0,975 | no |
| 365 | Gradient boosting (ML) | 30,4 / 45,0 % | Media de los últimos 28 días: 29,3 / 39,9 % | — | — | 0,416 | no |

## Por qué funciona para mañana

- **El tiempo.** Con viento y sol hay mucha electricidad barata. Sin el tiempo del día previsto, el acierto baja de 86,6 a
  82,3 % en validación y de 88,4 a 82,4 % en la prueba: casi lo mismo que repetir el precio de hoy.
- **El calendario.** Los fines de semana y festivos se consume menos y la luz baja.
- **El gas no añade nada para mañana.** Sin él, el acierto es 86,7 / 88,2 %: el precio de hoy ya lo lleva dentro.

## Por qué falla a un año

Para saber el precio de un día hay que saber el tiempo de ese día y el precio del gas. El tiempo no se conoce con un año de
antelación, y **el gas tampoco se deja prever**: se probó con su propia historia, la temperatura y la época del año.

| Días vista | Modelo | Mejor regla | ¿Gana a la regla? |
|---|---|---|---|
| 1 | 96,4 / 98,0 % | 96,5 / 98,1 % | no |
| 7 | 85,4 / 92,2 % | 87,4 / 91,9 % | no |
| 30 | 73,7 / 84,9 % | 74,8 / 83,5 % | no |
| 90 | 59,8 / 77,7 % | 67,5 / 71,0 % | no |
| 365 | 33,5 / 56,0 % | 30,5 / 54,9 % | no |

El gas enseña otra cosa: para mañana acierta más de un 96 % y aun así **no vale nada**, porque repetir el precio de hoy
acierta lo mismo. Un porcentaje alto solo significa algo al lado de su referencia.

## Para qué le sirve a un CPD

Cada domingo se prevén los 7 días siguientes y el trabajo que puede esperar pasa de los 2 días más caros a los 2 más
baratos. Ahorro por cada MWh movido, calculado con los precios reales (201 semanas de validación y 51 de prueba):

| Cómo se eligen los días | Validación (€/MWh movido) | Prueba (€/MWh movido) | Parte del máximo |
|---|---|---|---|
| Con los precios ya sabidos (el máximo posible) | 45,5 | 43,1 | 100 / 100 % |
| **Modelo** | 31,3 | 35,4 | 69 / 82 % |
| Modelo con el tiempo mal previsto | 28,7 | 33,7 | 63 / 78 % |
| Regla: de miércoles y jueves a sábado y domingo | 19,2 | 18,5 | 42 / 43 % |
| Modelo sin el tiempo de cada día | 17,5 | 20,1 | 38 / 47 % |
| Regla: el orden de la semana pasada | 8,5 | 1,7 | 19 / 4 % |

El modelo gana a la regla del fin de semana con p < 0,001 (t pareada por semana). **Ejemplo:** si el CPD de referencia
(1.248 MWh al día) pudiera mover un 10 % de su consumo, ahorraría unos **407 mil € al año**
(372 mil con el tiempo mal previsto). El 10 % es un **supuesto a calibrar**: vale para copias o entrenamiento de IA,
no para un CPD que alquila espacio, donde la carga la deciden los clientes. Este ahorro **no está en el VAN del mapa**.

## Datos y candidatos

4.336 días de precio (2015-01-01 a 2026-11-14) y 83 variables: precio reciente (REData/OMIE), gas (MIBGAS), viento, sol,
temperatura y lluvia de la península (NASA POWER, ponderados por dónde hay eólica, solar y gente), parte solar, eólica e
hidráulica de la generación y calendario. El modelo aprende **cuánto se separa el precio de su media reciente**.

| Candidato | Mañana (validación) | Mañana (prueba) | A 1 año (validación) | A 1 año (prueba) |
|---|---|---|---|---|
| Ridge (ML) | 86,6 % | 88,4 % | -97,9 % | -0,7 % |
| Combinación de los 3 mejores | 86,3 % | 87,3 % | -16,6 % | 30,7 % |
| Extra trees (ML) | 84,9 % | 85,7 % | -1,6 % | 42,4 % |
| Gradient boosting (ML) | 84,9 % | 86,2 % | 30,4 % | 45,0 % |
| Repetir el precio de hoy | 82,2 % | 81,1 % | 27,2 % | 38,4 % |
| Media de los últimos 7 días | 77,7 % | 75,7 % | 28,8 % | 40,6 % |
| Media de los últimos 28 días | 74,2 % | 71,4 % | 29,3 % | 39,9 % |
| Mismo día de la semana pasada | 71,0 % | 68,5 % | 27,2 % | 37,2 % |

Se elige el mejor de la validación (2022-01-01 a 2025-11-14), reentrenando cada trimestre solo con el pasado. La prueba (2025-11-15 a
2026-11-14) no se usa para elegir.

## Limitaciones

- **El tiempo es el que hizo de verdad, no el previsto.** No guardamos las previsiones meteorológicas pasadas. Por eso se
  repite el examen con un tiempo equivocado a propósito (la mitad de lo que se falla suponiendo que hará el mismo tiempo
  que hoy): el acierto para mañana queda en 85,5 / 86,5 %.
- El mercado publica el precio de mañana hoy sobre las 13 h. La utilidad está en los días siguientes, que no publica nadie.
- Usa el precio medio del día, no el de cada hora. Con precios por horas se podría mover carga dentro del día.
- Es el precio del mercado, sin peajes, impuestos ni el contrato de cada empresa.

## Uso previsto y uso no previsto

Previsto: elegir qué días hacer el trabajo que puede esperar. **No previsto:** estimar el VAN o la factura de los próximos
años. El mapa sigue usando el precio real de los últimos 12 meses.

## Reproducción

`.\.venv\Scripts\python.exe -m cpd.modelos --solo precio_luz` (semilla 42; unos 6 minutos). Código: `src/cpd/modelos/precio_luz.py`.
Salidas: `data/curated/modelos/precio_luz.json`, `metricas_precio_luz.csv`, `previsiones_precio_luz.csv` y `ahorro_precio_luz.csv`.
