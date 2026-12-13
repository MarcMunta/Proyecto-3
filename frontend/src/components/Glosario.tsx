/**
 * Glosario: explica los términos técnicos al pasar el ratón, al tocarlos o al llegar con el teclado.
 *
 * `conGlosario(texto)` marca la primera aparición de cada término de un texto; `GlosarioFlotante` (uno en toda la
 * aplicación) dibuja la explicación junto al término, dentro de la pantalla. También da nombres legibles a los
 * identificadores internos de los modelos («ets_5_anios_dias_habiles» → «ETS de 5 años…»).
 */
import { useEffect, useState, type ReactNode } from "react";
import { idiomaActivo, t, td } from "../i18n";

/** Definición de un término en los dos idiomas; `patron` reconoce el término en español y, si hace falta, en inglés. */
interface Entrada { patron: string; readonly definicion: string }

/**
 * [patrón en español, patrón extra en inglés (o ""), definición en español, definición en inglés].
 * Los patrones son expresiones regulares sin anclas, sensibles a mayúsculas. Se buscan los dos idiomas a la vez:
 * los textos que llegan de los datos pueden estar en cualquiera de los dos.
 */
const DEFINICIONES: [string, string, string, string][] = [
  // Errores y aciertos
  ["WAPE", "", "Error porcentual absoluto ponderado: suma de los errores (sin signo) dividida entre la suma de los valores reales. Un WAPE del 10 % es un acierto del 90 % (acierto = 100 − WAPE).",
    "Weighted absolute percentage error: the sum of the errors (unsigned) divided by the sum of the actual values. A WAPE of 10% is an accuracy of 90% (accuracy = 100 − WAPE)."],
  ["MAPE", "", "Error porcentual absoluto medio: el error de cada mes en % del valor real, promediado.",
    "Mean absolute percentage error: the error of each month as a % of the actual value, averaged."],
  ["MAE", "", "Error absoluto medio: cuánto se equivoca de media la previsión, en las mismas unidades que el dato (€/MWh, °C…).",
    "Mean absolute error: how far off the forecast is on average, in the same units as the data (€/MWh, °C…)."],
  ["ROC-AUC", "", "Capacidad de un clasificador para separar los dos grupos (provincias con y sin CPD): 0,5 es como tirar una moneda y 1 es perfecto.",
    "How well a classifier separates the two groups (provinces with and without a data centre): 0.5 is a coin toss and 1 is perfect."],
  ["[Ll]og-loss", "", "Pérdida logarítmica: castiga las probabilidades muy seguras que fallan. Cuanto más baja, mejor.",
    "Logarithmic loss: it punishes confident probabilities that turn out wrong. The lower, the better."],
  ["[Aa]ccuracy", "", "Acierto de un clasificador: porcentaje de casos bien clasificados.",
    "Accuracy of a classifier: the percentage of cases classified correctly."],
  ["[Bb]acktesting", "", "Prueba retrospectiva: se hace como si se previera desde fechas pasadas y se compara con lo que pasó de verdad.",
    "Retrospective test: forecasts are made as if from past dates and compared with what really happened."],
  ["[Vv]alidación", "[Vv]alidation", "Periodo de datos con el que se comparan los candidatos y se elige el modelo.",
    "Period of data used to compare the candidates and choose the model."],
  ["[Pp]rueba", "[Tt]est", "Periodo final que no se usó para elegir el modelo: mide el acierto real, como si fuera el futuro.",
    "Final period that was not used to choose the model: it measures real accuracy, as if it were the future."],
  // Significancia y regresión (cpd.modelos.significancia)
  ["p-valor|p =", "p-value", "Probabilidad de ver una diferencia así (o mayor) solo por azar, si en realidad no la hubiera. Por debajo de 0,05 (5 %) se dice que es significativa: es difícil que sea casualidad.",
    "Probability of seeing a difference like this (or larger) by chance alone, if there were really none. Below 0.05 (5%) it is called significant: it is hard for it to be a coincidence."],
  ["[Ss]ignificativ[ao]s?", "[Ss]ignificant(?:ly)?|[Ss]ignificance", "Que el p-valor es menor que 0,05: la diferencia o la relación es difícil de explicar por azar. No dice si es grande, solo que es real.",
    "The p-value is below 0.05: the difference or relationship is hard to explain by chance. It does not say whether it is large, only that it is real."],
  ["Diebold-Mariano", "", "Contraste que compara los errores de dos previsiones en las mismas fechas y dice si uno acierta más que el otro por algo más que azar. Aquí, con la corrección para pocas fechas (HLN) y para previsiones que se solapan.",
    "Test that compares the errors of two forecasts on the same dates and says whether one is more accurate than the other by more than chance. Here, with the correction for few dates (HLN) and for overlapping forecasts."],
  ["Mann-Whitney", "", "Contraste que comprueba si los casos positivos (provincias con CPD, años con terremotos) reciben probabilidades más altas que los negativos: equivale a contrastar que el ROC-AUC es mayor que 0,5 (el azar).",
    "Test that checks whether the positive cases (provinces with a data centre, years with earthquakes) get higher probabilities than the negative ones: it is the same as testing that the ROC-AUC is above 0.5 (chance)."],
  ["[Rr]eferencia ingenua", "[Nn]aive (?:reference|benchmark|baseline)", "Modelo mínimo con el que se compara: repetir el mismo mes del año anterior, el último valor o la media. Un modelo útil tiene que acertar más que él.",
    "Minimal model used for comparison: repeat the same month of the previous year, the last value or the mean. A useful model has to beat it."],
  ["[Rr]egresión lineal", "[Ll]inear regression", "Recta que mejor resume cómo cambia una cifra (aquí, el VAN) cuando cambia otra (la salida del modelo), ajustada por mínimos cuadrados.",
    "The straight line that best summarises how one figure (here, the NPV) changes when another (the model output) changes, fitted by least squares."],
  ["R²", "", "Parte de las diferencias de VAN entre provincias que explica la recta (de 0 a 1). 0,8 = el 80 %.",
    "Share of the NPV differences between provinces that the line explains (from 0 to 1). 0.8 = 80%."],
  ["IC 95 %", "95 ?% (?:CI|confidence interval)", "Intervalo de confianza al 95 %: rango de pendientes compatibles con los datos. Si no incluye el 0, la relación es significativa.",
    "95% confidence interval: the range of slopes compatible with the data. If it does not include 0, the relationship is significant."],
  ["intervalo 10-90 %|banda", "10-90 ?% (?:interval|range|band)|[Bb]and", "Rango en el que el modelo espera el valor real 8 de cada 10 veces (del percentil 10 al 90).",
    "Range in which the model expects the actual value 8 times out of 10 (from the 10th to the 90th percentile)."],
  ["[Cc]obertura observada", "[Oo]bserved coverage", "Porcentaje de veces que el valor real cayó dentro de la banda prevista.",
    "Percentage of times the actual value fell inside the forecast band."],
  // Métodos de previsión
  ["Holt-Winters|Holt", "", "Suavizado exponencial con nivel, tendencia y estacionalidad (el patrón que se repite cada año).",
    "Exponential smoothing with level, trend and seasonality (the pattern that repeats every year)."],
  ["ETS", "", "Suavizado exponencial (Error, Tendencia, Estacionalidad): prevé con medias que dan más peso a los meses recientes y separa el nivel, la tendencia y el patrón de cada año.",
    "Exponential smoothing (Error, Trend, Seasonality): it forecasts with averages that give more weight to recent months and separates the level, the trend and the yearly pattern."],
  ["[Tt]endencia amortiguada", "[Dd]amped trend", "La tendencia se va aplanando con el tiempo para no extrapolar subidas o bajadas sin límite.",
    "The trend flattens out over time so that rises or falls are not extrapolated without limit."],
  ["[Nn]aive", "", "Modelo de referencia: repite el último valor. Sirve para comprobar que un modelo aporta algo.",
    "Reference model: it repeats the last value. It is used to check that a model adds something."],
  ["[Bb]aseline", "", "Modelo de referencia muy simple con el que se compara si los demás aportan algo.",
    "Very simple reference model used to check whether the others add anything."],
  ["[Cc]limatología", "[Cc]limatology", "Media de cada mes en los años anteriores (lo «normal» para ese mes).",
    "Average of each month over the previous years (what is “normal” for that month)."],
  ["[Aa]nomalía persistente|[Aa]nomalías?", "[Pp]ersistent anomal(?:y|ies)|[Aa]nomal(?:y|ies)", "Diferencia entre el valor de un mes y lo normal para ese mes. «Persistente»: parte de esa diferencia se mantiene en los meses siguientes.",
    "Difference between the value of a month and what is normal for that month. “Persistent”: part of that difference carries over into the following months."],
  ["φ", "", "Persistencia: qué parte de la desviación de este mes sigue el mes siguiente (0 = nada, 1 = toda).",
    "Persistence: how much of this month's deviation carries over into the next month (0 = none, 1 = all)."],
  ["[Dd]ía hábil|días hábiles", "(?:[Ww]orking|[Bb]usiness) days?", "Se prevé la cifra por día laborable y se multiplica por los días laborables de cada mes, porque no todos los meses tienen los mismos.",
    "The figure is forecast per working day and multiplied by the working days of each month, because not every month has the same number."],
  ["[Cc]ombinación de los 3 mejores( modelos)?|[Cc]ombinación", "[Cc]ombination of the (?:3|three) best(?: models)?|[Cc]ombination", "Media de las previsiones de varios modelos: suele fallar menos que cada uno por separado.",
    "Average of the forecasts of several models: it usually misses less than each one on its own."],
  ["[Rr]idge", "", "Regresión lineal con una penalización que evita coeficientes extremos (aprendizaje automático sencillo).",
    "Linear regression with a penalty that avoids extreme coefficients (simple machine learning)."],
  ["[Rr]andom forest", "", "Muchos árboles de decisión que votan; capta relaciones no lineales entre variables.",
    "Many decision trees that vote; it captures non-linear relationships between variables."],
  ["[Gg]radient boosting", "", "Árboles de decisión encadenados: cada uno corrige los errores del anterior.",
    "Chained decision trees: each one corrects the errors of the previous one."],
  ["[Rr]egresión logística|[Ll]ogística", "[Ll]ogistic(?: regression)?", "Modelo que da una probabilidad entre 0 y 1 (aquí, de que una provincia tenga ya un CPD).",
    "Model that gives a probability between 0 and 1 (here, that a province already has a data centre)."],
  ["[Tt]arget encoding", "", "Sustituye la comunidad autónoma por la media de lo que se quiere predecir en esa comunidad.",
    "Replaces the region with the average of what is being predicted in that region."],
  ["[Ff]requency encoding", "", "Sustituye la comunidad autónoma por el número de veces que aparece en los datos.",
    "Replaces the region with the number of times it appears in the data."],
  ["[Ww]insorizing", "[Ww]insori[sz]ing", "Recorta los valores extremos a los percentiles 1 y 99 para que no dominen el modelo.",
    "Clips extreme values to the 1st and 99th percentiles so that they do not dominate the model."],
  ["ML", "", "Aprendizaje automático (machine learning): el modelo aprende la relación a partir de los datos.",
    "Machine learning: the model learns the relationship from the data."],
  ["[Ff]eatures", "", "Variables de entrada que usa el modelo para predecir.",
    "Input variables the model uses to predict."],
  ["[Pp]ercentiles?", "", "Valor por debajo del cual queda un porcentaje de los datos (el percentil 90 deja debajo el 90 %).",
    "Value below which a percentage of the data falls (the 90th percentile has 90% below it)."],
  ["[Cc]orrelación de Spearman|Spearman", "Spearman(?:'s)? correlation", "Compara el orden de dos listas: 1 = mismo orden, 0 = sin relación, −1 = orden inverso.",
    "Compares the order of two lists: 1 = same order, 0 = no relationship, −1 = reverse order."],
  ["[Aa]blación", "[Aa]blation", "Repetir todo el cálculo quitando una sola pieza para ver cuánto cambia el resultado.",
    "Repeating the whole calculation with one piece removed to see how much the result changes."],
  // CPD, energía y dinero
  ["PUE", "", "Eficiencia energética del CPD: energía total ÷ energía de los servidores. 1,0 sería perfecto; 1,45 significa un 45 % más para refrigeración y pérdidas. El mapa parte de 1,45 en edge y colocation, y de 1,11 en hiperescala e IA (lo que publican los operadores).",
    "Energy efficiency of the data centre: total energy ÷ server energy. 1.0 would be perfect; 1.45 means 45% extra for cooling and losses. The map starts from 1.45 for edge and colocation, and from 1.11 for hyperscale and AI (what operators publish)."],
  ["[Ff]ree cooling", "", "Enfriar con el aire exterior, sin compresores. Aquí se cuentan las horas del año por debajo de 18 °C.",
    "Cooling with outside air, without compressors. Here we count the hours of the year below 18 °C."],
  ["VAN", "NPV", "Valor actual neto: lo que vale hoy todo el dinero que entra y sale durante 20 años (descontado al 7 % anual), menos la inversión. Positivo = rentable.",
    "Net present value: what all the money coming in and going out over 20 years is worth today (discounted at 7% a year), minus the investment. Positive = profitable."],
  ["ROI", "", "Retorno de la inversión: (suma de los flujos de caja − inversión) ÷ inversión.",
    "Return on investment: (sum of the cash flows − investment) ÷ investment."],
  ["CAPEX", "", "Inversión inicial: obra, equipos e instalaciones.",
    "Initial investment: construction, equipment and installations."],
  ["OPEX", "", "Coste de cada año: electricidad, personal, mantenimiento, agua e impuestos.",
    "Cost of each year: electricity, staff, maintenance, water and taxes."],
  ["[Pp]recio de equilibrio", "[Bb]reak-even price", "Precio de la luz con el que el VAN queda en cero: por encima, el CPD pierde dinero.",
    "Electricity price at which the NPV is zero: above it, the data centre loses money."],
  ["[Ff]lujo de caja", "[Cc]ash flow", "Dinero que entra menos dinero que sale en un año.",
    "Money coming in minus money going out in a year."],
  ["[Ii]doneidad", "[Ss]uitability", "Nota de 0 a 100 de la que sale la clase: mezcla la demanda de clientes (población) y la viabilidad técnica, con pesos distintos para cada tipo de CPD.",
    "Score from 0 to 100 that the class comes from: it mixes customer demand (population) and technical feasibility, with different weights for each type of data centre."],
  ["[Vv]iabilidad técnica", "[Tt]echnical feasibility", "Nota de 0 a 100: media ponderada de 8 bloques (energía, agua, conectividad, costes, riesgos, suelo, mercado e impacto).",
    "Score from 0 to 100: weighted average of 8 blocks (energy, water, connectivity, costs, risks, land, market and impact)."],
  ["[Ee]strés hídrico", "[Ww]ater stress", "Presión sobre el agua disponible, de 0 (sin presión) a 1 (máxima); por encima de 0,7 es alto. Fuente: WRI Aqueduct.",
    "Pressure on the available water, from 0 (none) to 1 (maximum); above 0.7 is high. Source: WRI Aqueduct."],
  ["IXP", "", "Punto neutro de intercambio de internet, donde se conectan las redes. Cuanto más cerca, menos latencia.",
    "Internet exchange point, where networks connect. The closer, the lower the latency."],
  ["RTT|[Ll]atencia", "[Ll]atency", "Tiempo que tarda un dato en ir y volver, en milisegundos. Cuanto menos, mejor para los clientes.",
    "Time a piece of data takes to go and come back, in milliseconds. The lower, the better for customers."],
  ["[Ss]pot", "", "Precio de la luz del mercado diario (OMIE), que cambia cada 15 minutos.",
    "Electricity price of the day-ahead market (OMIE), which changes every 15 minutes."],
  ["OMIE", "", "Operador del mercado ibérico de electricidad: publica el precio de la luz de cada día.",
    "Iberian electricity market operator: it publishes the electricity price of each day."],
  ["MIBGAS", "", "Mercado ibérico del gas: su precio pesa en el de la luz.",
    "Iberian gas market: its price weighs on the electricity price."],
  ["NCSE-02", "", "Norma de construcción sismorresistente española: da la aceleración sísmica de cada municipio.",
    "Spanish earthquake-resistant construction code: it gives the seismic acceleration of each municipality."],
  ["Red Natura 2000", "", "Red europea de espacios naturales protegidos: limita dónde se puede construir.",
    "European network of protected natural areas: it limits where building is allowed."],
  // Datos
  ["Bronze", "", "Capa de datos originales, tal como llegan de cada fuente, sin tocar.",
    "Layer of original data, exactly as it arrives from each source, untouched."],
  ["Silver", "", "Capa de datos limpios: tipos correctos, validados y sin duplicados, una tabla por fuente.",
    "Layer of clean data: correct types, validated and without duplicates, one table per source."],
  ["Gold", "", "Capa de datos listos para usar: tablas agregadas para los modelos y para esta web.",
    "Layer of ready-to-use data: aggregated tables for the models and for this website."],
  ["[Ww]atermark", "", "Fecha del último dato que tiene una tabla: sirve para saber si está al día.",
    "Date of the latest data in a table: it shows whether the table is up to date."],
  ["Parquet", "", "Formato de fichero por columnas y comprimido: ocupa menos que un CSV y se lee más rápido.",
    "Columnar, compressed file format: it takes up less space than a CSV and reads faster."],
  ["DuckDB", "", "Base de datos analítica que se guarda en un único fichero y consulta tablas grandes muy rápido.",
    "Analytical database stored in a single file that queries large tables very quickly."],
  ["[Mm]odelo en estrella", "[Ss]tar (?:schema|model)", "Organización de un almacén de datos: una tabla central de hechos (cifras) rodeada de tablas de dimensiones (provincia, fecha…).",
    "Layout of a data warehouse: a central fact table (figures) surrounded by dimension tables (province, date…)."],
];

const ENTRADAS: Entrada[] = DEFINICIONES.map(([es, en, defEs, defEn]) => ({
  patron: en ? `${es}|${en}` : es,
  get definicion() { return t(defEs, defEn); },
}));

const COMPILADAS = ENTRADAS.map((e) => ({ entrada: e, patron: e.patron, re: new RegExp(`^(?:${e.patron})$`, "u") }));
const TODAS = new RegExp(`(?<![\\p{L}\\p{N}_-])(?:${ENTRADAS.map((e) => e.patron).join("|")})(?![\\p{L}\\p{N}_])`, "gu");

/** Explicación de un término del glosario (o undefined si no está). */
export function definicionDe(termino: string): string | undefined {
  return COMPILADAS.find((e) => e.re.test(termino))?.entrada.definicion;
}

/** Término con su explicación al pasar el ratón, al tocarlo o al enfocarlo (ver `GlosarioFlotante`). */
export function Termino({ definicion, children }: { definicion: string; children: ReactNode }) {
  return (
    <span className="termino" tabIndex={0} data-definicion={definicion} aria-describedby="glosario-tip">
      {children}
    </span>
  );
}

/** Marca en un texto la primera aparición de cada término del glosario. */
export function conGlosario(texto: string | null | undefined): ReactNode {
  if (!texto) return texto ?? null;
  const partes: ReactNode[] = [];
  const vistos = new Set<string>();
  let ultimo = 0;
  for (const m of texto.matchAll(TODAS)) {
    const entrada = COMPILADAS.find((e) => e.re.test(m[0]));
    const inicio = m.index ?? 0;
    if (!entrada || vistos.has(entrada.patron)) continue;
    vistos.add(entrada.patron);
    partes.push(texto.slice(ultimo, inicio));
    partes.push(<Termino key={inicio} definicion={entrada.entrada.definicion}>{m[0]}</Termino>);
    ultimo = inicio + m[0].length;
  }
  if (!partes.length) return texto;
  partes.push(texto.slice(ultimo));
  return <>{partes}</>;
}

/**
 * Correcciones de los textos que llegan de la instantánea de modelos. En español: inglés o siglas sin explicar.
 * En inglés: se traduce lo que venga en español de los datos y solo se quitan los identificadores internos.
 */
export function textoLegible(texto: string): string {
  const limpio = (x: string) => x.replace(/\s*\([a-z]+(?:_[a-z0-9]+)+\)/g, "");
  if (idiomaActivo() === "en") return limpio(td(texto)).replace(/\bCCAA\b/g, "region");
  return limpio(texto)
    .replace(/\baccuracy\b/gi, "acierto")
    .replace(/\btest\b/g, "prueba")
    .replace(/\bCCAA\b/g, "comunidad autónoma");
}

/** Palabras sueltas de los identificadores internos, en inglés. */
const PALABRAS_EN: Record<string, string> = {
  anios: "years", anio: "year", dias: "days", habiles: "working", ets: "ETS", ml: "ML", ccaa: "region", sin: "without", con: "with",
  tendencia: "trend", amortiguada: "damped", amortiguado: "damped", anomalia: "anomaly", anomalias: "anomalies",
  persistente: "persistent", por: "by", comunidad: "region", cuenca: "basin", provincia: "province", climatologia: "climatology",
  estacional: "seasonal", logistica: "logistic", poblacion: "population", polinomica: "polynomial", frecuencia: "frequency",
  media: "mean", larga: "long", lineal: "linear", solo: "only", demanda: "demand", estructural: "structural", ultimo: "last",
  mayoritaria: "majority", combinacion: "combination", persistencia: "persistence", deriva: "drift", bosque: "forest",
  cambio: "change", gas: "gas", tiempo: "weather", futuros: "futures", suma: "sum", tecnologias: "technologies",
};

/** Nombre legible de un candidato a partir de su identificador interno. */
export function nombreModelo(id: string, nombres?: Record<string, string>): string {
  if (idiomaActivo() === "en") {
    if (nombres?.[id]) return td(nombres[id]!);
    const texto = id
      .replace(/_/g, " ")
      .replace(/\bdias habiles\b/g, "working days")
      .split(" ")
      .map((p) => PALABRAS_EN[p] ?? p)
      .join(" ");
    return texto.charAt(0).toUpperCase() + texto.slice(1);
  }
  if (nombres?.[id]) return nombres[id]!;
  const texto = id
    .replace(/_/g, " ")
    .replace(/\banios\b/g, "años")
    .replace(/\banio\b/g, "año")
    .replace(/\bdias\b/g, "días")
    .replace(/\bhabiles\b/g, "hábiles")
    .replace(/\bets\b/g, "ETS")
    .replace(/\bml\b/g, "ML")
    .replace(/\bccaa\b/g, "comunidad autónoma");
  return texto.charAt(0).toUpperCase() + texto.slice(1);
}

interface Tip { texto: string; x: number; y: number; arriba: boolean }
const ANCHO_TIP = 320;

/** La explicación flotante: una para toda la web, colocada junto al término y siempre dentro de la pantalla. */
export function GlosarioFlotante() {
  const [tip, setTip] = useState<Tip | null>(null);
  useEffect(() => {
    const termino = (e: Event) => (e.target instanceof Element ? e.target.closest<HTMLElement>("[data-definicion]") : null);
    const mostrar = (e: Event) => {
      const el = termino(e);
      if (!el) return;
      const r = el.getBoundingClientRect();
      const ancho = Math.min(ANCHO_TIP, window.innerWidth - 16);
      const x = Math.min(Math.max(8, r.left + r.width / 2 - ancho / 2), window.innerWidth - ancho - 8);
      const arriba = r.bottom + 140 > window.innerHeight;
      setTip({ texto: el.dataset.definicion ?? "", x, y: arriba ? r.top - 8 : r.bottom + 8, arriba });
    };
    const ocultar = (e: Event) => { if (termino(e)) setTip(null); };
    const cerrar = () => setTip(null);
    const tecla = (e: KeyboardEvent) => { if (e.key === "Escape") setTip(null); };
    document.addEventListener("pointerover", mostrar);
    document.addEventListener("pointerout", ocultar);
    document.addEventListener("focusin", mostrar);
    document.addEventListener("focusout", ocultar);
    document.addEventListener("keydown", tecla);
    window.addEventListener("scroll", cerrar, true);
    window.addEventListener("resize", cerrar);
    return () => {
      document.removeEventListener("pointerover", mostrar);
      document.removeEventListener("pointerout", ocultar);
      document.removeEventListener("focusin", mostrar);
      document.removeEventListener("focusout", ocultar);
      document.removeEventListener("keydown", tecla);
      window.removeEventListener("scroll", cerrar, true);
      window.removeEventListener("resize", cerrar);
    };
  }, []);
  return (
    <div id="glosario-tip" role="tooltip" className={`glosario-tip${tip ? " visible" : ""}${tip?.arriba ? " arriba" : ""}`}
      style={tip ? { left: tip.x, top: tip.y, width: Math.min(ANCHO_TIP, window.innerWidth - 16) } : undefined}>
      {tip?.texto}
    </div>
  );
}
