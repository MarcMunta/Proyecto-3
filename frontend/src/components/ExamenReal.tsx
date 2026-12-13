import { useId } from "react";
import type { ExamenMunicipal, PueReal } from "../data/examen";
import { contarAciertos, contarMotivos } from "../data/examen";
import type { ProvinciaPrediccion } from "../data/prediccion";
import { num } from "../format";
import { t, td } from "../i18n";
import { conGlosario, nombreModelo } from "./Glosario";
import { Barra } from "./Piezas";

const ESPANA = "España";
const EUROPA = "Europa sin España";
const REGLA = "donde_ya_hay";
const POBLACION = "poisson_poblacion";

const pct1 = (v: number) => t(`${num(v, 1)} %`, `${num(v, 1)}%`);

/** Parte de los CPD nuevos que cayó en los primeros puestos de cada lista: modelo, referencias y azar. */
export function ExamenBarras({ examen, nombres }: { examen: ExamenMunicipal; nombres: Record<string, string> }) {
  const filas = examen.metricas.filter((m) => m.zona === ESPANA && m.capturaTope != null);
  if (!filas.length) return null;
  const azar = filas[0]!.azarTope;
  return (
    <figure className="candidatos">
      <figcaption className="salida-titulo">
        {t(`CPD nuevos que cayeron en los ${num(examen.tope)} primeros municipios de cada lista`, `New data centres that landed in the top ${num(examen.tope)} municipalities of each list`)}
      </figcaption>
      <div className="barras examen-barras">
        {filas.map((m) => (
          <div key={m.modelo} className={m.modelo === examen.modelo ? "es-modelo" : undefined}>
            <Barra etiqueta={(m.modelo === examen.modelo ? t("Nuestro modelo · ", "Our model · ") : "") + td(nombreModelo(m.modelo, nombres))} valor={m.capturaTope} max={100} texto={pct1(m.capturaTope!)} />
          </div>
        ))}
        {azar != null && <div><Barra etiqueta={t("Al azar", "At random")} valor={azar} max={100} texto={pct1(azar)} /></div>}
      </div>
    </figure>
  );
}

interface FilaPuesto { clave: string; nombre: string; nota: string | null; modelo: number; poblacion: number | null }

/** Puesto que cada lista daba a los municipios que después tuvieron un CPD, en escala logarítmica (1, 10, 100…). */
function PuestosReales({ examen }: { examen: ExamenMunicipal }) {
  const grupos: { id: string; titulo: string; filas: FilaPuesto[] }[] = [
    {
      id: "altas", titulo: t(`Municipios con CPD nuevos en ${examen.examen ?? "el examen"}`, `Municipalities with new data centres in ${examen.examen ?? "the exam"}`),
      filas: examen.aciertos.map((a) => ({
        clave: a.codigo, nombre: a.nombre, modelo: a.puestoModelo, poblacion: a.puestoPoblacion,
        nota: a.altas > 1 ? t(`${num(a.altas)} nuevos`, `${num(a.altas)} new`) : null,
      })),
    },
    {
      id: "campus", titulo: t("Campus de hiperescala anunciados (no están en PeeringDB)", "Announced hyperscale campuses (not in PeeringDB)"),
      filas: examen.campus.map((c) => ({ clave: c.codigo, nombre: c.nombre, nota: c.operador ? td(c.operador) : null, modelo: c.puestoModelo, poblacion: c.puestoPoblacion })),
    },
  ].filter((g) => g.filas.length > 0);
  const todos = grupos.flatMap((g) => g.filas.flatMap((f) => [f.modelo, f.poblacion ?? 1]));
  const decadas = Math.ceil(Math.log10(Math.max(10, ...todos)));
  const pos = (v: number) => `${(Math.log10(Math.max(1, v)) / decadas) * 100}%`;
  const marcas = Array.from({ length: decadas + 1 }, (_, i) => 10 ** i);
  return (
    <div className="aciertos examen-puestos">
      <div className="aciertos-fila aciertos-cab" aria-hidden="true">
        <span />
        <span className="aciertos-eje">{marcas.map((v) => <span key={v} style={{ left: pos(v) }}>{num(v)}</span>)}</span>
        <span />
      </div>
      {grupos.map((g) => (
        <div key={g.id}>
          <h5 className="examen-grupo">{g.titulo}</h5>
          <ul>
            {g.filas.map((f) => (
              <li key={f.clave} className={`aciertos-fila ${f.modelo <= examen.tope ? "cumple" : "no-cumple"}`}>
                <span className="aciertos-nombre">{f.nombre}{f.nota && <small>{f.nota}</small>}</span>
                <span className="aciertos-pista" aria-hidden="true">
                  <i className="aciertos-umbral" style={{ left: pos(examen.tope) }} />
                  {f.poblacion != null && (
                    <>
                      <i className="aciertos-tramo" style={{
                        left: pos(Math.min(f.modelo, f.poblacion)),
                        width: `calc(${pos(Math.max(f.modelo, f.poblacion))} - ${pos(Math.min(f.modelo, f.poblacion))})`,
                      }} />
                      <i className="aciertos-val" style={{ left: pos(f.poblacion) }} />
                    </>
                  )}
                  <i className="aciertos-test" style={{ left: pos(f.modelo) }} />
                </span>
                <span className="aciertos-v">
                  <span className="sr-only">{t("puesto del modelo", "model rank")} </span>{num(f.modelo)}
                  {f.poblacion != null && <span className="sr-only">, {t("por población", "by population")} {num(f.poblacion)}</span>}
                </span>
              </li>
            ))}
          </ul>
        </div>
      ))}
      <p className="aciertos-leyenda">
        <span><i className="aciertos-test" aria-hidden="true" /> {t("puesto del modelo", "model rank")}</span>
        <span><i className="aciertos-val" aria-hidden="true" /> {t("puesto por población", "rank by population")}</span>
        <span><i className="aciertos-umbral-ley" aria-hidden="true" /> {t(`los ${num(examen.tope)} primeros`, `top ${num(examen.tope)}`)}</span>
        <span>{t("Más a la izquierda, mejor. Cada marca multiplica por 10.", "Further left is better. Each mark multiplies by 10.")}</span>
      </p>
    </div>
  );
}

/** El examen como clasificador de municipios: los primeros de cada lista frente a los que tuvieron algún CPD nuevo. */
function MatrizExamen({ examen, nombres }: { examen: ExamenMunicipal; nombres: Record<string, string> }) {
  const modelo = examen.confusion.find((c) => c.modelo === examen.modelo);
  const siempreNo = examen.confusion.find((c) => c.modelo === "siempre_no");
  if (!modelo) return null;
  const p = (v: number | null) => (v == null ? "—" : pct1(100 * v));
  return (
    <div>
      <h5 className="datos-h4">{conGlosario(t("Matriz de confusión del examen", "Confusion matrix of the exam"))} <span className="h-nota">{t("cuenta municipios, no CPD", "it counts municipalities, not data centres")}</span></h5>
      <table className="datos-tabla examen-tabla">
        <thead><tr>
          <th scope="col">{t("El modelo decía", "The model said")}</th><th scope="col">{t("Tuvo CPD nuevo", "Got a new data centre")}</th><th scope="col">{t("No tuvo", "Did not")}</th>
        </tr></thead>
        <tbody>
          <tr><th scope="row">{t(`Sí (los ${num(examen.tope)} primeros)`, `Yes (the top ${num(examen.tope)})`)}</th><td><strong>{num(modelo.vp)}</strong></td><td>{num(modelo.fp)}</td></tr>
          <tr><th scope="row">{t("No (el resto)", "No (the rest)")}</th><td>{num(modelo.fn)}</td><td>{num(modelo.vn)}</td></tr>
        </tbody>
      </table>
      <table className="datos-tabla examen-tabla">
        <thead><tr>
          <th scope="col">{t("Lista", "List")}</th><th scope="col">{conGlosario(t("Precisión", "Precision"))}</th>
          <th scope="col">{conGlosario("Recall")}</th><th scope="col">{conGlosario(t("Exactitud", "Accuracy"))}</th>
        </tr></thead>
        <tbody>
          {examen.confusion.map((c) => (
            <tr key={c.modelo}>
              <th scope="row">{c.modelo === "siempre_no" ? t("Decir siempre «no»", "Always saying “no”") : td(nombreModelo(c.modelo, nombres))}</th>
              <td>{c.vp + c.fp === 0 ? "—" : p(c.precision)}</td><td>{p(c.recall)}</td><td>{p(c.exactitud)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {siempreNo?.exactitud != null && modelo.exactitud != null && siempreNo.exactitud >= modelo.exactitud && (
        <p className="dato-linea">{conGlosario(t(`La exactitud engaña: decir siempre «no» acierta el ${p(siempreNo.exactitud)} y no encuentra ningún CPD. Por eso se mira el recall.`,
          `Accuracy is misleading: always saying “no” is right ${p(siempreNo.exactitud)} of the time and finds no data centre. That is why recall is used.`))}</p>
      )}
    </div>
  );
}

/** Examen del modelo municipal: cuánto acierta, contra qué, por qué falla y qué pondría primero hoy. */
function ExamenMunicipios({ examen, nombres, provincias }: {
  examen: ExamenMunicipal; nombres: Record<string, string>; provincias: Map<string, ProvinciaPrediccion> | undefined;
}) {
  const { dentro, total } = contarAciertos(examen);
  const deZona = (zona: string, modelo: string) => examen.metricas.find((m) => m.zona === zona && m.modelo === modelo);
  const intervalo = examen.intervalos.find((i) => i.zona === ESPANA && i.referencia === POBLACION);
  const regla = examen.intervalos.find((i) => i.zona === ESPANA && i.referencia === REGLA);
  const europa = [examen.modelo, POBLACION, REGLA].map((m) => deZona(EUROPA, m));
  const municipios = deZona(ESPANA, examen.modelo)?.municipios;
  const maxImportancia = Math.max(1, ...examen.importancia.map((i) => i.empeora));
  return (
    <div className="examen">
      <h4 className="examen-titulo">{t("¿Dónde se abrieron los CPD? El modelo que aprende de Europa", "Where did the data centres open? The model that learns from Europe")}</h4>
      <p className="aciertos-resumen">
        <strong>{num(dentro)} {t("de", "of")} {num(total)}</strong>{" "}
        {t(`CPD nuevos de España (${examen.examen ?? ""}) cayeron en los ${num(examen.tope)} municipios que el modelo ponía primero${municipios ? `, de ${num(municipios)}` : ""}. Se entrenó con datos hasta 2019 y sin España.`,
          `new data centres in Spain (${examen.examen ?? ""}) landed in the ${num(examen.tope)} municipalities that the model ranked first${municipios ? `, out of ${num(municipios)}` : ""}. It was trained on data up to 2019, without Spain.`)}
      </p>
      <div className="rejilla-2 rejilla-arriba">
        <div className="pila-secciones">
          <ExamenBarras examen={examen} nombres={nombres} />
          <div className="examen-lectura">
            {intervalo && (
              <p>{conGlosario(t(
                `Frente a ordenar por población gana ${num(intervalo.diferencia, 1)} puntos, ${intervalo.concluyente ? "y es concluyente" : "pero con tan pocos CPD puede ser azar"} (intervalo al 95 %: de ${num(intervalo.inferior, 1)} a ${num(intervalo.superior, 1)}).`,
                `Against ranking by population it gains ${num(intervalo.diferencia, 1)} points, ${intervalo.concluyente ? "and that is conclusive" : "but with so few data centres it could be chance"} (95% interval: ${num(intervalo.inferior, 1)} to ${num(intervalo.superior, 1)}).`))}
                {regla && regla.diferencia === 0 && <> {t("Con la regla «donde ya hay CPD», que no aprende nada, empata.", "Against the rule “where there already are data centres”, which learns nothing, it ties.")}</>}
              </p>
            )}
            {europa.every((m) => m?.capturaTope != null) && (
              <p>{t(`En el resto de Europa (${num(europa[0]!.cpdNuevos)} CPD nuevos) los tres quedan igual: modelo ${pct1(europa[0]!.capturaTope!)}, población ${pct1(europa[1]!.capturaTope!)} y regla ${pct1(europa[2]!.capturaTope!)}.`,
                `In the rest of Europe (${num(europa[0]!.cpdNuevos)} new data centres) the three are level: model ${pct1(europa[0]!.capturaTope!)}, population ${pct1(europa[1]!.capturaTope!)} and rule ${pct1(europa[2]!.capturaTope!)}.`)}</p>
            )}
          </div>
          <div>
            <h5 className="datos-h4">{t("Por qué acierta y por qué falla", "Why it is right and why it fails")}</h5>
            <ul className="examen-motivos">
              {contarMotivos(examen).map((m) => (
                <li key={m.motivo}><strong>{num(m.cpd)}</strong><span>{td(m.motivo)}<small>{m.municipios.join(", ")}</small></span></li>
              ))}
            </ul>
            <p className="dato-linea">{t("Los campus de hiperescala no están en PeeringDB: el modelo no los ha visto nunca y los deja muy atrás. Se eligen por la red eléctrica y el suelo, no por la ciudad.",
              "Hyperscale campuses are not in PeeringDB: the model has never seen them and ranks them far behind. They are chosen for grid access and land, not for the city.")}</p>
          </div>
          {examen.importancia.length > 0 && (
            <div>
              <h5 className="datos-h4">{t("Qué mira el modelo", "What the model looks at")} <span className="h-nota">{t("cuánto empeora su error sin ese dato", "how much its error worsens without that data")}</span></h5>
              <div className="barras">
                {examen.importancia.map((i) => <Barra key={i.grupo} etiqueta={td(i.grupo)} valor={i.empeora} max={maxImportancia} texto={pct1(i.empeora)} />)}
              </div>
            </div>
          )}
        </div>
        <div className="pila-secciones">
          <PuestosReales examen={examen} />
          <MatrizExamen examen={examen} nombres={nombres} />
        </div>
      </div>
      {examen.clasificacion.length > 0 && (
        <details className="plegable">
          <summary>{t("Qué municipios pondría primero hoy", "Which municipalities it would rank first today")}</summary>
          <table className="datos-tabla examen-tabla">
            <thead><tr>
              <th scope="col">{t("Municipio", "Municipality")}</th><th scope="col">{t("Provincia", "Province")}</th>
              <th scope="col">{t("CPD hoy", "Data centres today")}</th><th scope="col">{t("Altas previstas al año", "Expected new per year")}</th>
            </tr></thead>
            <tbody>
              {examen.clasificacion.slice(0, 20).map((c) => (
                <tr key={c.codigo}>
                  <th scope="row">{num(c.puesto)}. {c.municipio}</th>
                  <td>{(c.provincia && provincias?.get(c.provincia)?.nombre) ?? "—"}</td>
                  <td>{c.cpdActuales == null ? "—" : num(c.cpdActuales)}</td>
                  <td>{c.altasAnio == null ? "—" : num(c.altasAnio, 2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </details>
      )}
    </div>
  );
}

/** PUE de los centros de Google según su temperatura, con la recta del simulador antes y después de corregirlo. */
function PueGrafico({ pue }: { pue: PueReal }) {
  const id = useId();
  const puntos = [...pue.antes, ...pue.ahora];
  const temps = [...pue.centros.map((c) => c.temp), ...puntos.map((p) => p.temp)];
  const W = 460, H = 250, L = 40, R = 12, T = 16, B = 38;
  const x0 = Math.floor(Math.min(...temps) / 5) * 5, x1 = Math.ceil(Math.max(...temps) / 5) * 5;
  const y0 = 1, y1 = Math.ceil(Math.max(...pue.centros.map((c) => c.pue), ...puntos.map((p) => p.pue)) * 10) / 10;
  const sx = (v: number) => L + ((v - x0) / (x1 - x0)) * (W - L - R);
  const sy = (v: number) => T + ((y1 - v) / (y1 - y0)) * (H - T - B);
  const mx: number[] = [], my: number[] = [];
  for (let v = x0; v <= x1; v += 5) mx.push(v);
  for (let i = 0; y0 + i * 0.1 <= y1 + 1e-9; i++) my.push(Math.round((y0 + i * 0.1) * 10) / 10);
  const recta = (p: { temp: number; pue: number }[]) => p.map((q) => `${sx(q.temp)},${sy(q.pue)}`).join(" ");
  const medio = (p: { temp: number; pue: number }[]) => p[Math.floor(p.length / 2)];
  const antes = medio(pue.antes), ahora = medio(pue.ahora);
  return (
    <figure className="regresion" aria-labelledby={`${id}-t`}>
      <figcaption id={`${id}-t`} className="salida-titulo">{conGlosario(t(`PUE real de ${num(pue.centros.length)} centros de Google y PUE del simulador`, `Actual PUE of ${num(pue.centros.length)} Google sites and simulator PUE`))}</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img"
        aria-label={t(`Los centros reales están entre ${num(Math.min(...pue.centros.map((c) => c.pue)), 2)} y ${num(Math.max(...pue.centros.map((c) => c.pue)), 2)}. El simulador partía de ${num(antes?.pue, 2)} y ahora parte de ${num(ahora?.pue, 2)} a ${num(ahora?.temp)} °C.`,
          `The actual sites lie between ${num(Math.min(...pue.centros.map((c) => c.pue)), 2)} and ${num(Math.max(...pue.centros.map((c) => c.pue)), 2)}. The simulator started from ${num(antes?.pue, 2)} and now starts from ${num(ahora?.pue, 2)} at ${num(ahora?.temp)} °C.`)}>
        {my.map((v) => (
          <g key={`y${v}`}>
            <line x1={L} x2={W - R} y1={sy(v)} y2={sy(v)} className="curva-rejilla" />
            <text x={L - 6} y={sy(v) + 4} textAnchor="end" className="eje">{num(v, 1)}</text>
          </g>
        ))}
        {mx.map((v) => <text key={`x${v}`} x={sx(v)} y={H - B + 17} textAnchor="middle" className="eje">{num(v)}</text>)}
        <text x={W - R} y={H - 4} textAnchor="end" className="eje">{t("Temperatura media de la ciudad (°C)", "Mean temperature of the city (°C)")}</text>
        <polyline points={recta(pue.antes)} className="pue-antes" />
        <polyline points={recta(pue.ahora)} className="pue-ahora" />
        {pue.centros.map((c, i) => (
          <circle key={`${c.centro}-${i}`} cx={sx(c.temp)} cy={sy(c.pue)} r={4} className="reg-punto">
            <title>{`${c.operador}, ${c.centro}: PUE ${num(c.pue, 2)} · ${num(c.temp, 1)} °C`}</title>
          </circle>
        ))}
        {antes && <text x={sx(antes.temp) + 14} y={sy(antes.pue) + 16} className="pue-et">{t("simulador, antes", "simulator, before")} · {num(antes.pue, 2)}</text>}
        {ahora && <text x={sx(ahora.temp) + 14} y={sy(ahora.pue) - 24} className="pue-et es-ahora">{t("simulador, ahora", "simulator, now")} · {num(ahora.pue, 2)}</text>}
      </svg>
    </figure>
  );
}

function ExamenPue({ pue }: { pue: PueReal }) {
  const base = pue.ahora[Math.floor(pue.ahora.length / 2)]?.pue;
  return (
    <div className="examen">
      <h4 className="examen-titulo">{conGlosario(t("¿Cuánta luz gasta de verdad un CPD? El PUE corregido", "How much electricity does a data centre really use? The corrected PUE"))}</h4>
      {pue.errorAntes != null && pue.errorAhora != null && (
        <p className="aciertos-resumen">
          <strong>{num(pue.errorAntes, 2)} → {num(pue.errorAhora, 2)}</strong>{" "}
          {t("es lo que el simulador se pasaba de PUE, de media, en los centros reales de Google. Se ha corregido para hiperescala e IA.",
            "is how far the simulator overshot the PUE, on average, at Google's actual sites. It has been corrected for hyperscale and AI.")}
        </p>
      )}
      <div className="rejilla-2 rejilla-arriba">
        <PueGrafico pue={pue} />
        <div className="pila-secciones">
          <div className="examen-lectura">
            <p>{conGlosario(t(
              `Antes se usaba el mismo PUE de refrigeración por aire para todos los CPD. Ahora la hiperescala y la IA parten de ${num(base, 2)}, la media que AWS publica para Europa, y suben ${num(pue.ajuste?.pendiente, 3)} por cada °C, la pendiente de los centros de Google (intervalo al 95 %: de ${num(pue.ajuste?.inferior, 3)} a ${num(pue.ajuste?.superior, 3)}).`,
              `The same air-cooling PUE used to apply to every data centre. Hyperscale and AI now start from ${num(base, 2)}, the average AWS publishes for Europe, and rise by ${num(pue.ajuste?.pendiente, 3)} per °C, the slope of Google's sites (95% interval: ${num(pue.ajuste?.inferior, 3)} to ${num(pue.ajuste?.superior, 3)}).`))}</p>
            <p>{conGlosario(t("Límites: la pendiente sale de estos mismos centros, así que no es un examen a ciegas; cada operador publica su propio dato y ninguno da el de España. Edge y colocation siguen en 1,45.",
              "Limits: the slope comes from these same sites, so this is not a blind exam; each operator publishes its own figure and none gives one for Spain. Edge and colocation stay at 1.45."))}</p>
          </div>
          {pue.medias.length > 0 && (
            <table className="datos-tabla examen-tabla">
              <thead><tr><th scope="col">{t("PUE publicado", "Published PUE")}</th><th scope="col">{t("Periodo", "Period")}</th><th scope="col">PUE</th></tr></thead>
              <tbody>
                {pue.medias.map((m) => (
                  <tr key={m.operador + m.centro}>
                    <th scope="row">{m.fuente ? <a href={m.fuente} target="_blank" rel="noreferrer">{td(m.operador)}</a> : td(m.operador)} · {td(m.centro)}</th>
                    <td>{td(m.periodo) ?? "—"}</td>
                    <td>{num(m.pue, 2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  );
}

/** Sección de la página de modelos: lo que decía cada modelo frente a lo que pasó de verdad. */
export function ModelosFrenteReal({ examen, pue, nombres, provincias }: {
  examen: ExamenMunicipal | null; pue: PueReal | null; nombres: Record<string, string>; provincias: Map<string, ProvinciaPrediccion> | undefined;
}) {
  if (!examen && !pue) return null;
  return (
    <section className="seccion" aria-labelledby="s-real">
      <h3 id="s-real" className="seccion-titulo">{t("Los modelos frente a los CPD reales", "The models against real data centres")}</h3>
      {examen && <ExamenMunicipios examen={examen} nombres={nombres} provincias={provincias} />}
      {pue && <ExamenPue pue={pue} />}
    </section>
  );
}
