import type { Prediccion } from "../data/prediccion";
import type { EvaluacionModelo, Previsiones } from "../data/previsiones";
import { num } from "../format";
import { idiomaActivo, t, td } from "../i18n";
import { conGlosario, nombreModelo, textoLegible } from "./Glosario";

const formulaWape = () => t("WAPE = 100 × Σ |real − previsto| ÷ Σ |real|", "WAPE = 100 × Σ |actual − forecast| ÷ Σ |actual|");
const formulaClasificacion = () => t(
  "Acierto = 100 × número de clasificaciones correctas ÷ número de casos",
  "Accuracy = 100 × number of correct classifications ÷ number of cases");
/** Sufijo del porcentaje: « %» en español (12 %), «%» pegado en inglés (12%). */
export const sufijoPct = () => (idiomaActivo() === "en" ? "%" : " %");
/** Cifra que ya está en tanto por cien, con su signo: 85 → «85 %» / «85%». */
export const pctN = (valor: number, decimales = 0) => `${num(valor, decimales)}${sufijoPct()}`;
export const porcentaje = (valor: number | null) => valor === null ? "—" : pctN(valor, 1);
/** «CPD Edge» / «Edge data centre»: el tipo de CPD con su palabra. */
export const etiquetaCpd = (nombre: string | undefined) => t(`CPD ${nombre ?? ""}`, `${nombre ? `${td(nombre)} ` : ""}data centre`).trim();
/**
 * Texto de los datos (siempre en español) legible en el idioma activo: primero se busca tal cual y, si no está, tras las
 * correcciones de `textoLegible` (que solo valen para español).
 */
export function legible(texto: string): string {
  const traducido = td(texto);
  return traducido !== texto ? traducido : td(textoLegible(texto));
}
/** Qué hace cada candidato de los backtestings (nombres de cpd.modelos). */
export const METODOS: Record<string, string> = {
  get estructural_demanda() { return t("Estima el precio a partir del gas, la generación renovable y la demanda eléctrica.", "Estimates the price from gas, renewable generation and electricity demand."); },
  get estructural_gas_tiempo() { return t("Estima el precio a partir del gas y de la generación eólica, solar e hidráulica.", "Estimates the price from gas and wind, solar and hydro generation."); },
  get ets() { return t("Suaviza el nivel, la tendencia y la estacionalidad de la serie histórica.", "Smooths the level, trend and seasonality of the historical series."); },
  get ets_5_anios() { return t("Ajusta el suavizado exponencial a los últimos cinco años.", "Fits exponential smoothing to the last five years."); },
  get ets_5_anios_sin_tendencia() { return t("Ajusta el nivel y la estacionalidad de los últimos cinco años.", "Fits the level and seasonality of the last five years."); },
  get ets_5_anios_log() { return t("Aplica suavizado exponencial al logaritmo de la serie de los últimos cinco años.", "Applies exponential smoothing to the logarithm of the series over the last five years."); },
  get ets_dias_habiles() { return t("Prevé la cifra por día hábil y la multiplica por los días hábiles de cada mes.", "Forecasts the figure per working day and multiplies it by the working days of each month."); },
  get ets_5_anios_sin_tendencia_dias_habiles() { return t("Ajusta la estacionalidad por día hábil en cinco años y vuelve a escalar al mes.", "Fits seasonality per working day over five years and scales it back to the month."); },
  get estacional() { return t("Utiliza el valor del mismo mes del año anterior.", "Uses the value of the same month last year."); },
  get ridge() { return t("Ajusta una regresión regularizada con el historial y el calendario.", "Fits a regularised regression on the history and the calendar."); },
  get ridge_anomalias() { return t("Estima desviaciones respecto al patrón estacional con información de los embalses.", "Estimates deviations from the seasonal pattern using reservoir information."); },
  get anomalia_persistente() { return t("Ajusta el patrón mensual con la desviación reciente y su persistencia.", "Fits the monthly pattern with the recent deviation and its persistence."); },
  get anomalia_por_cuenca() { return t("Ajusta la persistencia de la desviación mensual por cuenca.", "Fits the persistence of the monthly deviation for each basin."); },
  get anomalia_por_provincia() { return t("Ajusta la persistencia de la desviación mensual por provincia.", "Fits the persistence of the monthly deviation for each province."); },
  get anomalia_por_comunidad() { return t("Ajusta la persistencia de la desviación mensual por comunidad.", "Fits the persistence of the monthly deviation for each region."); },
  get climatologia() { return t("Usa el patrón mensual medio del historial.", "Uses the mean monthly pattern of the history."); },
  get tecnologias_hidro_embalses() { return t("Suma las previsiones por tecnología y ajusta la hidráulica con las reservas.", "Adds up the forecasts by technology and adjusts hydro using reservoir levels."); },
  get suma_tecnologias() { return t("Suma las previsiones independientes de cada tecnología renovable.", "Adds up the independent forecasts of each renewable technology."); },
  get holt_amortiguado() { return t("Extrapola una tendencia que pierde peso al avanzar el horizonte.", "Extrapolates a trend that loses weight as the horizon advances."); },
  get tendencia_lineal() { return t("Proyecta mediante una recta ajustada a la serie histórica.", "Projects using a line fitted to the historical series."); },
  get media_10_anios() { return t("Mantiene la media de los últimos diez años.", "Holds the mean of the last ten years."); },
  get media_larga() { return t("Mantiene la media de la serie histórica.", "Holds the mean of the historical series."); },
  get sin_cambio() { return t("Mantiene el último valor anual observado.", "Holds the last observed annual value."); },
};

function diferenciaWape(valor: number | null): string | null {
  return valor === null ? null : `100${sufijoPct()} − ${porcentaje(100 - valor)} = ${porcentaje(valor)}`;
}

/** Aclara la magnitud evaluada en las filas que agregan o encadenan varios cálculos. */
function magnitudEvaluada(modelo: string): string | null {
  if (modelo.startsWith("Precio de la luz") && modelo.includes("media de 12 meses"))
    return t("Se promedian los 12 precios mensuales reales y los 12 previstos antes de medir el error.", "The 12 actual monthly prices and the 12 forecast ones are averaged before measuring the error.");
  if (modelo.startsWith("Precio de la luz"))
    return t("Se compara mes a mes el precio spot nacional observado con el previsto.", "The observed national spot price is compared with the forecast month by month.");
  if (modelo.startsWith("Generación renovable") && modelo.includes("total"))
    return t("Se suman los MWh de 12 meses antes de comparar lo real con lo previsto.", "The MWh of 12 months are added up before comparing actual with forecast.");
  if (modelo.startsWith("Renovables por comunidad"))
    return t("Cuota renovable = 100 × generación renovable ÷ generación total.", "Renewable share = 100 × renewable generation ÷ total generation.");
  if (modelo.startsWith("Reservas de agua") && modelo.includes("media de la década"))
    return t("Se comparan las reservas medias de los 10 años reales y previstos.", "The mean reserves of the 10 actual and forecast years are compared.");
  if (modelo.startsWith("Operación del CPD") && modelo.includes("consumo"))
    return t("Consumo anual (MWh) = potencia TI (MW) × factor de carga × PUE estimado con la temperatura × horas del año.", "Annual consumption (MWh) = IT power (MW) × load factor × PUE estimated from temperature × hours in the year.");
  if (modelo.startsWith("Operación del CPD") && modelo.includes("emisiones"))
    return t("Emisiones = consumo × fracción no renovable × factor de emisión.", "Emissions = consumption × non-renewable fraction × emission factor.");
  if (modelo.startsWith("Impacto eléctrico local"))
    return t("Impacto = 100 × consumo del CPD ÷ demanda eléctrica de su comunidad.", "Impact = 100 × data-centre consumption ÷ the region's electricity demand.");
  if (modelo.startsWith("Atracción empresarial") && modelo.includes("total anual"))
    return t("Se suman las constituciones de sociedades de los 12 meses antes de medir el error.", "The companies incorporated over the 12 months are added up before measuring the error.");
  if (modelo.startsWith("Presencia actual de CPD") || modelo.startsWith("Probabilidad de CPD"))
    return t("Se evalúa si la provincia ya tiene un CPD. Cada pliegue deja una comunidad autónoma completa fuera.", "It assesses whether the province already has a data centre. Each fold leaves a whole region out.");
  if (modelo.startsWith("Riesgo sísmico"))
    return t("La etiqueta indica si se registró al menos un terremoto de magnitud 3 o superior al año siguiente.", "The label shows whether at least one earthquake of magnitude 3 or more was recorded the following year.");
  return null;
}

/** Qué se mide en una fila de evaluación y cómo sale su acierto, con sus cifras (sin el método). */
export function NotasEvaluacion({ fila, previsiones, prediccion, conFormula = true }: {
  fila: EvaluacionModelo; previsiones: Previsiones; prediccion: Prediccion | undefined; conFormula?: boolean;
}) {
  const wape = /WAPE/i.test(fila.definicion ?? "");
  const clasificacion = /accuracy/i.test(fila.definicion ?? "");
  const temperatura = fila.modelo.startsWith("Temperatura");
  const magnitud = magnitudEvaluada(fila.modelo);
  const precio = fila.modelo.startsWith("Precio de la luz") ? previsiones.precio : null;
  const tempCorta = temperatura && fila.modelo.includes("a 1 año") ? previsiones.temperatura.values().next().value : undefined;
  const tempLarga = temperatura && fila.modelo.includes("a 10 años") ? previsiones.medioPlazo.values().next().value : undefined;
  const clasificador = esClasificadorCpd(fila.modelo) ? prediccion?.modelos?.prob_cpd : undefined;
  return (
    <>
      {magnitud && <p>{conGlosario(magnitud)}</p>}
      {fila.definicion && <p>{t("Evaluación", "Evaluation")} · {conGlosario(legible(fila.definicion))}</p>}
      {wape && (
        <>
          {conFormula && <p className="modelo-formula">{formulaWape()}</p>}
          <dl className="modelo-operaciones">
            {fila.aciertoValidacion !== null && <div><dt>{t("Validación", "Validation")}</dt><dd>{diferenciaWape(fila.aciertoValidacion)}</dd></div>}
            {fila.aciertoTest !== null && <div><dt>{t("Prueba", "Test")}</dt><dd>{diferenciaWape(fila.aciertoTest)}</dd></div>}
          </dl>
        </>
      )}
      {clasificacion && conFormula && <p className="modelo-formula">{formulaClasificacion()}</p>}
      {precio?.errorTest != null && fila.modelo.includes("a 1 año") && (
        <p>{conGlosario(t("MAE mensual en la evaluación retrospectiva", "Monthly MAE in the backtest"))} · <strong>{num(precio.errorTest, 1)} €/MWh</strong>.</p>
      )}
      {temperatura && <p>{conGlosario(t("El 100 − WAPE en °C depende de la escala. El MAE mide el error en grados.", "The 100 − WAPE in °C depends on the scale. The MAE measures the error in degrees."))}</p>}
      {tempCorta?.errorTest != null && <p>{conGlosario(t("MAE en prueba", "MAE in the test"))} · <strong>{num(tempCorta.errorTest, 2)} °C</strong> {t("al mes", "per month")}.</p>}
      {tempLarga?.maeTemperaturaFinal != null && (
        <p>{conGlosario(t("Décimo año de prueba · MAE", "Tenth test year · MAE"))} <strong>{num(tempLarga.maeTemperaturaFinal, 2)} °C</strong>
          {tempLarga.coberturaTemperaturaFinalPct != null && <> · {conGlosario(t("cobertura observada", "observed coverage"))} {t("de la banda", "of the band")} <strong>{porcentaje(tempLarga.coberturaTemperaturaFinalPct)}</strong></>}.</p>
      )}
      {clasificador?.roc_auc != null && <p>{conGlosario(t("ROC-AUC con validación geográfica", "ROC-AUC with geographic validation"))} · <strong>{num(clasificador.roc_auc, 3)}</strong>.</p>}
      {fila.aciertoTest === null && <p>{t("No hay un resultado de prueba separado publicado.", "No separate test result has been published.")}</p>}
    </>
  );
}

/** La fila de la probabilidad de CPD (nombre actual y el de versiones anteriores). */
const esClasificadorCpd = (modelo: string) => modelo.startsWith("Presencia actual de CPD") || modelo.startsWith("Probabilidad de CPD");

function DetalleEvaluacion({ fila, previsiones, prediccion }: {
  fila: EvaluacionModelo; previsiones: Previsiones; prediccion: Prediccion | undefined;
}) {
  const clasificador = esClasificadorCpd(fila.modelo) ? prediccion?.modelos?.prob_cpd : undefined;
  const metodo = fila.metodo?.nombre ?? clasificador?.modelo;
  const miembros = fila.metodo?.miembros ?? [];
  const combinado = metodo === "combinacion" && miembros.length > 0;
  const nombre = (id: string) => conGlosario(td(nombreModelo(id, previsiones.nombresModelo)));
  return (
    <div className="modelo-detalle">
      {combinado ? (
        <>
          <p><strong>{conGlosario(t("Previsión combinada", "Blended forecast"))}</strong> = {t(`suma de las ${miembros.length} previsiones ÷ ${miembros.length}`, `sum of the ${miembros.length} forecasts ÷ ${miembros.length}`)}.</p>
          <ul className="modelo-metodos">
            {miembros.map((id) => (
              <li key={id}><strong>{nombre(id)}</strong>{METODOS[id] && <> · {conGlosario(METODOS[id])}</>}</li>
            ))}
          </ul>
        </>
      ) : metodo && <p>{t("Método elegido", "Chosen method")} <strong>{nombre(metodo)}</strong>{METODOS[metodo] && <> · {conGlosario(METODOS[metodo])}</>}</p>}
      <NotasEvaluacion fila={fila} previsiones={previsiones} prediccion={prediccion} />
    </div>
  );
}

/** Resultados de prueba del modelo completo. Las salidas del territorio se muestran en su ficha. */
export function EvaluacionesModelos({ filas, previsiones, prediccion }: {
  filas: EvaluacionModelo[]; previsiones: Previsiones; prediccion?: Prediccion;
}) {
  if (!filas.length) return null;
  return (
    <>
      <div className="modelo-columnas modelo-cabecera" aria-hidden="true">
        <span>{t("Modelo", "Model")}</span><span>{t("Validación", "Validation")}</span><span>{t("Prueba", "Test")}</span>
      </div>
      {filas.map((fila) => (
        <details className="modelo-fila" key={fila.modelo}>
          <summary className="modelo-columnas">
            <span className="modelo-nombre">{legible(fila.modelo)}<small>{td(fila.estado)}</small></span>
            <span className="modelo-cifra"><span className="sr-only">{t("Validación", "Validation")} </span>{porcentaje(fila.aciertoValidacion)}</span>
            <span className="modelo-cifra"><span className="sr-only">{t("Prueba", "Test")} </span>{porcentaje(fila.aciertoTest)}</span>
          </summary>
          <DetalleEvaluacion fila={fila} previsiones={previsiones} prediccion={prediccion} />
        </details>
      ))}
    </>
  );
}

