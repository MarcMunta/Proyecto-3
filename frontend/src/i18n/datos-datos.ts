import type { Diccionario } from "./tipos";

/** Textos de los datos (en español) que se muestran en la zona «datos», con su traducción al inglés. */
const EXACTOS: Record<string, string> = {
  // Fuentes (datos.json): solo se traduce la parte descriptiva; los organismos se quedan en español.
  "Ministerio de Transportes (precios de suelo)": "Ministerio de Transportes (land prices)",
  "INE padrón municipal (29005)": "INE municipal register (29005)",
  "MITECO embalses": "MITECO reservoirs",
  "MITECO estado de las masas de agua (PHC 2022-2027)": "MITECO status of water bodies (PHC 2022-2027)",
  "INE (Tablas Input-Output)": "INE (Input-Output Tables)",
  "Red Eléctrica (capacidad de acceso)": "Red Eléctrica (access capacity)",
  "BOE (NCSE-02, anejo 1)": "BOE (NCSE-02, annex 1)",
  // Naturaleza de la fuente
  "dinámico": "dynamic",
  "estático": "static",
  "semiestático": "semi-static",
  // Acceso
  "API REST JSON, sin clave": "REST JSON API, no key",
  "API REST JSON, sin clave (límite anónimo por minuto)": "REST JSON API, no key (anonymous per-minute limit)",
  "ArcGIS REST, sin clave": "ArcGIS REST, no key",
  "Servicio FDSN JSON, sin clave": "FDSN JSON service, no key",
  "Ficheros CSV anuales (latin-1, ;)": "Annual CSV files (latin-1, ;)",
  "Ficheros XLSX anuales públicos": "Public annual XLSX files",
  "Fichero CSV/XLSX": "CSV/XLSX file",
  "Fichero SHP/CSV": "SHP/CSV file",
  "Overpass API (POST), varios servidores espejo": "Overpass API (POST), several mirror servers",
  "Fichero XLSX en ZIP": "XLSX file in a ZIP",
  "PDF oficial": "Official PDF",
  "Fichero XLS": "XLS file",
  "Fichero XLSX": "XLSX file",
  "Fichero CSV (;)": "CSV file (;)",
  "Fichero CSV": "CSV file",
  "Fichero CSV mensual": "Monthly CSV file",
  "Fichero Access (.mdb) en ZIP": "Access (.mdb) file in a ZIP",
  "Fichero ZIP": "ZIP file",
  // Módulo de código
  "descarga de fichero": "file download",
  "sin catalogar": "uncatalogued",
  "(raíz)": "(root)",
  // Estrategia de caché
  "Bloques de años por provincia; los bloques cerrados no se repiden. 52 provincias en paralelo (4 hilos).":
    "Blocks of years per province; closed blocks are not repeated. 52 provinces in parallel (4 threads).",
  "Caché con TTL de 7 días: dentro de ese plazo no se hace ninguna petición.":
    "Cache with a 7-day TTL: no request is made within that period.",
  "Descarga registrada.": "Download recorded.",
  "Descarga registrada; semanal.": "Download recorded; weekly.",
  "Descarga única registrada.": "Single download recorded.",
  "Descarga única registrada; se reutiliza.": "Single download recorded; reused.",
  "Descarga única registrada; trimestral.": "Single download recorded; quarterly.",
  "Descarga única.": "Single download.",
  "Descarga única; la norma no cambia.": "Single download; the standard does not change.",
  "Se descarga el CSV más reciente.": "The most recent CSV is downloaded.",
  "Un JSON por CCAA y año; los años cerrados se leen de caché y solo se repide el año en curso.":
    "One JSON per region and year; closed years are read from the cache and only the current year is requested again.",
  "Un año por petición; los años cerrados se leen de caché.": "One year per request; closed years are read from the cache.",
  "Un fichero por año; los años cerrados no se vuelven a descargar.": "One file per year; closed years are not downloaded again.",
  "Un fichero por año; solo se repide el año en curso.": "One file per year; only the current year is requested again.",
  "Una consulta por provincia; caché sin caducidad (la red cambia muy poco).":
    "One query per province; cache that never expires (the network changes very little).",
  "Una respuesta por caja geográfica, cacheada sin caducidad.": "One response per bounding box, cached without expiry.",
  "Una tabla por petición, guardada en data/raw/api/ine/.": "One table per request, saved in data/raw/api/ine/.",
  "Varias coordenadas por petición (batching); años cerrados en caché; estado actual en tiempo real.":
    "Several coordinates per request (batching); closed years cached; current state in real time.",
  // Capas del almacén
  "Lo que pasó: descargas originales y respuestas de las APIs tal cual llegaron (JSON, CSV, XLSX, ZIP). Inmutable (R-2); permite reconstruir todo lo demás.":
    "What happened: original downloads and API responses exactly as they arrived (JSON, CSV, XLSX, ZIP). Immutable (R-2); it allows everything else to be rebuilt.",
  "Lo que es correcto: tablas limpias, tipadas, validadas y sin duplicados, una por fuente.":
    "What is correct: clean, typed, validated tables without duplicates, one per source.",
  "Lo que es útil: panel provincia-mes, provincias actual, salidas de los modelos y el almacén DuckDB (modelo en estrella dw y tablas gold del panel de datos).":
    "What is useful: the province-month panel, current provinces, model outputs and the DuckDB warehouse (star schema dw and gold tables of the data panel).",
  // Avisos de la publicación (publicacion.json)
  "Previsiones importadas de la instantánea. La fecha del panel y la del modelo pueden diferir.":
    "Forecasts imported from the snapshot. The panel date and the model date may differ.",
  // Mensajes de carga de la publicación
  "El puntero de publicación no cumple el contrato esperado.": "The publication pointer does not meet the expected contract.",
  "Las provincias no pertenecen a la versión anunciada.": "The provinces do not belong to the announced version.",
  "La publicación versionada no contiene provincias utilizables.": "The versioned publication contains no usable provinces.",
  "No se pudo leer la publicación versionada.": "The versioned publication could not be read.",
  // Motivo añadido al leer una copia de respaldo sin auditoría (prediccion.ts)
  "La copia de respaldo carece de auditoría de filtros.": "The backup copy has no filter audit.",
  // Errores de las APIs en directo (usePolling, redata, openmeteo)
  "sin respuesta de la red": "no response from the network",
  "tiempo de espera agotado": "timed out",
  "REData no devolvió precios spot": "REData returned no spot prices",
  "REData no devolvió demanda real": "REData returned no actual demand",
  "Open-Meteo agotó el tiempo de espera (10 s)": "Open-Meteo timed out (10 s)",
  "Open-Meteo no devolvió datos": "Open-Meteo returned no data",
  // Nombres de los modelos (previsiones.json, fichas_modelos.nombres)
  "Último valor (naive)": "Last value (naive)",
  "Mismo mes del año anterior (estacional)": "Same month of the previous year (seasonal)",
  "Media de los últimos 12 meses (la del simulador)": "Mean of the last 12 months (the one the simulator uses)",
  "ETS (Holt-Winters amortiguado)": "ETS (damped Holt-Winters)",
  "Ridge con gas (ML)": "Ridge with gas (ML)",
  "Mismo mes del año anterior × tendencia": "Same month of the previous year × trend",
  "Combinación de los 3 mejores": "Combination of the 3 best",
  "Climatología (media del mes en los años anteriores)": "Climatology (mean of the month in previous years)",
  "Anomalía persistente (φ común)": "Persistent anomaly (shared φ)",
  "Anomalía persistente (φ de cada cuenca)": "Persistent anomaly (φ of each basin)",
  "Anomalía persistente (φ de cada provincia)": "Persistent anomaly (φ of each province)",
  "Anomalía persistente (φ de cada comunidad)": "Persistent anomaly (φ of each region)",
  "ETS de 5 años con tendencia amortiguada": "5-year ETS with damped trend",
  "ETS de 5 años sin tendencia": "5-year ETS without trend",
  "ETS de 5 años sobre el logaritmo": "5-year ETS on the logarithm",
  "Persistencia (como el año anterior)": "Persistence (same as the previous year)",
  "Ridge sobre anomalías con la reserva de los embalses (ML)": "Ridge on anomalies with reservoir storage (ML)",
  "Suma de tecnologías (ETS de solar, eólica, hidráulica y resto)": "Sum of technologies (ETS for solar, wind, hydro and the rest)",
  "Suma de tecnologías con la hidráulica desde los embalses": "Sum of technologies with hydro from the reservoirs",
  "Precio estructural con el gas y el tiempo previstos": "Structural price with forecast gas and weather",
  "Precio estructural con el gas, el tiempo y la demanda previstos": "Structural price with forecast gas, weather and demand",
  "Futuros del gas (MIBGAS)": "Gas futures (MIBGAS)",
  "Sin cambio (último año)": "No change (last year)",
  "Media de 3 años": "3-year mean",
  "Deriva (cambio medio anual)": "Drift (mean yearly change)",
  "Tendencia lineal": "Linear trend",
  "Holt con tendencia amortiguada": "Holt with damped trend",
  "Media de 10 años": "10-year mean",
  "Media larga (30 años)": "Long mean (30 years)",
  "Tendencia lineal de 30 años": "30-year linear trend",
  "Media de 10 años + tendencia de 30": "10-year mean + 30-year trend",
  "Ridge (ML)": "Ridge (ML)",
  "Gradient boosting (ML)": "Gradient boosting (ML)",
  "Clase mayoritaria (baseline)": "Majority class (baseline)",
  "Logística solo con población (baseline)": "Logistic with population only (baseline)",
  "Logística con todas las features (ML)": "Logistic with all features (ML)",
  "Random forest (ML)": "Random forest (ML)",
  "Logística con winsorizing (percentiles 1-99, ML)": "Logistic with winsorizing (percentiles 1-99, ML)",
  "Logística con población y población² (polinómica)": "Logistic with population and population² (polynomial)",
  "Logística con población y frequency encoding de la comunidad": "Logistic with population and frequency encoding of the region",
  "Logística con población y target encoding de la comunidad": "Logistic with population and target encoding of the region",
};

/** Nombre de una columna del panel que aparece en un aviso de cobertura. */
const COLUMNAS: Record<string, string> = {
  "la demanda eléctrica por comunidad": "electricity demand by region",
  demanda_ccaa_mwh: "electricity demand by region",
  tmedia_mes_c: "monthly mean temperature",
  precio_spot_medio_mes_eur_mwh: "monthly mean spot price",
};

/** Traduce con el diccionario exacto y las reglas de este fichero; si no hay traducción devuelve el texto tal cual. */
function interno(texto: string): string {
  const exacto = EXACTOS[texto];
  if (exacto !== undefined) return exacto;
  for (const [patron, cambio] of REGLAS) {
    const m = texto.match(patron);
    if (m) return cambio(m);
  }
  return texto;
}

const REGLAS: [RegExp, (m: RegExpMatchArray) => string][] = [
  // «Cobertura insuficiente en demanda_ccaa_mwh: 73.7% en 12 meses, 21.1% en el último mes (mínimo 75%)»
  [/^Cobertura insuficiente en (.+?): ([\d.,]+ ?%) en (\d+) meses, ([\d.,]+ ?%) en el último mes \(mínimo ([\d.,]+ ?%)\)$/,
    (m) => `Insufficient coverage in ${COLUMNAS[m[1]!] ?? m[1]}: ${m[2]} over ${m[3]} months, ${m[4]} in the last month (minimum ${m[5]})`],
  // «<mensaje> Se usa la fuente de respaldo.»
  [/^(.+?) Se usa la fuente de respaldo\.$/, (m) => `${interno(m[1]!)} The fallback source is being used.`],
  // «No se pudo cargar data/x.json (404)»
  [/^No se pudo cargar (.+) \((\d+)\)\.?$/, (m) => `Could not load ${m[1]} (${m[2]})`],
  // Errores de las APIs en directo
  [/^REData respondió (\d+)$/, (m) => `REData responded ${m[1]}`],
  [/^Open-Meteo respondió (\d+)$/, (m) => `Open-Meteo responded ${m[1]}`],
  // Nombres de modelos con sufijo: «… , por día hábil»
  [/^(.+), por día hábil$/, (m) => `${interno(m[1]!)}, per working day`],
];

/** Textos de los datos (en español) que se muestran en la zona «datos», con su traducción al inglés. */
export const DATOS_DATOS: Diccionario = {
  exactos: EXACTOS,
  reglas: REGLAS,
};
