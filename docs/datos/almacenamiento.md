# Almacenamiento y publicación · F5 / B4

El proyecto trabaja con fuentes locales en `data/raw`, transformaciones en `data/clean` e instantáneas curadas en CSV y Parquet. DuckDB materializa las tablas fuente y de modelo para hacer consultas SQL. El frontend lee los JSON del mismo lote publicado.

```mermaid
flowchart LR
    A[Fuentes locales y APIs] --> B[Instantánea curada]
    B --> C{Contrato de calidad}
    C --> D[DuckDB y manifiesto]
    C --> E[Modelos y simulación]
    E --> F[JSON web de la versión]
    D --> G[Puntero de la versión activa]
    F --> G
```

## Granularidad

| Objeto en DuckDB | Una fila | Uso |
|---|---|---|
| `dw.dim_provincia` | Provincia INE | Nombres y comunidades |
| `dw.dim_tiempo` | Mes | Fechas de los hechos |
| `dw.dim_fuente` | Fuente y recurso | Registro de descarga disponible |
| `dw.fact_provincia_mes` | Provincia y mes | Clima, caracterización y variables repetidas para los modelos |
| `dw.fact_energia_ccaa_mes` | CCAA o ciudad autónoma y mes | Demanda y generación sin multiplicar por provincias |
| `dw.fact_energia_nacional_mes` | Mes | Precio nacional y emisiones |
| `dw.fact_reservas_ambito_mes` | Ámbito hidrográfico y mes | Reservas y capacidad de embalse |
| `dw.dim_municipio` | Municipio oficial | Población INE, superficie GISCO, densidad y años de referencia |
| `dw.fact_capacidad_nudo` | Registro de nudo REE | Nudo, subestación, CCAA y capacidades declaradas |
| `gold.demanda_provincia_mes` | Provincia y mes | Demanda eléctrica por provincia (MWh): dato de REData en las 9 provincias que son su propia comunidad y **estimación** por cuota de población en las otras 43 (`es_estimacion`, `metodo`, `anio_poblacion`) |
| `meta.publicacion` | Lote | Identificador, fecha del panel y generación |

La demanda por provincia de `gold.demanda_provincia_mes` es una estimación (recomendación, no viene de clase): reparte la demanda de la comunidad según la población del INE, así que subestima las provincias muy industriales y sobrestima las residenciales. Sus provincias suman exactamente la demanda de la comunidad; los modelos siguen usando la demanda por comunidad. Las variables repetidas del panel sirven para cruzar características con una provincia. Para agregar demanda por cobertura territorial, usa la vista por CCAA. La vista por cuenca contiene los ámbitos representados en el panel. Los porcentajes requieren el denominador apropiado para combinarlos. La tabla de nudos conserva su propia granularidad. La ubicación de un municipio no permite inferir qué nudo lo abastecería.

```sql
SELECT SUM(demanda_ccaa_mwh) / 1e6 AS demanda_twh
FROM dw.fact_energia_ccaa_mes
WHERE mes = DATE '2025-12-01';
```

## Capas Bronze, Silver y Gold en la base de datos y catálogo de columnas

`cpd.linaje` añade al almacén (también al de cada publicación) un esquema por capa y tres tablas que lo describen todo. Recomendación (no viene de clase): sirve para recorrer los datos de cada modelo desde la descarga hasta la salida sin abrir el código.

| Esquema | Qué tiene | Cómo se lee |
|---|---|---|
| `bronze` | Una vista por grupo de ficheros de `data/raw` (52 objetos, 1.654 ficheros, 874 MB, 7,4 millones de filas crudas). Los ficheros numerados de una carpeta (`13_2015.json`…) forman una sola vista | JSON: una fila por fichero con el documento entero en `documento` (`json_extract`). CSV: todas las columnas como texto, tal cual llegaron (comillas estándar y filas irregulares sin corregir). Excel, ZIP y PDF no se leen en SQL sin extensiones: quedan en el catálogo con su ruta y las columnas que lee Python (cabecera de cada hoja, campos del `.dbf` del shapefile) |
| `silver` | Las 34 tablas limpias (`fuentes`) más `data/clean` y el control de calidad de la demanda | Vistas y tablas tipadas |
| `gold` | Panel provincia-mes, provincias actual, las 76 salidas de los modelos (`data/curated/modelos`), `demanda_provincia_mes` y las tablas del panel de datos; `dw` es el modelo en estrella | Tablas y vistas |
| `meta.catalogo` | Una fila por objeto: capa, origen, formato, ficheros, MB, filas, columnas, modelos que lo usan o lo producen y relación Bronze ↔ Silver | `SELECT * FROM meta.catalogo WHERE capa = 'bronze'` |
| `meta.columnas` | Todas las columnas de todos los objetos (≈3.000), con tipo y descripción; en Bronze JSON, cada campo del documento (`documento → included[].attributes.values[].value`) | `SELECT * FROM meta.columnas WHERE tabla = 'ccaa_demanda'` |
| `meta.linaje` | Para cada modelo, qué objeto usa en cada capa (`entrada`, `entrada (vía panel)`, `entrada (otro modelo)`) y qué produce (`salida`) | `SELECT * FROM meta.linaje WHERE modelo = 'demanda'` |

Las vistas Bronze leen `data/raw` al consultarlas: si se mueve el repositorio, hay que volver a publicar.

Para abrir los datos a mano, `python -m cpd.catalogo --abrir` genera `data/almacen/catalogo/` (fuera de git) a partir de la publicación activa:

- `index.html`: vista por modelo (Bronze → Silver → Gold de cada uno) y por capa, cada tabla con todas sus columnas, su origen y enlaces para abrir el fichero original o su carpeta. Buscador por tabla, columna, fichero o modelo.
- `filas/<capa>/<tabla>.html`: todas las filas de cada tabla Silver y Gold (hasta 250.000; se cargan al bajar, con filtro y orden) y las primeras 2.000 de cada CSV Bronze.
- `datos/<capa>/<tabla>.csv`: cada tabla Silver y Gold en CSV para Excel en español (`;`, coma decimal, UTF-8 con BOM); las tablas que son un documento JSON se copian tal cual.

Para enseñar los datos, `python -m cpd.tablas_html --abrir` genera `data/almacen/tablas_html/` (fuera de git, unos 440 MB y 3 minutos): una página `.html` por tabla, también las 53 de Bronze enteras, que se abre con doble clic y sin servidor.

- `index.html`: dos vistas con el mismo buscador. «Por modelo»: una tarjeta por modelo con las tablas que usa en Bronze, Silver y Gold y las que escribe, según `meta.linaje`, cada una enlazada a sus filas. «Por capa»: las 157 tablas en tres columnas; al pulsar el nombre de una capa se abre su página.
- `bronze.html`, `silver.html` y `gold.html`: qué se hizo en la capa (pasos con sus reglas, cifras y dos gráficos de barras) y debajo todas sus tablas. Cada tabla abre sus filas y despliega sus columnas con el tipo y, si está en `meta.columnas`, qué es. Las cifras y las barras salen de `meta.catalogo`, `meta.linaje` y `meta.columnas` (`cpd/tablas_html/resumen.py`).
- `<capa>/<tabla>.html`: todas las filas y columnas. Las filas van en trozos de hasta 2.000 y el navegador carga cada uno al bajar hasta él. Se puede buscar en toda la tabla, ir a una fila y ordenar (hasta 300.000 filas, o las encontradas al buscar).
- Excel, Access, shapefile, PDF y JSON se abren en columnas: una hoja del desplegable por cada hoja, tabla o lista del original. Los valores de Bronze salen tal cual llegaron; en SEPE y Red Eléctrica, la cabecera repetida o de varias filas pasa a ser el nombre de las columnas.
- De los polígonos se enseñan los atributos, el tipo de forma y el número de puntos. Los correos y teléfonos de PeeringDB salen como «(contacto oculto)» (R-14).
- Las páginas son una copia: no cambian los originales y no se actualizan solas. Después de publicar datos nuevos, hay que volver a generarlas. Para llevarlas a otro ordenador se copia la carpeta entera. No se publican en internet (licencias de PeeringDB, EMSC y Red Eléctrica).

La interfaz web de DuckDB sobre la publicación activa se abre con `scripts\abrir_datos.ps1` (`python -m cpd.almacen --publicado --ui`).

## Validación y recuperación

**Recomendación (no viene de clase).** El control de publicación verifica claves, los 52 códigos de provincia, cobertura de CCAA, los 12 últimos meses consecutivos, el mes efectivo y la cobertura mínima por indicador en su propia granularidad. El modo degradado solo admite cobertura parcial de demanda con historial utilizable y muestra el aviso en el mapa.

Los ficheros de cada versión se completan por separado. `frontend/public/data/publicacion.json` se sustituye al final y es la única referencia mutable. Los dos JSON web llevan el identificador del lote y DuckDB lo guarda en `meta.publicacion`. `data/publicaciones/<versión>/manifiesto.json` recoge hashes, cobertura y origen de las previsiones. Las versiones anteriores permanecen disponibles tras un fallo.

Los proveedores mantienen sus cachés de origen según las reglas de cada fuente. La huella de publicación corresponde a las entradas curadas consumidas. Para volver a entrenar un resultado histórico, conserva también la instantánea de origen y la demanda nacional limpia.
