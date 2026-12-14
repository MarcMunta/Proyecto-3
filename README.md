# Proyecto 3 – Sistema de Predicción de Viabilidad para la Instalación de un CPD

Prototipo inicial de un sistema de apoyo a la decisión para elegir municipios españoles donde instalar un
**CPD (centro de procesamiento de datos / data center)**. Dados los parámetros del CPD y los datos de cada
municipio, el sistema:

- Aplica **filtros eliminatorios** y devuelve un estado: `Viable`, `Viable con condiciones` o `No viable`.
- Calcula un **score global 0-100** y sub-scores por bloque, con la lista de **motivos** que explican el resultado.
- **Simula** energía, agua, OPEX, CO2, impacto local, latencia, VAN, ROI y payback.
- **Prevé a 1 año** la demanda eléctrica, la generación renovable, la temperatura y las reservas de agua, y plantea
  **escenarios de demanda a 10 años** con la red ya concedida a grandes consumos.
- Permite **escenarios** (precio de la electricidad, sequía, tipo de refrigeración) y compara los rankings.

Proyecto del máster *FP IA y Big Data* (Stucom). Entrega: 15/12/2026.

**Web:** <https://marcmunta.github.io/Proyecto-3/> · **Manuales:** [`Manual/`](Manual/README.md)
([instalación y despliegue](Manual/1_Manual_de_instalacion_y_despliegue.md), [uso](Manual/2_Manual_de_uso.md) y
[guía rápida](Manual/3_Guia_rapida.md)).

> **AVISO – hay dos aplicaciones y solo una usa datos reales.** El **mapa web** (`frontend/`) usa datos reales de 22
> fuentes. El **simulador de Streamlit** (`app/`) usa `data/demo/municipios_demo.csv`, cuyos indicadores son
> **inventados aunque plausibles** (los nombres de municipio, códigos INE y coordenadas sí son reales). Cada fila lleva
> `origen_datos = "DEMO sintético"`.

## Metodología del equipo

El método de trabajo, las reglas de datos y de Git, la checklist de entrega y el estado del proyecto están en
[`docs/metodologia/`](docs/metodologia/00_Indice.md). Es un vault de Obsidian: abre esa carpeta como vault o léela
directamente en GitHub. Empieza por [`00_Indice.md`](docs/metodologia/00_Indice.md) y revisa el estado en
[`07_Estado_actual.md`](docs/metodologia/07_Estado_actual.md).

## Estructura

```
p3-cpd/
  README.md
  Manual/                   # manual de instalación y despliegue, manual de uso, guía rápida, diagramas y capturas
  requirements.txt          # versiones fijadas (pip freeze del entorno)
  pyproject.toml            # instalación editable del paquete src/cpd
  .env.example              # AEMET_API_KEY, ESIOS_TOKEN (no usados aún)
  config/settings.yaml      # pesos, umbrales, precios y parámetros por defecto
  data/
    demo/municipios_demo.csv  # 28 municipios, datos SINTÉTICOS (usados por el simulador)
    raw/                      # capa raw del Data Lake (ignorada por git, salvo el registro)
      _registro_descargas.csv #   fuente, URL, fecha y tamaño de cada descarga (sí está en git)
      municipios/ demografia/ energia/ agua/   # datos oficiales reales (ver docs/datos)
    clean/                    # CSV limpios (ignorado por git)
    curated/                  # tablas limpias y unidas, y salidas de los modelos (ignorado por git)
  docs/datos/
    README.md                 # informe de origen de datos (borrador)
    manifiesto_raw_2026-11-09.csv  # SHA-256 de cada fichero raw
  src/ingesta/              # fase de ingesta: 01_municipios, 02_demografia, 03_energia, 04_agua (+ utils)
  src/cpd/
    config.py               # carga de settings.yaml y rutas
    simulator.py            # CPDParams y fórmulas (energía, agua, OPEX, CO2, latencia, VAN...)
    scoring.py              # filtros, sub-scores, score global, ranking, escenarios
    forecast.py             # previsión mensual baseline (tendencia + estacionalidad)
    etl/ree.py              # extractor REData (demanda mensual nacional)
  app/streamlit_app.py      # simulador y dashboard (6 pestañas)
  tests/                    # pytest: simulador, scoring, previsión, ingesta
  scripts/run_app.ps1       # activa el venv y lanza Streamlit
  scripts/descargar_datos_raw.ps1  # baja los datos raw de la Release de GitHub
  scripts/abrir_datos.ps1   # abre la base DuckDB en el navegador
  scripts/publicar_web.ps1  # prepara, sube y comprueba la web pública (rama gh-pages)
```

## Instalación (Windows, PowerShell)

El [manual de instalación](Manual/1_Manual_de_instalacion_y_despliegue.md) lo explica paso a paso, con lo que se tiene
que ver en cada uno y los errores frecuentes. En resumen, con Git, Node 24 y Python 3.13:

```powershell
git clone https://github.com/MarcMunta/Proyecto-3.git C:\p3-cpd
cd C:\p3-cpd
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -e .
```

Copia `.env.example` a `.env` solo si vas a usar las APIs de AEMET o ESIOS (todavía no integradas).

## Simulador (Streamlit, datos de demostración)

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_app.ps1
```

o directamente: `.\.venv\Scripts\streamlit.exe run app\streamlit_app.py`. Se abre en http://localhost:8501.

Pestañas: **Ranking**, **Mapa**, **Ficha municipio**, **Económico**, **Demanda eléctrica** y **Escenarios**.
La barra lateral permite cambiar los parámetros del CPD y los pesos del score global.

## Mapa interactivo (frontend)

Mapa de España por provincias con zoom a sus municipios, ficha de viabilidad y rentabilidad, y precio de la luz,
demanda y tiempo en directo. Está en [`frontend/`](frontend/README.md) (Vite + React + TypeScript + MapLibre):

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Para verlo con los datos publicados hace falta un paso más, el 2 de la
[parte 3 del manual](Manual/1_Manual_de_instalacion_y_despliegue.md#3-la-web-en-tu-equipo); sin él se abre con una copia
de respaldo y lo avisa. Las fuentes están en [frontend/README.md](frontend/README.md).

## Análisis exploratorio y modelos de predicción

```powershell
.\.venv\Scripts\python.exe -m cpd.modelos            # EDA, modelos, métricas e informes (≈20 min)
.\.venv\Scripts\python.exe -m cpd.modelos --sin-eda  # solo modelos
```

Necesita `data/curated/panel_provincia_mes` (ver [Datos por API](#datos-por-api)). Entrena y evalúa **8 modelos**: la
previsión a 1 año de la demanda eléctrica por comunidad, de la generación renovable por comunidad, de la temperatura por
provincia y de las reservas de agua por cuenca; la operación del CPD (PUE según el clima); los CPD nuevos por municipio,
que se examina con CPD reales; el precio de la luz de los próximos 7 días y las zonas con terremotos. El precio de la luz a
1 año es un noveno que se enseña **solo para comparar**: no acierta y no se usa. Escribe los informes en `docs/analisis/` y las fichas de modelo en `docs/modelos/`; las
salidas para el mapa van a `data/curated/modelos/` (`npm run data` las incorpora). El **control de acierto**
(85 % ≤ acierto < 99,9 %) y los gráficos están en
[`docs/analisis/previsiones_1_anio.md`](docs/analisis/previsiones_1_anio.md), y por qué se quedan estos modelos y no
otros, en [`docs/analisis/seleccion_modelos.md`](docs/analisis/seleccion_modelos.md). Código en `src/cpd/features/` y
`src/cpd/modelos/`.

## Cómo ejecutar los tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## Datos reales (fase de ingesta)

Descargados el 09/11/2026 de fuentes oficiales (INE, Eurostat GISCO, SEPE, Red Eléctrica, MITECO y
WRI Aqueduct): municipios, demografía, renta, estudios, paro, capacidad de acceso de la red eléctrica,
demanda y generación por comunidad autónoma, embalses y estrés hídrico. El detalle de cada fuente, su
cobertura, sus licencias y los avisos para la limpieza está en [`docs/datos/README.md`](docs/datos/README.md).

Con las fuentes que se añadieron después, los ficheros pesan unos 925 MB y no caben en git, así que se obtienen de una
de estas dos formas:

```powershell
# Opción 1: copia del 14/12/2026 publicada como Release (zip de 235 MB, con comprobación SHA-256)
powershell -ExecutionPolicy Bypass -File scripts\descargar_datos_raw.ps1

# Opción 2: volver a descargar la primera ingesta desde las fuentes oficiales
.\.venv\Scripts\python.exe src\ingesta\01_municipios.py
.\.venv\Scripts\python.exe src\ingesta\02_demografia.py
.\.venv\Scripts\python.exe src\ingesta\03_energia.py
.\.venv\Scripts\python.exe src\ingesta\04_agua.py
```

## Descargar la demanda nacional (REData)

No requiere clave. Desde la raíz del proyecto:

```powershell
.\.venv\Scripts\python.exe -m cpd.etl.ree --inicio 2015 --fin 2025
```

Genera `data/raw/ree/<YYYYMMDD>/demanda_<año>.json` y `data/clean/ree_demanda_mensual.csv`
(columnas `fecha`, `demanda_mwh`). Sin ese CSV, la pestaña de previsión explica cómo generarlo.

## Publicación de datos y modelos

El mapa y DuckDB comparten una versión activa. Ejecuta estos comandos desde la raíz.

```powershell
.\.venv\Scripts\python.exe -m cpd.publicar
.\.venv\Scripts\python.exe -m cpd.almacen --publicado
```

Usa una instantánea local de `data/curated` por defecto y marca las previsiones como importadas. Ejecuta con
`--reentrenar` para recalcularlas en una copia aislada o `--actualizar` para obtener una instantánea
y entrenar sobre ella. `cpd.fuentes.actualizar --salida <ruta-nueva>` prepara solo el curado.
Los fallos conservan la publicación anterior. El modo `--permitir-demanda-incompleta` conserva un aviso
visible y debe elegirse explícitamente.

- [Publicar datos y volver atrás](Manual/1_Manual_de_instalacion_y_despliegue.md#6-publicar-datos-y-volver-atrás) y
  [desplegar la web pública](Manual/1_Manual_de_instalacion_y_despliegue.md#7-desplegar-la-web-pública)
- [Almacenamiento, calidad y trazabilidad](docs/datos/almacenamiento.md)
- [Cuadro de mandos y casos de prueba](docs/entrega/cuadro-de-mandos.md)

## Metodología resumida

1. **Filtros eliminatorios** (`scoring.aplicar_filtros`): zona inundable, Red Natura, distancia a subestación
   para CPD > 20 MW, capacidad de acceso, latencia, y estrés hídrico con refrigeración evaporativa → `No viable`.
   Sismicidad ≥ 0,16 g, estrés hídrico con aire/inmersión, temperatura máxima ≥ 44 °C o poco suelo industrial
   → `Viable con condiciones`. Un filtro crítico sin datos deja el caso pendiente de verificar.
2. **Sub-scores 0-100** por bloque (energía, agua y refrigeración, conectividad, riesgos, suelo y regulación,
   costes, mercado y talento, impacto) mediante normalización min-max entre municipios, con el sentido correcto
   (p. ej. menor distancia o precio = mejor).
3. **Score global** = media ponderada de los sub-scores con los pesos de `config/settings.yaml`.
4. **Ranking**: viables, condicionados, pendientes de verificar y no viables; dentro de cada grupo, por score.
5. **Simulador** (`simulator.py`): consumo = potencia TI × factor de carga × PUE × 8760 h; PUE estimado por
   municipio con una heurística (no es un modelo físico); OPEX = energía + agua + personal + mantenimiento +
   impuestos; ingresos = alquiler de capacidad + energía repercutida al cliente (`repercusion_energia_pct`);
   VAN, ROI y payback sobre ingresos menos OPEX.
6. **Previsión** (`forecast.py`): tendencia lineal anual × estacionalidad mensual media; intervalo aproximado.
   Es una **línea base** para comparar después con SARIMA o Prophet.

## Limitaciones conocidas

- Todos los umbrales y precios de `config/settings.yaml` son **valores iniciales a calibrar**.
- El modelo económico es simplificado: flujos constantes, sin inflación ni degradación, y un porcentaje fijo de
  energía repercutida al cliente (80 % por defecto). Si se pone a 0, el VAN sale negativo en todos los municipios.
- El PUE estimado y la latencia son aproximaciones; la latencia usa la distancia en línea recta al IXP más
  próximo por la fórmula de `simulator.latencia_rtt_ms`.
- La previsión no modela ciclos económicos, regulación ni el efecto de un nuevo CPD sobre la demanda.
- El simulador de Streamlit usa municipios de demostración; para comparar sitios reales está el mapa web.
