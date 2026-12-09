import { useState } from "react";
import type { ClaseRentabilidad, ImportanciaModelo, Prediccion, ProvinciaPrediccion, TipoCpd } from "../data/prediccion";
import type { CandidatoFicha, EvaluacionModelo, FichaModelo, Previsiones, UsoModelo } from "../data/previsiones";
import { ACIERTO_MINIMO } from "../data/previsiones";
import { num } from "../format";
import { idiomaActivo, t, td } from "../i18n";
import { NOMBRE_CLASE } from "../model/colores";
import { IconoClase } from "./IconoClase";
import { anioDe, LineaDatos } from "./Calculos";
import { CandidatosGrafico, SalidaProvincias, seriesModelo } from "./GraficosModelo";
import { ContrasteTarjeta, RegresionVanGrafico } from "./EstadisticaModelo";
import { conGlosario, nombreModelo } from "./Glosario";
import { etiquetaCpd, legible, METODOS, NotasEvaluacion, porcentaje } from "./EvaluacionesModelos";
import { Barra } from "./Piezas";

const PROVINCIAS = 52;
const ORDEN_USO: Record<UsoModelo, number> = { decision: 0, escenario: 1, entrada: 2, contexto: 3, no_usado: 4 };

/** El peor de los aciertos publicados de una fila (validación o prueba); null si no tiene ninguno. */
export function peorAcierto(fila: EvaluacionModelo): number | null {
  const valores = [fila.aciertoValidacion, fila.aciertoTest].filter((v): v is number => v != null);
  return valores.length ? Math.min(...valores) : null;
}

/** Tipo de CPD activo en el mapa (el elegido o, si no, el de por defecto). */
export function tipoActivo(prediccion: Prediccion | undefined): TipoCpd | undefined {
  const id = prediccion?.tipoActivo ?? prediccion?.tipoPorDefecto;
  return prediccion?.tipos?.find((t) => t.id === id) ?? prediccion?.tipos?.[0];
}

/** Primera letra en minúscula, sin tocar siglas del resto («Operación del CPD» → «operación del CPD»). */
const minuscula = (s: string) => s.charAt(0).toLowerCase() + s.slice(1);

/** Fuente sin el detalle entre paréntesis: «Red Eléctrica (REData)» → «Red Eléctrica». */
export const fuenteCorta = (fuente: string) => fuente.replace(/\s*\(.*\)\s*$/, "");

function nombreCandidato(modelo: string, nombres: Record<string, string>): string {
  return td(nombreModelo(modelo, nombres));
}

function describir(modelo: string): string | undefined {
  if (METODOS[modelo]) return METODOS[modelo];
  const base = modelo.replace(/_dias_habiles$/, "");
  return base !== modelo && METODOS[base]
    ? `${METODOS[base]} ${t("Calculado por día hábil y escalado a los días hábiles del mes.", "Calculated per working day and scaled to the working days of the month.")}` : undefined;
}

/** Fuentes distintas con las que se entrenan los modelos (por su nombre corto). */
export function contarFuentes(fichas: FichaModelo[]): number {
  return new Set(fichas.flatMap((f) => f.datos.map((d) => fuenteCorta(d.fuente)))).size;
}

function textoImportancia(f: ImportanciaModelo): string {
  const partes = [td(f.variante)];
  if (f.spearman != null) partes.push(t(`orden: correlación ${num(f.spearman, 2)}`, `order: correlation ${num(f.spearman, 2)}`));
  if (f.max_salto_puesto) partes.push(t(`mayor salto ${num(f.max_salto_puesto)} ${f.max_salto_puesto === 1 ? "puesto" : "puestos"}`,
    `largest jump ${num(f.max_salto_puesto)} ${f.max_salto_puesto === 1 ? "place" : "places"}`));
  return partes.join(" · ");
}

const nombreClase = (c: string | null) => (c ? NOMBRE_CLASE[c as ClaseRentabilidad] ?? c : t("sin clase", "no class"));

/** Cambios agrupados por transición (de → a), de la más numerosa a la menos. */
export function transiciones(f: ImportanciaModelo): [string, { de: string; a: string | null; provincias: string[] }][] {
  const grupos = new Map<string, { de: string; a: string | null; provincias: string[] }>();
  for (const c of f.cambios) {
    const clave = `${c.de}>${c.a ?? ""}`;
    const g = grupos.get(clave) ?? { de: c.de, a: c.a, provincias: [] };
    g.provincias.push(c.provincia);
    grupos.set(clave, g);
  }
  return [...grupos.entries()].sort((x, y) => y[1].provincias.length - x[1].provincias.length);
}

/** Ablación publicada por la simulación: provincias que cambian de clase sin cada modelo o con otra entrada. */
export function ImportanciaModelos({ tipo, fichas }: { tipo: TipoCpd | undefined; fichas: FichaModelo[] }) {
  const filas = tipo?.importancia ?? [];
  if (!tipo || !filas.length) return null;
  const decision = filas.filter((f) => f.uso === "decision");
  const escenario = filas.filter((f) => f.uso === "escenario");
  const conCambios = filas.filter((f) => f.cambios.length > 0);
  const contexto = fichas.filter((f) => f.uso !== "decision" && f.uso !== "escenario");
  const grupo = (lista: ImportanciaModelo[]) => (
    <div className="barras">
      {lista.map((f) => (
        <Barra key={f.id} etiqueta={td(f.nombre) + (f.tipo === "dato" ? t(" · dato", " · data") : "")} valor={f.cambian_clase} max={PROVINCIAS}
          texto={`${num(f.cambian_clase)} ${t("de", "of")} ${PROVINCIAS}`} nota={textoImportancia(f)} />
      ))}
    </div>
  );
  return (
    <section className="bloque" aria-labelledby="modelos-importancia">
      <h3 id="modelos-importancia">
        {t("Cuánto decide cada modelo", "How much each model decides")} <span className="h-nota">{etiquetaCpd(tipo.nombre)} · {t("provincias que cambian de clase", "provinces that change class")}</span>
      </h3>
      <p className="dato-linea">{conGlosario(t("Ablación: se rehace el mapa sin ese modelo y se cuentan las provincias que cambian de clase.", "Ablation: the map is rebuilt without that model and the provinces that change class are counted."))}</p>
      {decision.length > 0 && <><h4 className="datos-h4">{t("Entran en la clase publicada", "Included in the published class")}</h4>{grupo(decision)}</>}
      {escenario.length > 0 && (
        <>
          <h4 className="datos-h4">{t("Si el VAN usara el precio previsto", "If the NPV used the forecast price")} <span className="h-nota">{t(`no se usa: acierta menos del ${ACIERTO_MINIMO} %`, `not used: accuracy is below ${ACIERTO_MINIMO}%`)}</span></h4>
          {grupo(escenario)}
        </>
      )}
      {conCambios.length > 0 && (
        <details className="importancia-cambios">
          <summary>{t("Qué provincias cambian", "Which provinces change")}</summary>
          <ul>
            {conCambios.map((f) => (
              <li key={f.id}>
                <span className="importancia-variante">{td(f.nombre)}</span>
                <span className="importancia-detalle">{conGlosario(td(f.variante))}</span>
                {transiciones(f).map(([clave, tr]) => (
                  <p key={clave} className="importancia-cambio">
                    <span className="importancia-paso">
                      <IconoClase clase={tr.de as ClaseRentabilidad} tam={12} /> {nombreClase(tr.de)}
                      {" → "}<IconoClase clase={(tr.a ?? null) as ClaseRentabilidad | null} tam={12} /> {nombreClase(tr.a)}
                      <strong> ({num(tr.provincias.length)})</strong>
                    </span>{" "}
                    {tr.provincias.join(", ")}
                  </p>
                ))}
              </li>
            ))}
          </ul>
        </details>
      )}
      {contexto.length > 0 && (
        <p className="dato-linea">{t("No cambian la clase (contexto o entrada de otro modelo):", "They do not change the class (context or input to another model):")} {contexto.map((f) => minuscula(td(f.nombre))).join("; ")}.</p>
      )}
    </section>
  );
}

function TablaCandidatos({ candidatos, nombres }: { candidatos: CandidatoFicha[]; nombres: Record<string, string> }) {
  const clasificador = candidatos.some((c) => c.logLoss != null);
  return (
    <table className="datos-tabla ficha-candidatos">
      <thead>
        <tr>
          <th scope="col">{t("Candidato", "Candidate")}</th>
          {clasificador
            ? <><th scope="col">Log-loss</th><th scope="col">ROC-AUC</th><th scope="col">{t("Acierto (0,5)", "Accuracy (0.5)")}</th></>
            : <><th scope="col">{t("Validación", "Validation")}</th><th scope="col">{t("Prueba", "Test")}</th></>}
        </tr>
      </thead>
      <tbody>
        {candidatos.map((c) => (
          <tr key={c.modelo} className={c.elegido ? "es-elegido" : undefined}>
            <th scope="row">
              {conGlosario(nombreCandidato(c.modelo, nombres))}
              {c.elegido ? <small>{t("elegido", "chosen")}</small> : c.enCombinacion ? <small>{t("en la combinación", "in the blend")}</small> : null}
            </th>
            {clasificador
              ? <><td>{c.logLoss == null ? "—" : num(c.logLoss, 3)}</td><td>{c.rocAuc == null ? "—" : num(c.rocAuc, 3)}</td><td>{porcentaje(c.validacion)}</td></>
              : <><td>{porcentaje(c.validacion)}</td><td>{porcentaje(c.prueba)}</td></>}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** Qué se ha hecho con el modelo, como una cadena: datos → candidatos → elegido → acierto → uso en el mapa. */
function ProcesoModelo({ ficha, filas, ablacion, nombres, tipo }: {
  ficha: FichaModelo; filas: EvaluacionModelo[]; ablacion: ImportanciaModelo[]; nombres: Record<string, string>; tipo: TipoCpd | undefined;
}) {
  const fuentes = new Set(ficha.datos.map((d) => fuenteCorta(d.fuente))).size;
  const anios = ficha.datos.flatMap((d) => [anioDe(d.desde), anioDe(d.hasta)]).filter((v): v is number => v != null);
  const candidatos = ficha.grupos.reduce((s, g) => s + g.candidatos.length, 0);
  const elegidos = ficha.grupos.filter((g) => g.elegido).map((g) => (g.etiqueta ? `${td(g.etiqueta)}: ` : "") + nombreCandidato(g.elegido!, nombres));
  const peores = filas.map(peorAcierto).filter((v): v is number => v != null);
  const acierto = peores.length ? Math.min(...peores) : null;
  const cambia = ablacion.length ? Math.max(...ablacion.map((f) => f.cambian_clase)) : null;
  return (
    <ol className="ficha-proceso" aria-label={t("Qué se ha hecho con este modelo", "What has been done with this model")}>
      <li>
        <span>{t("Datos", "Data")}</span>
        <strong>{num(fuentes)} {fuentes === 1 ? t("fuente", "source") : t("fuentes", "sources")}</strong>
        <small>{anios.length ? `${Math.floor(Math.min(...anios))}-${Math.floor(Math.max(...anios))}` : t("valores fijos", "fixed values")}</small>
      </li>
      <li>
        <span>{t("Candidatos", "Candidates")}</span>
        <strong>{candidatos ? t(`${num(candidatos)} probados`, `${num(candidatos)} tested`) : t("No aplica", "Not applicable")}</strong>
        <small>{candidatos ? t("mismo examen para todos", "same exam for all") : t("es una fórmula, no se entrena", "it is a formula, not trained")}</small>
      </li>
      <li>
        <span>{t("Elegido", "Chosen")}</span>
        <strong className="ficha-proceso-texto">{elegidos.length ? conGlosario(elegidos.join(" · ")) : t("Fórmula directa", "Direct formula")}</strong>
        <small>{candidatos ? t("el mejor en validación", "the best in validation") : t("detalle en «Cómo funciona»", "details in “How it works”")}</small>
      </li>
      <li className={acierto == null ? undefined : acierto >= ACIERTO_MINIMO ? "cumple" : "no-cumple"}>
        <span>{t("Acierto", "Accuracy")}</span>
        <strong>{porcentaje(acierto)}</strong>
        <small>{acierto == null ? t("sin prueba separada", "no separate test")
          : acierto >= ACIERTO_MINIMO ? t(`cumple el ${ACIERTO_MINIMO} %`, `meets the ${ACIERTO_MINIMO}%`)
            : t(`no llega al ${ACIERTO_MINIMO} %: orienta`, `below ${ACIERTO_MINIMO}%: indicative`)}</small>
      </li>
      <li>
        <span>{t("Uso", "Use")}</span>
        <strong>{td(ficha.usoEtiqueta)}</strong>
        <small>{cambia != null ? t(`cambia la clase de ${num(cambia)} de ${PROVINCIAS} (${tipo?.nombre ?? "CPD"})`, `changes the class of ${num(cambia)} of ${PROVINCIAS} (${tipo?.nombre ? td(tipo.nombre) : "data centre"})`)
          : t("no cambia la clase", "does not change the class")}</small>
      </li>
    </ol>
  );
}

function FichaTecnica({ ficha, filas, tipo, previsiones, prediccion, provincia }: {
  ficha: FichaModelo; filas: EvaluacionModelo[]; tipo: TipoCpd | undefined; previsiones: Previsiones; prediccion: Prediccion | undefined;
  provincia: ProvinciaPrediccion | undefined;
}) {
  const nombres = previsiones.nombresModelo;
  const ablacion = (tipo?.importancia ?? []).filter((f) => ficha.importancia.includes(f.id));
  const series = seriesModelo({ ficha, previsiones, d: provincia });
  const tipoActivo = prediccion?.tipos?.find((t) => t.id === prediccion.tipoActivo);
  const regresion = prediccion && tipoActivo?.regresion_van?.[ficha.id]
    ? <RegresionVanGrafico ficha={ficha} prediccion={prediccion} d={provincia} />
    : null;
  // Sin serie ni regresión, al menos la fila de puntos con lo que sale en cada provincia.
  const salida = !series.length && !regresion && prediccion ? SalidaProvincias({ ficha, previsiones, prediccion, d: provincia }) : null;
  const grupos = ficha.grupos.filter((g) => g.candidatos.length > 0);
  // Las versiones publicadas antes del 01/12/2026 no traen contrastes: entonces no se dice nada (no es «sin orígenes»).
  const versionConContrastes = previsiones.fichas.some((f) => f.contraste || f.grupos.some((g) => g.contraste));
  const contrastes = !versionConContrastes ? [] : ficha.grupos.length
    ? ficha.grupos.filter((g) => g.candidatos.length > 0).map((g) => ({ etiqueta: g.etiqueta, contraste: g.contraste, elegido: g.elegido }))
    : ficha.contraste ? [{ etiqueta: null, contraste: ficha.contraste, elegido: null }] : [];
  return (
    <div className="modelo-detalle ficha-modelo">
      <p className="ficha-pregunta">{conGlosario(legible(ficha.pregunta))}</p>
      <ProcesoModelo ficha={ficha} filas={filas} ablacion={ablacion} nombres={nombres} tipo={tipo} />

      {(series.length > 0 || salida || grupos.length > 0) && (
        <div className="ficha-graficos">
          {series}
          {salida}
          {grupos.map((g) => <CandidatosGrafico key={g.etiqueta ?? "unico"} candidatos={g.candidatos} nombres={nombres} etiqueta={g.etiqueta} />)}
        </div>
      )}

      {(contrastes.length > 0 || regresion) && (
        <>
          <h4 className="datos-h4">{conGlosario(t("¿Es significativo y cuánto mueve la rentabilidad?", "Is it significant, and how much does it move profitability?"))}</h4>
          <div className="ficha-estadistica">
            {contrastes.map((c) => <ContrasteTarjeta key={c.etiqueta ?? "unico"} contraste={c.contraste} etiqueta={c.etiqueta} nombres={nombres} elegido={c.elegido} />)}
            {regresion}
          </div>
        </>
      )}

      <h4 className="datos-h4">{t("Datos usados y su periodo", "Data used and its period")}</h4>
      <LineaDatos datos={ficha.datos} />

      <details className="ficha-mas">
        <summary>{t("Cómo funciona: método, cálculo, evaluación y límites", "How it works: method, calculation, evaluation and limits")}</summary>
      <h4 className="datos-h4">{t("Para qué se usa", "What it is used for")}</h4>
      <p>{conGlosario(legible(ficha.usoTexto))}</p>
      {ablacion.length > 0 && (
        <ul className="modelo-metodos">
          {ablacion.map((f) => (
            <li key={f.id}>{td(f.variante)}: {idiomaActivo() === "en"
              ? <><strong>{num(f.cambian_clase)} of {PROVINCIAS}</strong> provinces change class</>
              : <>cambian de clase <strong>{num(f.cambian_clase)} de {PROVINCIAS}</strong> provincias</>} ({etiquetaCpd(tipo?.nombre)}).</li>
          ))}
        </ul>
      )}

      <h4 className="datos-h4">{t("Datos", "Data")}</h4>
      <table className="datos-tabla ficha-datos">
        <thead>
          <tr><th scope="col">{t("Dato y fuente", "Data and source")}</th><th scope="col">{t("Periodo", "Period")}</th><th scope="col">{t("Valores", "Values")}</th><th scope="col">{t("Series", "Series")}</th></tr>
        </thead>
        <tbody>
          {ficha.datos.map((d) => (
            <tr key={d.fuente + d.variable}>
              <th scope="row">{td(d.variable)}{d.unidad && <> ({td(d.unidad)})</>}<small>{td(d.fuente)}</small></th>
              <td>{d.desde && d.hasta ? (d.desde === d.hasta ? d.desde : `${d.desde} ${t("a", "to")} ${d.hasta}`) : t("fijo", "fixed")}</td>
              <td>{d.observaciones == null ? "—" : num(d.observaciones)}</td>
              <td>{d.series == null ? "1" : num(d.series)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="ficha-nota">{t("Valores no vacíos en la tabla curada. Series: provincias, comunidades o cuencas (1 = dato nacional).", "Non-empty values in the curated table. Series: provinces, regions or basins (1 = national figure).")}</p>

      <h4 className="datos-h4">{t("Método", "Method")}</h4>
      <p>{conGlosario(legible(ficha.metodo))}</p>
      {ficha.grupos.map((g) => g.elegido && (
        <div key={g.etiqueta ?? "unico"} className="ficha-elegido">
          <p>
            {g.etiqueta && <>{td(g.etiqueta)} · </>}{t("Elegido", "Chosen")}: <strong>{conGlosario(nombreCandidato(g.elegido, nombres))}</strong>
            {g.elegido === "combinacion" && g.miembros.length > 0 && <>{t(`, media de las previsiones de ${g.miembros.length}:`, `, mean of the forecasts of ${g.miembros.length}:`)}</>}
          </p>
          {g.elegido === "combinacion" && g.miembros.length > 0 ? (
            <ul className="modelo-metodos">
              {g.miembros.map((m) => <li key={m}><strong>{conGlosario(nombreCandidato(m, nombres))}</strong>{describir(m) && <> · {conGlosario(describir(m))}</>}</li>)}
            </ul>
          ) : describir(g.elegido) && <p>{conGlosario(describir(g.elegido))}</p>}
        </div>
      ))}

      <h4 className="datos-h4">{t("Cálculo", "Calculation")}</h4>
      {ficha.calculo.map((c) => <p key={c} className="ficha-calculo">{conGlosario(legible(c))}</p>)}

      <h4 className="datos-h4">{t("Evaluación", "Evaluation")}</h4>
      <p>{conGlosario(legible(ficha.evaluacion))}</p>
      {filas.map((f) => (
        <div key={f.modelo} className="ficha-evaluacion">
          <p><strong>{legible(f.modelo)}</strong> · {td(f.estado)}</p>
          <NotasEvaluacion fila={f} previsiones={previsiones} prediccion={prediccion} conFormula={false} />
        </div>
      ))}

      {grupos.length > 0 && <h4 className="datos-h4">{t("Candidatos probados: cifras exactas", "Candidates tested: exact figures")}</h4>}
      {ficha.grupos.map((g) => g.candidatos.length > 0 && (
        <div key={g.etiqueta ?? "unico"} className="ficha-grupo">
          {g.etiqueta && <p className="ficha-grupo-titulo">{td(g.etiqueta)}</p>}
          <TablaCandidatos candidatos={g.candidatos} nombres={nombres} />
        </div>
      ))}

      <h4 className="datos-h4">{t("Limitaciones", "Limitations")}</h4>
      <p>{conGlosario(legible(ficha.limitaciones))}</p>
      </details>
    </div>
  );
}

/**
 * Ficha de cada modelo como lista y detalle: a la izquierda los modelos (con su uso y su peor acierto), a la derecha
 * la ficha técnica del elegido. En el móvil la lista pasa a una fila desplazable encima del detalle.
 */
export function ListaFichas({ fichas, control, previsiones, prediccion, tipo, provincia }: {
  fichas: FichaModelo[]; control: EvaluacionModelo[]; previsiones: Previsiones; prediccion: Prediccion | undefined; tipo: TipoCpd | undefined;
  provincia?: ProvinciaPrediccion;
}) {
  const ordenadas = [...fichas].sort((a, b) => ORDEN_USO[a.uso] - ORDEN_USO[b.uso]);
  const [elegida, setElegida] = useState<string | null>(null);
  const actual = ordenadas.find((f) => f.id === elegida) ?? ordenadas[0];
  const filasDe = (ficha: FichaModelo) => control.filter((f) => ficha.filas.includes(f.modelo));
  const peorDe = (ficha: FichaModelo) => {
    const peores = filasDe(ficha).map(peorAcierto).filter((v): v is number => v != null);
    return peores.length ? Math.min(...peores) : null;
  };
  if (!actual) return null;
  return (
    <div className="fichas">
      <ul className="fichas-lista" aria-label={t("Modelos", "Models")}>
        {ordenadas.map((ficha) => {
          const peor = peorDe(ficha);
          return (
            <li key={ficha.id}>
              <button type="button" aria-pressed={ficha.id === actual.id} onClick={() => setElegida(ficha.id)}>
                <span className="fichas-nombre">{td(ficha.nombre)}<small>{td(ficha.usoEtiqueta)}</small></span>
                <span className="fichas-acierto">
                  <span className="fichas-medidor" aria-hidden="true">
                    <span style={{ width: `${peor ?? 0}%` }} />
                    <i style={{ left: `${ACIERTO_MINIMO}%` }} />
                  </span>
                  <span className="fichas-v"><span className="sr-only">{t("Peor acierto", "Worst accuracy")} </span>{porcentaje(peor)}</span>
                </span>
              </button>
            </li>
          );
        })}
      </ul>
      <article className="fichas-detalle" aria-live="polite" aria-labelledby={`ficha-${actual.id}`}>
        <header>
          <h4 id={`ficha-${actual.id}`}>{td(actual.nombre)}</h4>
          <span className="h-nota">{td(actual.usoEtiqueta)}</span>
        </header>
        <FichaTecnica ficha={actual} filas={filasDe(actual)} tipo={tipo} previsiones={previsiones} prediccion={prediccion}
          provincia={provincia} />
      </article>
    </div>
  );
}
