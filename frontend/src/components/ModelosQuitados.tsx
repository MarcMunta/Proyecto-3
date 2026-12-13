import { conGlosario } from "./Glosario";
import { num } from "../format";
import { t } from "../i18n";

/** Modelo retirado el 12/12/2026, con la última evidencia medida antes de quitarlo (docs/analisis/seleccion_modelos.md). */
interface Quitado { id: string; nombre: string; motivo: string; ahora: string }

const quitados = (): Quitado[] => [
  {
    id: "demanda_10", nombre: t("Demanda eléctrica a 10 años", "Electricity demand over 10 years"),
    motivo: t(`No superaba a «la demanda no cambia» (p = ${num(0.16, 2)}): publicaba una línea plana.`, `It did not beat “demand does not change” (p = ${num(0.16, 2)}): it published a flat line.`),
    ahora: t("Escenarios con la red ya concedida a grandes consumos.", "Scenarios with the grid access already granted to large loads."),
  },
  {
    id: "medio_plazo", nombre: t("Temperatura y agua a 10 años", "Temperature and water over 10 years"),
    motivo: t(`La temperatura no superaba a «no cambia» (p = ${num(0.38, 2)}) y en el agua no hay años bastantes para comprobarlo.`, `Temperature did not beat “no change” (p = ${num(0.38, 2)}), and for water there are not enough years to check.`),
    ahora: t("Las previsiones a 1 año, que sí se pueden comprobar.", "The 1-year forecasts, which can be checked."),
  },
  {
    id: "precio", nombre: t("Precio de la luz mes a mes a 1 año, dentro del VAN", "Month-by-month electricity price over 1 year, inside the NPV"),
    motivo: t(`Acertaba un ${num(50.4, 1)} % en validación y no superaba a repetir el último precio.`, `It was ${num(50.4, 1)}% accurate in validation and did not beat repeating the last price.`),
    ahora: t("En el VAN, el precio real de 12 meses. El modelo diario se queda fuera del VAN y acierta hasta 7 días vista.", "In the NPV, the actual 12-month price. The daily model stays out of the NPV and works up to 7 days ahead."),
  },
  {
    id: "entradas_precio", nombre: t("Previsión a 1 año del gas y de la producción eólica, solar e hidráulica", "1-year forecast of gas and of wind, solar and hydro output"),
    motivo: t("Solo servían para alimentar el modelo del precio.", "They only fed the price model."),
    ahora: t("El modelo diario usa el gas y el tiempo de cada día, no su previsión.", "The daily model uses each day's gas price and weather, not a forecast of them."),
  },
  {
    id: "prob_cpd", nombre: t("Probabilidad de que una provincia tenga un CPD", "Probability that a province has a data centre"),
    motivo: t("Aprendía de 52 provincias y solo miraba la población. No cambiaba ninguna clase.", "It learned from 52 provinces and only looked at population. It changed no class."),
    ahora: t("El modelo por municipio, que aprende de Europa y se examina con CPD reales.", "The municipality model, which learns from Europe and is tested on real data centres."),
  },
  {
    id: "renovables", nombre: t("Porcentaje renovable a 1 año", "Renewable share over 1 year"),
    motivo: t("Repetía lo que ya da la generación renovable y no cambiaba ninguna clase.", "It repeated what the renewable generation model already gives and changed no class."),
    ahora: t("El porcentaje real de los últimos 12 meses.", "The actual share of the last 12 months."),
  },
  {
    id: "empresas", nombre: t("Sociedades nuevas a 1 año", "New companies over 1 year"),
    motivo: t("Superaba a su referencia, pero no decidía nada: el dato real responde igual.", "It beat its baseline but decided nothing: the actual figure answers just as well."),
    ahora: t("El dato real del INE de los últimos 12 meses.", "The actual INE figure for the last 12 months."),
  },
  {
    id: "impacto_local", nombre: t("Impacto local del CPD", "Local impact of the data centre"),
    motivo: t(`Es una división, no un modelo. Usar previsiones no la mejoraba (p = ${num(0.49, 2)}).`, `It is a division, not a model. Using forecasts did not improve it (p = ${num(0.49, 2)}).`),
    ahora: t("El mismo cálculo con datos reales.", "The same calculation with actual data."),
  },
];

/** Modelos que se quitaron por no aportar nada: por qué, y qué responde ahora a la misma pregunta. */
export function ModelosQuitados() {
  const filas = quitados();
  return (
    <details className="seccion plegable">
      <summary><h3 className="seccion-titulo">{t("Modelos que se han quitado", "Models that were removed")} <span className="h-nota">{num(filas.length)}</span></h3></summary>
      <p className="dato-linea">
        {conGlosario(t("Un modelo se queda si acierta más que su referencia y, además, cambia la clase de alguna provincia o responde a una pregunta que nadie más responde. El precio de la luz a 1 año no lo cumple: se enseña solo para ver dónde está el límite.",
          "A model stays if it is more accurate than its baseline and also changes the class of some province or answers a question that nothing else answers. The 1-year electricity price does not: it is shown only to see where the limit is."))}
      </p>
      <div className="tabla-quitados">
        <table className="datos-tabla">
          <thead><tr>
            <th scope="col">{t("Modelo", "Model")}</th><th scope="col">{t("Por qué sobraba", "Why it was not needed")}</th><th scope="col">{t("Qué hay en su lugar", "What replaces it")}</th>
          </tr></thead>
          <tbody>
            {filas.map((f) => (
              <tr key={f.id}><th scope="row">{f.nombre}</th><td>{conGlosario(f.motivo)}</td><td>{conGlosario(f.ahora)}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}
