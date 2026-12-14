# Informe de origen y calidad de los datos

Requisito **F1** (informe de origen de datos, M4RA1) y pendientes **B1** y **P8 / E37** de [`06_Checklist_entrega.md`](../metodologia/06_Checklist_entrega.md).

- Fecha de elaboración: 30/11/2026.
- Alcance: fuentes descargadas por `src/cpd/fuentes/` y `src/ingesta/`, tablas de `data/curated/tablas/`, panel `data/curated/panel_provincia_mes.parquet` (7.384 filas) y `data/curated/provincias_actual.parquet` (52 filas).
- Reglas aplicadas: R-1 (no inventar), R-2 (Bronze inmutable), R-3 (diccionario), R-9 (nulos explicados), R-10 (atípicos registrados), R-12 (licencia), R-17 (registro de descargas), R-20 (capas).
- Cómo se han medido los números: filas, periodos y nulos salen de leer los parquet de `data/curated/` con pandas (sin modificarlos). Los nulos son por fila provincia × mes del panel. No hay script en el repositorio para repetir esta medición (R-15): queda como pendiente.
- Aviso sobre la licencia: las condiciones de reutilización se han comprobado en páginas oficiales o en resultados de búsqueda sobre sus avisos legales. Donde no se ha podido confirmar, la fila lo dice como **PENDIENTE**. Ninguna licencia se da por verificada si no aparece en esta sección.

---

## 1. Fuentes

### 1.1 Fuentes descargadas (catálogo `frontend/public/data/datos.json`)

El catálogo tiene 21 entradas. Dos de ellas repiten un conjunto ya listado (MITECO embalses y REE capacidad de acceso), así que son 19 conjuntos de datos distintos.

| ID | Organismo y conjunto | URL o endpoint | Módulo que descarga | Acceso | Licencia y condiciones | Periodo y granularidad (medido) | Frecuencia y caché |
|---|---|---|---|---|---|---|---|
| S1 | Red Eléctrica · REData (demanda, generación, CO₂, precios, balance) | `https://apidatos.ree.es/es/datos/` (`demanda/evolucion`, `generacion/estructura-generacion`, `generacion/no-renovables-detalle-emisiones-CO2`, `mercados/precios-mercados-tiempo-real`, `demanda-tiempo-real`) | `cpd.fuentes.ree` | API REST JSON, sin clave | **PENDIENTE.** La web de REE declara la propiedad de los ficheros estadísticos y excluye responsabilidad; no se ha localizado un texto de licencia de reutilización en `https://www.ree.es/es/apidatos`. Citar a REE como fuente. | `ccaa_demanda`: 2.672 filas, 2015-01 a 2026-11 (bruto; el panel llega a 2026-10), 19 CCAA. `ccaa_generacion` y `ccaa_generacion_tecnologia`: 2.672 y 12.145 filas, 2015-01 a 2026-11. `co2`: 143 filas. `precios_diarios`: 4.336 filas, 2015-01-01 a 2026-11-14, nacional. `energia_tiempo_real`: 1 fila (13/11/2026). | Un JSON por CCAA y año en `data/raw/api/ree/`; los años cerrados se leen de caché y el año en curso se vuelve a pedir. Demanda CCAA: se vuelve a pedir hasta 12 meses después de cerrar el año (`MESES_CONSOLIDACION_DEMANDA`). |
| S2 | NASA POWER (MERRA-2, reanálisis) | `https://power.larc.nasa.gov/api/temporal/daily/point` (y `hourly`, `monthly`) | `cpd.fuentes.nasa_power` | API REST JSON, sin clave | CC BY 4.0 según el registro de AWS Open Data (`https://registry.opendata.aws/nasa-power/`). Pide citar el proyecto POWER (`https://power.larc.nasa.gov/docs/referencing/`). Redistribución: el proyecto pide notificarla. | `clima_diario`: 225.264 filas, 2015-01-01 a 2026-11-10, 52 provincias (celda más cercana a la capital). `free_cooling`: 7.436 filas, 2015-01 a 2026-11. `clima_mensual_largo`: 28.080 filas, 1981-01 a 2025-12 (la usaba el modelo a 10 años, quitado el 12/12/2026). | Bloques de años por provincia; los bloques cerrados no se vuelven a pedir. 4 hilos en paralelo (`HILOS = 4`). Valores −999 tratados como ausencia. |
| S3 | EEA · Natura 2000 (espacios protegidos) | `https://bio.discomap.eea.europa.eu/arcgis/rest/services/ProtectedSites/Natura2000Sites/MapServer/0/query` | `cpd.fuentes.natura` | ArcGIS REST, sin clave | **PENDIENTE.** No se ha encontrado la licencia del servicio concreto. Las fichas de la EEA dicen que solo los datos de las autoridades nacionales son auténticos, así que estos son informativos (`https://www.eea.europa.eu/data-and-maps/data/natura-12/natura-2000-spatial-data`). | `natura`: 52 filas, estática (foto de la descarga). | Una consulta por provincia; caché sin caducidad. |
| S4 | SEPE · Paro registrado por municipio | `https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/Paro_por_municipios_{año}_csv.csv` | `cpd.fuentes.sepe` | CSV anual, latin-1, separador `;` | Reutilización libre citando la fuente, según el aviso legal del Ministerio de Empleo (`https://www.mites.gob.es/ficheros/ministerio/datosabiertos/AVISO_LEGAL.pdf`, Ley 37/2007). **PENDIENTE** la licencia concreta del fichero del SEPE. | `paro`: 7.332 filas, 141 meses distintos, 2015-01 a 2026-10, por provincia. **Falta 2020-12**: el fichero bruto de 2020 (`data/raw/api/sepe/Paro_por_municipios_2020_csv.csv`) termina en 202011. | Un fichero por año; el año en curso se vuelve a descargar. |
| S5 | EMSC · FDSN (eventos sísmicos, M ≥ 1,5) | `https://www.seismicportal.eu/fdsnws/event/1/query` | `cpd.fuentes.sismicidad` | Servicio FDSN JSON, sin clave | Los datos se publican bajo CC BY 4.0. El sitio y las bases de datos no entran en esa licencia; reproducir o redistribuir en parte sustancial o hacer copias masivas necesita permiso escrito (`https://www.seismicportal.eu/terms.html`). Citar "EMSC-CSEM SeismicPortal". | `sismos`: 452 filas, 2015 a 2026, por provincia (asignación por polígono). `terremotos`: 46.039 filas, del 01/01/2015 al 13/11/2026, uno por fila con su posición. | Un año por petición; los años cerrados de caché. |
| S6 | INE · Tempus3 (tablas 2852, 53689, 53447, 82284, 6295) | `https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/{tabla}` | `cpd.fuentes.ine` (`ine.py`) | API REST JSON, sin clave | Reutilización libre con licencia CC BY 4.0 por defecto y cita de la fuente ("Fuente: Sitio web del INE: www.ine.es"). Aviso legal del INE: `https://ine.es/dyngs/AYU/es/index.htm?cid=125` (consultado por resultado de búsqueda; la URL `ine.es/aviso_legal.htm` devolvió 404). | `poblacion` (2852 hasta 2021): 1.560 filas con el padrón (ver S16), 1996 a 2025. `renta` (53689): 508 filas, 2015 a 2024. `agua_ccaa` (53447): 108 filas, 2014 a 2024, CCAA. `pib_provincia` (82284): 165 filas, 2022 a 2025. `sociedades_provincia` (6295): 11.232 filas, 2008-01 a 2025-12. | Una tabla por petición en `data/raw/api/ine/`; `nult` limita las observaciones. |
| S7 | MIBGAS · precio del gas (mercado ibérico) | `https://www.mibgas.es/es/file-access/MIBGAS_Data_{año}.xlsx?path=AGNO_{año}/XLS` | `cpd.fuentes.mibgas` | Fichero XLSX anual público | La hoja «Disclaimer» de cada fichero permite usar la información pública «siempre que se respete íntegramente su contenido original» (cita de `docs/datos/tablas_api.md`; no comprobado en la web). | `gas_diario`: 3.973 filas, 2016-01-01 a 2026-11-16. `gas_futuros`: 4.322 filas, 2016-05-20 a 2026-11-17 (M+1, Q+1, Y+1). Nacional. Desde el 12/12/2026 no lo usa ningún modelo (alimentaba el del precio de la luz). | Un fichero por año; los años cerrados no se vuelven a descargar. Los nombres de hoja cambian (2016-17, 2018-20, desde 2021). |
| S8 | Open-Meteo · previsión y actual | `https://api.open-meteo.com/v1/forecast` (`current` y `daily`, 7 días) | `cpd.fuentes.meteo` | API REST JSON, sin clave | CC BY 4.0 para los datos. La API gratuita es **solo para uso no comercial**; límites: menos de 10.000 llamadas al día, 5.000 por hora y 600 por minuto (`https://open-meteo.com/en/terms`). Tiene que citarse. | `clima_actual`: 52 filas, 13/11/2026 (tiempo real, capital de cada provincia). | Tiempo real, dos peticiones por refresco con las 52 provincias en lote (`TAMANO_LOTE = 52`). |
| S9 | Open-Meteo · archivo ERA5 | `https://archive-api.open-meteo.com/v1/archive` | `cpd.fuentes.meteo` | API REST JSON, sin clave | Igual que S8. | **No se usa en el refresco.** Hubo límite diario (HTTP 429). Quedan años 2015–2020 en caché (`data/raw/api/meteo/diario/`) que no entran en el panel. | Caché de años cerrados. |
| S10 | PeeringDB · centros de datos (`fac`) y puntos de intercambio (`ix`) | `https://www.peeringdb.com/api/fac?country=ES`, `https://www.peeringdb.com/api/ix?country=ES` | `cpd.fuentes.peeringdb` | API REST JSON, sin clave (límite anónimo por minuto) | **PENDIENTE** la licencia de los datos. La política de uso aceptable (`https://www.peeringdb.com/aup`) limita la descarga completa a "problemas operativos de Internet" y prohíbe el uso comercial. El resultado de búsqueda indica que desde mediados de 2025 la API pide clave; el código no envía ninguna (comprobar). | `conectividad`: 52 filas, estática. | Caché con TTL de 7 días. |
| S11 | INE · Diccionario de municipios 2026 | `https://www.ine.es/daco/daco42/codmun/diccionario26.xlsx` | `src/ingesta/01_municipios.py` (descarga de fichero) | XLSX | CC BY 4.0 por defecto (ver S6). | 8.132 municipios (dato de `docs/datos/README.md`). Clave común del proyecto. | Descarga única registrada. |
| S12 | Eurostat GISCO · LAU 2024 (municipios y polígonos) | `https://gisco-services.ec.europa.eu/distribution/v2/lau/shp/LAU_RG_01M_2024_4326.shp.zip` | `cpd.fuentes.provincias` (polígonos por provincia) y `src/ingesta/01_municipios.py` | SHP y CSV | Aviso: «Administrative boundaries: ©EuroGeographics» y la EuroGeographics Open Data Licence. La versión generalizada es abierta y está pensada para cartografía (`https://ec.europa.eu/eurostat/web/gisco/geodata/administrative-units`). Uso comercial: contactar con EuroGeographics. | 8.132 municipios; polígonos disueltos por provincia. La población 2024 de GISCO viene a 0 y no se usa (se usa el padrón). | Descarga única. |
| S13 | OpenStreetMap · Overpass (subestaciones 220/400 kV) | `https://overpass-api.de/api/interpreter` (espejos `overpass.kumi.systems` y `maps.mail.ru`) | `cpd.fuentes.subestaciones` | Overpass API (POST) | ODbL 1.0: hay que dar crédito a OpenStreetMap y decir que los datos están bajo la ODbL (`https://www.openstreetmap.org/copyright`). El panel solo guarda recuentos, no la base de datos. | `subestaciones`: 52 filas, estática (recuento de lo mapeado; cobertura desigual). | Una respuesta por caja geográfica, caché sin caducidad. Intermitente (ver `fuentes_tiempo_real.md`). |
| S14 | WRI Aqueduct 4.0 · ranking de estrés hídrico por país y provincia (España: CCAA) | `https://files.wri.org/aqueduct/aqueduct-4-0-country-rankings.zip` | `src/ingesta/04_agua.py` (fichero) y `cpd.fuentes.agua` | XLSX en ZIP | CC BY 4.0 según WRI. Citar como «Source: WRI Aqueduct, accessed on [fecha]» (`https://www.wri.org/data/aqueduct-40-country-rankings`). El catálogo del Banco Mundial lo marca como "licencia externa": comprobar en la página de descarga. | `estres_hidrico_wri`: 52 filas, indicador `bws` (ponderación `Tot`), a nivel CCAA. Foto de 2023, sin serie temporal. | Descarga única (estática). |
| S15 | BOE · NCSE-02, anejo 1 (peligrosidad sísmica) | `https://www.boe.es/boe/dias/2002/10/11/pdfs/A35898-35967.pdf` | `cpd.fuentes.norma_sismica` | PDF oficial | Reutilización según las condiciones del BOE (Ley 37/2007; `https://www.boe.es/informacion/aviso_legal`). Confirmado (§1.4): reutilización comercial y no comercial citando la fuente. | `peligrosidad_sismica`: 52 filas, aceleración en la capital y máxima, 2002. | Descarga única (la norma no cambia). |
| S16 | INE · Padrón municipal (29005) | `https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/29005.csv` | `cpd.fuentes.padron` | CSV `;` (miles con punto) | Igual que S6 (CC BY 4.0 por defecto, cita). | Suma de municipios por provincia, 2022 a 2025. Es la fuente de la población de 2022 en adelante (`poblacion`). | Se renueva si el fichero tiene más de 30 días. |
| S17 | MITECO · Boletín Hidrológico, base de datos de embalses | `https://www.miteco.gob.es/content/dam/miteco/es/agua/temas/evaluacion-de-los-recursos-hidricos/boletin-hidrologico/Historico-de-embalses/BD-Embalses.zip` (Access `.mdb`) | `cpd.fuentes.embalses` | Access en ZIP | El aviso legal de MITECO remite a la Ley 37/2007 y pide citar la fuente (`https://www.miteco.gob.es/es/atencion-al-ciudadano/aviso-legal.html`). No se ha confirmado una licencia CC. La propia página avisa: «todos los datos son provisionales y sujetos a revisión y validación»; la descarga histórica va como «Sin Validación». | `reservas_ambito_mensual`: 7.473 filas, 1987-10 a 2026-11, 16 ámbitos, mensual (media de las semanas). | Semanal (los martes); el ZIP se vuelve a bajar si tiene más de 6 días. |
| S18 | Red Eléctrica · capacidad de acceso de demanda (CSV) | `https://www.ree.es/sites/default/files/12_CLIENTES/Documentos/2026_11_03_GRT_demanda.csv` | `cpd.fuentes.red_capacidad` | CSV `;` | Igual que S1 (§1.4: aviso legal de REE). | `capacidad_ccaa`: 18 filas, última publicación (03/11/2026). 937 nudos de transporte. | Mensual; se toma el CSV más reciente. |
| S19 | INE · Tablas input-output (2022) | `https://www.ine.es/daco/daco42/cne24/cne_tio_22.xlsx` | `cpd.fuentes.ine_tio` | XLSX | Igual que S6. | `tio_ramas`: 65 filas. `tio_leontief_interior`: 65 × 66. Año 2022. | Descarga única registrada. |
| S20 | Ministerio de Transportes · Boletín de precios de suelo (tabla 4) | `https://apps.fomento.gob.es/BoletinOnline2/sedal/36400500.XLS` | `cpd.fuentes.suelo` | XLS | Marco general de la Ley 37/2007 (§1.4); ficha propia no localizada. | `suelo_provincia`: 50 filas (de 52 provincias: 2 sin dato); mediana de 4 trimestres de suelo **urbano** (no industrial). | Trimestral; descarga única registrada. |
| S21 | Red Eléctrica · REData `balance-electrico` (control de calidad) | `https://apidatos.ree.es/es/datos/balance/balance-electrico` | `cpd.fuentes.calidad` (usado como comprobación) | API | Igual que S1 (§1.4: aviso legal de REE). | Usado para comprobar julio-agosto de 2026 y octubre de 2025 (ver §2.3). | Consulta puntual, no se guarda en el panel. |

### 1.2 Fuentes del código que no aparecen en el catálogo `datos.json`

| ID | Fuente | Dónde | Uso en el panel | Acceso y licencia | Nota |
|---|---|---|---|---|---|
| E1 | OMIE · precio marginal diario (`marginalpdbc`) | `https://www.omie.es/es/file-download?parents%5B0%5D=marginalpdbc&filename=marginalpdbc_{fecha}.1` · `cpd.fuentes.omie` | Solo tiempo real (`energia_tiempo_real`), no entra en el panel | Fichero público, sin clave. **PENDIENTE** licencia. | Pedido por `actualizar --rapido`. |
| E2 | INE · Estadística de Sociedades Mercantiles (6295) | `ine.sociedades_provincias` | `sociedades_provincia` (11.232 filas) | Como S6. | Sirve para la atracción empresarial (E42). No está en el panel mensual de 58 columnas (verificar). |
| E3 | INE · Estadística de suministro de agua (53447) | `ine.agua_ccaa` | `agua_ccaa` (108 filas, 2014 a 2024) | Como S6. | Por CCAA y bienal. Usado en el impacto hídrico (E14, E44). |
| E4 | INE · Contabilidad regional, PIB (82284) | `ine.pib_provincias` | `pib_provincia` (165 filas, 2022 a 2025) | Como S6. | Usado en la caracterización económica. |
| E5 | INE · Censo 2021, estudios (66620, 66623) | `cpd.fuentes.mano_obra` | `mano_obra.csv` (estudios superiores, último año 2024) | Como S6. | Entra en el bloque de talento (E6). |
| E6 | Dirección General del Catastro · estadística por municipio (urbano por uso, parcelas y solares) | `data/raw/catastro/URBANA2026.xls`, `PARCELAS2026.xls` (descarga manual de la web de estadísticas del Catastro) · `cpd.fuentes.indicadores_provincia.catastro_suelo` | `indicadores_provincia` (solares, inmuebles industriales) | Estadística pública. El [aviso legal](https://www.catastro.hacienda.gob.es/es-ES/avisolegal.html) del portal autoriza la reproducción total o parcial citando el origen (consultado el 14/12/2026). | Sin País Vasco ni Navarra (catastro foral). Dato, no entra en el score (E35). |
| E7 | MITECO · estado global de las masas de agua, planes hidrológicos 2022-2027 | WFS `https://gis.miteco.gob.es/geoserver/agua/wfs`, capas `agua:estado_masas_aguaspf_2027_l_global`, `…_a_global` y `agua:estado_masas_aguasub_2027_global` · `cpd.fuentes.masas_agua` | `indicadores_provincia` (% de masas en buen estado, superficiales y subterráneas) | CC BY 4.0 (ficha del catálogo de datos abiertos del MITECO). Se cita «MITECO». | El WFS da el mismo dato que los shapefiles de la página de descargas, sin el CAPTCHA de esa página. Cada masa cuenta en todas las provincias que toca; las «Sin datos» no entran en el porcentaje. Dato, no entra en el score (E18). |
| E8 | PeeringDB · centros de datos de Europa | `https://www.peeringdb.com/api/fac?region_continent=Europe` · `cpd.fuentes.peeringdb` | No entra en el panel. Entrena y examina el modelo municipal: `cpd_europa` (2.031 centros con coordenadas y fecha de alta) | Como S10: solo recuentos en la web, el listado no se publica. | Una petición de 436 KB el 12/12/2026. 1.283 centros caen en los 30 países con población municipal en GISCO; los demás (Reino Unido, Francia, Rusia, Ucrania…) no se usan. |
| E9 | Eurostat GISCO · LAU 2024, municipios de Europa | Igual que S12 · `cpd.features.municipal` | No entra en el panel. `municipios_europa`: 62.260 municipios de 30 países con población, superficie y centro | Como S12. | Misma fuente que S12, sin filtrar por España. |
| E10 | PUE publicado por operadores: Google (32 centros), AWS, Microsoft y Structure Research | `config/pue_publicado.csv`, con la página de cada dato · `cpd.modelos.pue_real` | No entra en el panel. Fija el PUE de hiperescala e IA y se compara con el simulador | Cifras sueltas citadas con su enlace. | Transcrito a mano el 12/12/2026. Cada operador mide lo suyo y ninguno da un PUE de España. |

El **IGN** (sismicidad en tiempo real por RSS) y la **AEMET** solo se han probado en `src/ingesta/sondeo_fuentes.py`. No entran en ninguna tabla.

### 1.3 Tablas que genera el proyecto (salidas)

| Salida | Filas | Columnas | Periodo | Granularidad | Fichero |
|---|---|---|---|---|---|
| `panel_provincia_mes` | 7.384 | 58 | 2015-01 a 2026-10 | provincia × mes | `data/curated/panel_provincia_mes.parquet` (y CSV) |
| `provincias_actual` | 52 | 73 | último valor de cada variable (2026) | provincia | `data/curated/provincias_actual.parquet` |

Las columnas del diccionario están en `data/curated/diccionario_panel_provincia_mes.csv` y `data/curated/diccionario_provincias_actual.csv`.

---

### 1.4 Licencias confirmadas (30/11/2026)

Comprobado en las páginas oficiales el 30/11/2026. Esta tabla sustituye a las marcas **PENDIENTE** de licencia de la tabla 1.1 para estas fuentes. El pie del mapa ya incluye las atribuciones obligatorias.

| Fuente | Condiciones | Cita obligatoria | Uso comercial | Límites | Página oficial | Estado |
|---|---|---|---|---|---|---|
| Red Eléctrica (ree.es, REData y capacidad de acceso) | Aviso legal general de REE: uso informativo; copiar los contenidos requiere autorización previa y por escrito. La página de la API no tiene términos propios. | «Fuente: Red Eléctrica de España (REE)» y la fecha del dato | No | Solo peticiones GET; sin límite publicado | https://www.ree.es/es/aviso-legal · https://www.ree.es/es/datos/apidatos | Confirmado el aviso. **Falta la autorización escrita** para publicar los datos en el mapa (§6.1). |
| SEPE (paro registrado por municipio) | Reutilización según datos.gob.es (CC BY 4.0 en la ficha del catálogo) | «Origen de los datos: SEPE» y la fecha de actualización | Sí | Sin límite publicado; no sugerir patrocinio del SEPE | https://www.sepe.es/HomeSepe/mas-informacion-contacto/aviso-legal · https://datos.gob.es/es/catalogo/ea0041513-paro-registrado-por-municipio | Confirmado |
| EEA (Natura 2000) | CC BY 4.0 (aviso legal de la EEA; ficha SDI con CC BY 4.0) | «Source: European Environment Agency (EEA), Natura 2000, CC BY 4.0» en cada copia | Sí | Sin límite publicado; solo la autoridad de cada Estado es oficial | https://www.eea.europa.eu/en/legal-notice | Confirmado |
| BOE (NCSE-02) | Ley 37/2007 y RD 1495/2011: reutilización permitida | «Fuente de los datos: Agencia Estatal Boletín Oficial del Estado», con enlace a https://www.boe.es | Sí | Sin límite publicado | https://www.boe.es/informacion/aviso_legal/index.php | Confirmado |
| Ministerio de Transportes (precios de suelo) | No se ha localizado la ficha de la estadística ni el aviso de transportes.gob.es. Aplica el marco general de la Ley 37/2007 y del RD 1495/2011, que permite reutilizar citando la fuente salvo condiciones específicas. | «Fuente: Ministerio de Transportes y Movilidad Sostenible, Estadística de Precios de Suelo» | Previsible, por el marco general (no confirmado) | — | Fichero: https://apps.fomento.gob.es/BoletinOnline2/sedal/36400500.XLS | Sin confirmar (§6.3) |
| PeeringDB (facilities e IX) | Acceptable Use Policy: no se pueden reproducir ni pasar en bloque los datos; nada de publicidad ni de otros usos comerciales | No especificada (se cita «PeeringDB») | No | API anónima: 20 peticiones por minuto; con clave, 40 | https://www.peeringdb.com/aup · https://docs.peeringdb.com/howto/work_within_peeringdbs_query_limits/ | Confirmada la AUP. El proyecto solo publica **recuentos por provincia y, en el examen del modelo municipal, por municipio** (no los registros); falta confirmar por escrito que es aceptable (§6.2). |
## 2. Calidad de los datos

### 2.1 Controles que existen y qué hacen

| Control | Fichero | Qué comprueba y qué hace |
|---|---|---|
| Contrato de publicación | `src/cpd/fuentes/validacion.py` (función `validar`) | Claves `codigo_provincia` + `mes` sin nulos ni duplicados; los 52 códigos INE de provincia; fechas de inicio de mes; 52 provincias por mes; el último mes del panel no puede ser posterior a «último mes cerrado − 2»; cobertura mínima por indicador: `tmedia_mes_c` 0,9; `precio_spot_medio_mes_eur_mwh` 0,9; `demanda_ccaa_mwh` 0,75. Si falla, lanza `DatosNoPublicables` y no se publica. |
| Atípicos de demanda | `src/cpd/fuentes/calidad.py` (`marcar_atipicos_demanda`) | Marca como atípico: (1) demanda ≤ 0; (2) cociente con el mismo mes del año anterior fuera de [0,6; 1,6] (si ese mes también es atípico, compara con hace dos años); (3) fallo de la fuente: si la mitad o más de las comunidades peninsulares (y al menos 3) son atípicas en un mes, se marca todo ese mes en las peninsulares. El confinamiento de 2020 (cocientes 0,7–0,9) no se marca. Dos pasadas para evitar el «eco» al año siguiente. |
| Mes en curso | `calidad.py` (`depurar_demanda_ccaa`) | Quita el mes en curso porque REData lo publica con los días que lleva. |
| Registro de lo quitado | `data/curated/calidad_demanda_ccaa.csv` | 37 registros (mes × comunidad), con el valor original, el cociente y el motivo (R-10). |
| Criterio NaN en climatología | `src/cpd/fuentes/curado.py` (`_clima_mensual`) | Medias con los días disponibles. Acumulados (precipitación, ET0) solo si el mes está completo; si no, NaN. Balance hídrico NaN si falta alguno de los dos. |
| Valores de POWER | `nasa_power.py` | Los −999 se tratan como ausencia (NaN), nunca como 0. |
| Padrón frente a Tempus | `docs/datos/tablas_api.md` §5 | En 2020 y 2021, la diferencia padrón − Tempus es 0,00 % en las 52 provincias (control documentado). Municipios fusionados (p. ej. Cerdedo + Cotobade) se cuentan en `municipios_sin_dato`, sin estimar ni duplicar. |
| Claves INE | `src/cpd/fuentes/padron.py`, `ine_tio.py`, `curado.py` | Códigos de provincia y municipio como texto de 2 y 5 dígitos (R-4). Municipios que no están en el diccionario 2026 se descartan. |
| Escritura atómica y caché con TTL | `src/cpd/fuentes/http.py`, `src/cpd/capas.py` | Caché `leer_cache_json(ruta, ttl_horas)`; reintentos con backoff y jitter; 429 con `Retry-After`. |
| Tests | `tests/test_datos_nuevos.py`, `tests/test_fuentes.py`, `tests/test_capas.py` | Fixtures sin conexión. El contador de tests es el que indica la checklist. |

### 2.2 Nulos por variable del panel

Medición sobre las 7.384 filas (52 provincias × 142 meses). De las 58 columnas, **34 no tienen nulos**. Las 24 restantes son:

| Variable | Nulos | % | Causa (medida) | Tratamiento |
|---|---|---|---|---|
| `ambito_hidrografico`, `reserva_hidrica_pct`, `reserva_hidrica_hm3`, `capacidad_embalses_ambito_hm3`, `semanas_reserva_mes` | 710 | 9,62 | 5 provincias sin ámbito de embalses en la base del MITECO: Baleares, Ceuta, Melilla, Las Palmas y Santa Cruz de Tenerife (5 × 142). | NaN. No se imputa. |
| `precipitacion_12m_mm`, `indice_sequia_12m` | 572 | 7,75 | Los primeros 11 meses de cada provincia no tienen ventana completa de 12 meses (52 × 11). | NaN. |
| `demanda_ccaa_mwh` | 193 | 2,61 | 188 filas: 47 provincias peninsulares × 4 meses (2026-07 a 2026-10), REData aún sin saldo de intercambios. 5 filas: 2025-10 (Asturias, Navarra y País Vasco). | NaN; registro en `calidad_demanda_ccaa.csv`. Ver §2.4. |
| `generacion_total_ccaa_mwh`, `generacion_renovable_ccaa_mwh`, `pct_renovable_ccaa` | 94 | 1,27 | Todas en 2026. Causa no investigada en esta pasada. | NaN. **PENDIENTE** investigar. |
| `precio_pvpc_medio_mes_eur_mwh` | 4.004 | 54,23 | PVPC publicado en REData solo desde 2021-06. 2015 a 2020 completos y 2021-01 a 2021-05 sin dato. | NaN. Cobertura 45,8 %, coherente con el dato de `tablas_api.md`. No se usa el spot como sustituto. |
| `poblacion` | 520 | 7,04 | 2026 (el padrón publicado llega a 2025). | NaN. No se extrapola. |
| `paro_por_1000_hab` | 572 | 7,75 | 520 de 2026 (sin población) y 52 de 2020-12 (ver `paro_registrado`). | NaN. |
| `renta_neta_media_persona_eur`, `renta_neta_media_hogar_eur`, `mediana_renta_unidad_consumo_eur` | 1.288 | 17,44 | 1.144 filas de 2025 y 2026 (ADRH publicado hasta 2024). 144 filas de 2015 a 2020 en Álava (60), Gipuzkoa (12) y Navarra (72). | NaN. La causa de los huecos forales no se ha verificado (**PENDIENTE**). |
| `paro_registrado` | 52 | 0,70 | 2020-12 completo: el fichero de origen no contiene ese mes (ver S4). | NaN. No se imputa. |
| `precio_suelo_urbano_eur_m2` | 284 | 3,85 | El boletín trae 50 provincias, no 52: 2 provincias sin dato en todo el periodo. | NaN. |
| `nudos_acceso_ccaa`, `capacidad_demanda_rdt_disponible_mw`, `capacidad_demanda_rdt_otorgada_mw`, `capacidad_demanda_rdt_pendiente_mw` | 142 | 1,92 | Una provincia sin dato de capacidad de acceso (Melilla). | NaN. |
| `magnitud_max` | 2.050 | 27,76 | En el 100 % de las filas nulas, `n_terremotos` = 0: no hubo terremotos en el rango. | NaN significa «sin evento»; `n_terremotos` = 0 es el dato. |

Las variables `n_terremotos`, `n_terremotos_m3_plus`, `n_ixp`, `n_centros_datos`, `subestaciones_*`, `espacios_natura_2000`, `pct_superficie_natura2000`, `aceleracion_sismica_*`, `municipios_ab_008_o_mas`, `distancia_*` y el clima mensual no tienen nulos. Las estáticas (conectividad, subestaciones, Natura 2000, WRI, peligrosidad) son una foto de la descarga y se repiten en todos los meses.

### 2.3 Atípicos y datos imposibles

- **Demanda por CCAA (REData).** Son atípicos los meses de julio a agosto de 2026 y octubre de 2026 donde REData no publica el saldo de intercambios: la «demanda en b.c.» es solo la generación propia. Ejemplo de la nota de `docs/datos/tablas_api.md` §9: Madrid 72.822 + 50.297 MWh frente a unos 2,5 TWh reales en el conjunto de jul-ago de 2026. En octubre de 2025, el saldo de Asturias (−289.536 MWh), Navarra y el País Vasco cambia de signo o se dispara y la demanda cae a la mitad. Decisión: NaN, no corrección (R-1).
- **Mes en curso.** Quitado por `depurar_demanda_ccaa`.
- **Otras variables.** No hay una detección sistemática de atípicos (I69 solo cubre la demanda). Los box plots de `docs/figuras/eda/02_boxplots.png` cubren temperatura y precio. **PENDIENTE** el informe de atípicos del resto de variables (I16, I69).
- **Registro R-10.** Lo que se quita queda en `calidad_demanda_ccaa.csv`: 37 registros.

### 2.4 Decisiones de imputación

| Dónde | Qué se hace | Por qué |
|---|---|---|
| Panel (`data/curated/`) | No se imputa nada: NaN donde la fuente no tiene dato. | R-1 y R-9. |
| Modelo de demanda por CCAA (`src/cpd/features/demanda.py`, líneas 43–110 y 168–172) | Un mes sin dato válido puede rellenarse con el mes anterior ya imputado. Se marca `imputado = True`. Sirve solo como entrada (lags y ventanas). | Nunca es objetivo ni se evalúa (línea 168–169). |
| Modelo de precio (`src/cpd/features/precio.py`, línea 84) | Reindexado mensual con `ffill(limit=2)` para construir variables. | Es parte de la construcción de variables del modelo, no del panel. |
| Modelos de provincia (`src/cpd/features/provincia.py`, línea 58) | La imputación se hace dentro de la validación cruzada. | Para no filtrar información del test (R-7, R-8). |
| Clima de meses incompletos | Acumulados a NaN. | Criterio de `curado.py`. |

### 2.5 Granularidad y unión

Cada salida declara la granularidad de su fila (R-11): provincia × mes en el panel, CCAA × mes en `ccaa_demanda`, ámbito × mes en `reservas_ambito_mensual`. Las variables de CCAA se repiten en sus provincias (`codigo_ccaa`). Las reservas se repiten en las provincias de su ámbito. La unión va por `codigo_provincia` y `mes`. La regla de reparto está escrita en `docs/datos/tablas_api.md` §7.1.

### 2.6 Capas Bronze, Silver y Gold (R-20)

Según el catálogo `datos.json` (generado el 27/11/2026, revisar antes de la entrega):

| Capa | Dónde | Ficheros | Tamaño | Contenido |
|---|---|---|---|---|
| Bronze | `data/raw/` (y `data/raw/api/`) | 1.649 | 876 MB | Descargas tal cual llegaron. Inmutable (R-2). |
| Silver | `data/clean/`, `data/curated/tablas/` | 65 | 20,8 MB | Una tabla limpia y tipada por fuente, en CSV y Parquet. |
| Gold | `data/curated/`, `data/almacen/p3_cpd.duckdb` | 83 | 35,8 MB | Panel, `provincias_actual`, salidas de modelos y el almacén DuckDB (`dw`, `gold`). |

El almacén se reconstruye con `python -m cpd.almacen`. El dashboard solo lee (R-21).

---

## 3. Justificación de las fuentes sustituidas (B1)

### 3.1 AEMET

- **Por qué no está integrada.** Necesita una clave de API. Sin clave, el endpoint de observación responde HTTP 200 con el cuerpo vacío (`docs/datos/fuentes_tiempo_real.md` y el sondeo de `src/ingesta/sondeo_fuentes.py`). La clave es gratuita con un correo (`https://opendata.aemet.es/centrodedescargas/docs/FAQs220424.pdf`).
- **Riesgo de licencia.** Un artículo de datos.gob.es de 2024 indica que las licencias de AEMET se revisarán y que podría adoptarse CC BY-SA 4.0 (`https://datos.gob.es/es/blog/los-conjuntos-de-datos-meteorologicos-de-alto-valor`). No se ha confirmado la licencia vigente (**PENDIENTE**).
- **Sustitución.** Historia: NASA POWER (reanálisis MERRA-2, malla de unos 0,5°, sin clave, CC BY 4.0). Tiempo real y previsión: Open-Meteo (CC BY 4.0, solo uso no comercial).
- **Limitación.** Son reanálisis y modelos, no mediciones de estación (ya en `tablas_api.md` §9). Las temperaturas extremas pueden estar suavizadas.
- **Recomendación (no viene de clase).** Si se consigue la clave, usar AEMET para contrastar la temperatura del panel en las capitales.

### 3.2 Confederaciones Hidrográficas

- **Qué dice la fuente.** La página del Boletín Hidrológico de MITECO (`https://www.miteco.gob.es/es/agua/temas/evaluacion-de-los-recursos-hidricos/boletin-hidrologico.html`) indica que MITECO recibe los datos que se originan en las Confederaciones Hidrográficas, junto con las administraciones autonómicas, AEMET y REE. Es decir, el boletín es una agregación de datos de las CCHH.
- **Qué cubre el boletín.** Reservas semanales de todos los embalses peninsulares de más de 5 hm³, desde 1988. El proyecto usa la reserva por ámbito hidrográfico (`reservas_ambito_mensual`), que alimenta M6 y el aviso de reserva en el mapa.
- **Qué no cubre.** Concesiones de agua (**PENDIENTE**: el repositorio lo lista como pendiente, sin fuente); calidad del agua (E18); embalses menores de 5 hm³; Baleares y Canarias; aguas subterráneas. Los datos son provisionales y sin validar.
- **Decisión.** Se sustituyen las CCHH por el boletín de MITECO, que es su agregación pública. No se integran los SAIH de cada confederación. ¿Cubre lo que daban? Solo para reservas. El enunciado no concreta qué datos concretos pedían las CCHH: **PENDIENTE** confirmarlo con el enunciado.

### 3.3 CNMC (fibra y 5G)

- **Estado.** No integrada. La checklist (E25, E29) las tiene como ❌.
- **Lo que sí se ha comprobado.** El Ministerio para la Transformación Digital publica informes de cobertura (desde 2012; las páginas consultadas llegan a 2025 y el informe de 2026 existe) y una página «Mapas de cobertura agregada» (`https://digital.gob.es/telecomunicaciones-infraestructuras-digitales/areas-interes/banda-ancha/informacion-cobertura/mapas-cobertura-agregada`). Un resultado de búsqueda con una respuesta parlamentaria indica que la cobertura de banda ancha se publica en formato reutilizable por provincia y municipio desde 2013. **No se ha localizado el fichero descargable ni su licencia**: la página tiene más de 200.000 caracteres y en la parte leída no aparece la descarga.
- **CNMC.** No se ha consultado su portal de datos abiertos en esta pasada: **PENDIENTE**.
- **Decisión.** No se integra hoy. Siguiente paso: localizar el fichero provincial del Ministerio, descargarlo a Bronze (R-2, R-17), verificar su licencia y añadir `cobertura_fibra_pct` a `panel_provincia_mes`. Hoy `scoring.py` (línea 54) usa esa clave sin fuente real.
- **Dato que no se usa.** Las cifras de cobertura de 5G y fibra de los informes no se han transcrito porque las dos fuentes que se leyeron no coinciden entre sí. Hay que revisar el documento original antes de citarlas.

---

## 4. P8 / E37: zona inundable

### 4.1 De dónde sale el filtro

- **Definición.** `README.md` (línea 178): el filtro eliminatorio `scoring.aplicar_filtros` incluye «zona inundable» → «No viable».
- **Código.** `src/cpd/scoring.py`: línea 191 lee la columna `zona_inundable`; líneas 208–211: si es 1, KO; si no es un número finito, el criterio se marca como **pendiente de verificar** (función `evaluar_critico`, líneas 181–189). Se ejecuta solo si `config/settings.yaml` tiene `zona_inundable_ko: true` (línea 17).
- **Dato real.** Ningún módulo de `src/cpd/fuentes/` descarga ni genera `zona_inundable`. La columna no existe en el panel ni en `provincias_actual`.
- **Dato de demostración.** La columna solo tiene valores en `data/demo/municipios_demo.csv`: 28 filas, 26 con 0 y 2 con 1. La columna `origen_datos` de esas 28 filas dice «DEMO sintético». No son datos reales.
- **A escala provincial.** `frontend/scripts/simular_provincias.py`, líneas 51–58 (`NO_PROVINCIALES`): «zona inundable» se declara como «no evaluado a escala provincial». Así consta también en el JSON de salida (`no_evaluado_a_escala_provincial`).
- **Conclusión.** El filtro existe en el código, pero **nunca se evalúa con datos reales**. En el flujo municipal, sin la columna, queda siempre como pendiente. A escala provincial no se calcula.

### 4.2 Fuente oficial

- **Fuente.** Sistema Nacional de Cartografía de Zonas Inundables (SNCZI), del Ministerio para la Transición Ecológica y el Reto Demográfico.
- **Descarga abierta.** Sí. La página `https://www.miteco.gob.es/es/cartografia-y-sig/ide/descargas/agua/zi-lamina.aspx` ofrece seis paquetes en shapefile (ETRS89, con REGCAN95 para Canarias):
  - T=10 años: Península y Baleares.
  - T=50 años: nacional.
  - T=100 años: Península y Baleares, y Canarias.
  - T=500 años: Península y Baleares, y Canarias.
  - Tamaños: 834 MB (T=10), 504 MB (T=50), 0,98 GB (T=100 Península y Baleares), 3,35 MB (T=100 Canarias), 9,72 MB (T=500 Península y Baleares), 3,33 MB (T=500 Canarias). Fecha de actualización de los datos: 01/06/2026. Escala 1:25.000.
- **Licencia.** La misma página dice: «Esta información se puede usar de modo libre y gratuito», con atribución «Fuente: «© Ministerio para la Transición Ecológica y el Reto Demográfico»».
- **Limitación de cobertura.** Según la misma página, los paquetes cubren entre el 26,9 % y el 36,2 % de los cauces principales (entre el 2,9 % y el 4,7 % de los cauces del mapa base BCN25). El mapa no es exhaustivo.
- **Certificado SSL.** La documentación del repositorio dice que el servicio WMS (`wms.mapama.gob.es`) tiene el certificado roto. No se ha probado la descarga directa de los shapefile en esta pasada (**PENDIENTE** probar). No desactivar la verificación TLS.
- **Página no válida.** La URL `descargas/agua/zonas-inundables.html` devuelve 404.

### 4.3 Qué hace falta para evaluarlo a escala provincial

1. Descargar el paquete T=100 (Península y Baleares; y Canarias) a Bronze con fecha y hash, y registrarlo en `_registro_descargas.csv` (R-2, R-17).
2. Calcular, por provincia, el porcentaje de superficie en zona T=100 (intersección de polígonos con los de `cpd.fuentes.provincias`), o al menos si la capital cae dentro. Hace falta una dependencia geoespacial (p. ej., `shapely`) que hoy no está en `requirements.txt` (comprobar).
3. Añadir la variable al panel y a `provincias_actual`, con su unidad en el nombre (`pct_superficie_inundable_t100`, R-3, R-5) y su entrada en el diccionario.
4. Decidir el umbral de exclusión (recomendación, no viene de clase) y tratarlo como parámetro a calibrar en `config/settings.yaml` (R-16).
5. Quitar «zona inundable» de `NO_PROVINCIALES` cuando la variable exista, y añadir un test.

---

## 5. Limitaciones y datos que faltan

Qué se ha comprobado de cada dato que falta, propuestas y borradores de solicitud: [propuestas_datos.md](propuestas_datos.md) (30/11/2026).

| Dato | ID en checklist | Estado | Fuente candidata y observación |
|---|---|---|---|
| Cobertura de fibra óptica | E25 | ❌ | Ministerio para la Transformación Digital (ver §3.3). Licencia y fichero provincial **PENDIENTE**. |
| Cobertura 5G | E29 | ❌ | Mismo origen que la fibra. Cifras sin transcribir hasta revisar el documento. |
| Troncales de comunicaciones | E26 | ❌ | OSM u otra fuente pública. No descargado. |
| Distancia a autopistas | E30 | ❌ | OSM (ODbL, ver S13). No descargado. |
| Distancia a puertos | E31 | ❌ | OSM. No descargado. |
| Distancia a aeropuertos | E32 | ❌ | OSM. No descargado. |
| Disponibilidad de parcelas | E35 | ❌ | Sin fuente abierta identificada. |
| Calificación urbanística | E36 | ❌ | Planeamiento municipal. Sin fuente abierta identificada. |
| Calidad del agua | E18 | ❌ | Confederaciones o MITECO. Sin fuente identificada (ver §3.2). |
| Consumo hídrico municipal | E14 | 🟡 | Solo por CCAA (INE 53447). No hay dato municipal abierto. |
| Consumo eléctrico municipal | E8 | 🟡 | Solo por CCAA (REData). Datos de consumo por municipio requieren autorización (Datadis, `fuentes_tiempo_real.md` §3). |
| Zona inundable | E37, P8 | 🟡 | Ver §4. Fuente oficial localizada; no integrada. |
| Precio de suelo industrial | E34 | 🟡 | El boletín del Ministerio es de suelo urbano (50 provincias, §2.2). |
| Red de transporte (nudos) | E9 | 🟡 | Sin provincia el 12 % de los nudos (sobre todo Canarias): usan el dato de su comunidad (`red_provincia.py`). |
| Renta por provincia en 2015–2020 (Álava, Gipuzkoa, Navarra) | — | 🟡 | 144 filas sin dato. Causa **PENDIENTE**. |
| PVPC antes de 2021-06 | — | 🟡 | REData no lo publica. 54 % de nulos en el panel. |
| Paro registrado de diciembre de 2020 | — | 🟡 | No está en el fichero de origen (§2.2). |
| Demanda por CCAA de julio a octubre de 2026 | — | 🟡 | REData sin saldo de intercambios. Provisional (§2.3). |
| Población 2026 | — | 🟡 | El padrón publicado llega a 2025. |
| Calidad de la fuente de embalses (provisional) | B3 | 🟡 | La página de MITECO avisa que los datos son provisionales y sin validar. |
| Licencias de REE, SEPE, EEA, BOE, Ministerio de Transportes, CNMC y AEMET | B1, F1 | 🟡 | **PENDIENTE** de confirmar en su aviso legal o con la entidad. |
| PeeringDB: clave y licencia | E27 | 🟡 | El código no envía clave. Comprobar si la API la exige ya y revisar la política de uso. |
| Open-Meteo: uso no comercial | — | 🟡 | Uso académico. Si el proyecto se comercializa, cambiar de fuente. |

---

## 6. Incidencias detectadas en la documentación (para el agente principal)

No se han modificado `06_Checklist_entrega.md` ni `07_Estado_actual.md`. Estas incidencias deben revisarse:

1. `docs/datos/tablas_api.md` §7.1 dice que el panel tiene 51 columnas y §7.2 que `provincias_actual` tiene 66. Los ficheros actuales tienen 58 y 73.
2. `frontend/public/data/datos.json` está generado el 27/11/2026. Es anterior a esta revisión.
3. El catálogo `datos.json` lista Open-Meteo archivo (`archive-api`) como fuente activa con 11 descargas, pero `tablas_api.md` §2.2 dice que ya no se usa en el refresco.
4. `docs/datos/README.md` marca SNCZI como pendiente por el certificado. Hay una ruta de descarga oficial (§4.2) que hay que probar.
5. `docs/datos/README.md` no lista la reserva de MITECO como fuente con licencia verificada; el aviso sí remite a la Ley 37/2007.
6. `docs/datos/README.md` describe la caché de SEPE con los ficheros 2023–2026, pero `data/raw/api/sepe/` tiene los años de 2015 a 2026.

Pendiente de la checklist: F1 (este informe cierra la parte de fuentes; falta verificar las licencias marcadas PENDIENTE), B1 (AEMET y CCHH justificadas; CNMC abierta), E37 y P8 (fuente localizada; falta la integración).
