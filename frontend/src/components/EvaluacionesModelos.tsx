import type { EvaluacionModelo, Previsiones } from "../data/previsiones";
import { num } from "../format";
import { idiomaActivo, t, td } from "../i18n";
import { conGlosario, nombreModelo, textoLegible } from "./Glosario";

const formulaWape = () => t("WAPE = 100 × Σ |real − previsto| ÷ Σ |real|", "WAPE = 100 × Σ |actual − forecast| ÷ Σ |actual|");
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
  get ets() { return t("Suaviza el nivel, la tendencia y la estacionalidad de la serie histórica.", "Smooths the level, trend and seasonality of the historical series."); },
  get ets_5_anios() { return t("Ajusta el suavizado exponencial a los últimos cinco años.", "Fits exponential smoothing to the last five years."); },
  get ets_5_anios_sin_tendencia() { return t("Ajusta el nivel y la estacionalidad de los últimos cinco años.", "Fits the level and seasonality of the last five years."); },
  get ets_5_anios_log() { return t("Aplica suavizado exponencial al logaritmo de la serie de los últimos cinco años.", "Applies exponential smoothing to the logarithm of the series over the last five years."); },
  get ets_dias_habiles() { return t("Prevé la cifra por día hábil y la multiplica por los días hábiles de cada mes.", "Forecasts the figure per working day and multiplies it by the working days of each month."); },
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
};

function diferenciaWape(valor: number | null): string | null {
  return valor === null ? null : `100${sufijoPct()} − ${porcentaje(100 - valor)} = ${porcentaje(valor)}`;
}

/** Aclara la magnitud evaluada en las filas que agregan o encadenan varios cálculos. */
function magnitudEvaluada(modelo: string): string | null {
  if (modelo.startsWith("Generación renovable") && modelo.includes("total"))
    return t("Se suman los MWh de 12 meses antes de comparar lo real con lo previsto.", "The MWh of 12 months are added up before comparing actual with forecast.");
  if (modelo.startsWith("Operación del CPD") && modelo.includes("consumo"))
    return t("Consumo anual (MWh) = potencia TI (MW) × factor de carga × PUE estimado con la temperatura × horas del año.", "Annual consumption (MWh) = IT power (MW) × load factor × PUE estimated from temperature × hours in the year.");
  return null;
}

/** Qué se mide en una fila de evaluación y cómo sale su acierto, con sus cifras (sin el método). */
export function NotasEvaluacion({ fila, previsiones, conFormula = true }: {
  fila: EvaluacionModelo; previsiones: Previsiones; conFormula?: boolean;
}) {
  const wape = /WAPE/i.test(fila.definicion ?? "");
  const temperatura = fila.modelo.startsWith("Temperatura");
  const magnitud = magnitudEvaluada(fila.modelo);
  const mae = temperatura ? previsiones.temperatura.values().next().value?.errorTest : null;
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
      {temperatura && <p>{conGlosario(t("El 100 − WAPE en °C depende de la escala. El MAE mide el error en grados.", "The 100 − WAPE in °C depends on the scale. The MAE measures the error in degrees."))}</p>}
      {mae != null && <p>{conGlosario(t("MAE en prueba", "MAE in the test"))} · <strong>{num(mae, 2)} °C</strong> {t("al mes", "per month")}.</p>}
      {fila.aciertoTest === null && <p>{t("No hay un resultado de prueba separado publicado.", "No separate test result has been published.")}</p>}
    </>
  );
}

function DetalleEvaluacion({ fila, previsiones }: { fila: EvaluacionModelo; previsiones: Previsiones }) {
  const metodo = fila.metodo?.nombre;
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
      <NotasEvaluacion fila={fila} previsiones={previsiones} />
    </div>
  );
}

/** Resultados de prueba del modelo completo. Las salidas del territorio se muestran en su ficha. */
export function EvaluacionesModelos({ filas, previsiones }: { filas: EvaluacionModelo[]; previsiones: Previsiones }) {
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
          <DetalleEvaluacion fila={fila} previsiones={previsiones} />
        </details>
      ))}
    </>
  );
}

