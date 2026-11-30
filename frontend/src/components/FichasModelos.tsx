import type { ClaseRentabilidad, ImportanciaModelo, Prediccion, TipoCpd } from "../data/prediccion";
import type { CandidatoFicha, EvaluacionModelo, FichaModelo, Previsiones, UsoModelo } from "../data/previsiones";
import { ACIERTO_MINIMO } from "../data/previsiones";
import { num } from "../format";
import { NOMBRE_CLASE } from "../model/colores";
import { IconoClase } from "./IconoClase";
import { METODOS, NotasEvaluacion, porcentaje } from "./EvaluacionesModelos";
import { Barra } from "./Piezas";
import { NOMBRE_BLOQUE } from "./TipoCpd";

const PROVINCIAS = 52;
const CLASES: ClaseRentabilidad[] = ["alta", "media", "baja", "no_rentable"];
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
  return nombres[modelo] ?? modelo.replaceAll("_", " ");
}

function describir(modelo: string): string | undefined {
  if (METODOS[modelo]) return METODOS[modelo];
  const base = modelo.replace(/_dias_habiles$/, "");
  return base !== modelo && METODOS[base] ? `${METODOS[base]} Calculado por día hábil y escalado a los días hábiles del mes.` : undefined;
}

/** Cadena completa de la decisión: datos → modelos → viabilidad técnica → idoneidad → VAN → clase. */
export function ComoSeDecide({ tipo, fichas, control, prediccion }: {
  tipo: TipoCpd | undefined; fichas: FichaModelo[]; control: EvaluacionModelo[]; prediccion: Prediccion | undefined;
}) {
  const fuentes = [...new Set(fichas.flatMap((f) => f.datos.map((d) => fuenteCorta(d.fuente))))];
  const cumplen = control.filter((f) => (peorAcierto(f) ?? 0) >= ACIERTO_MINIMO).length;
  const bloques = tipo ? Object.entries(tipo.pesos).sort((a, b) => b[1] - a[1]).slice(0, 3) : [];
  const precio = prediccion ? [...prediccion.provincias.values()].find((d) => d.precio_luz_usado_eur_mwh != null)?.precio_luz_usado_eur_mwh : null;
  const deciden = fichas.filter((f) => f.uso === "decision").map((f) => f.nombre);
  return (
    <section className="bloque" aria-labelledby="modelos-decision">
      <h3 id="modelos-decision">
        Cómo se decide el color del mapa {tipo && <span className="h-nota">CPD {tipo.nombre}</span>}
      </h3>
      <ol className="decision-pasos">
        <li>
          <strong>Datos medidos</strong>
          <span>
            Los modelos se entrenan con {fuentes.length ? fuentes.join(", ") : "fuentes oficiales"}. El score añade la red
            eléctrica, el suelo, el agua, el paro y la conectividad: cada fuente, con su fecha, en «Datos».
          </span>
        </li>
        <li>
          <strong>Modelos</strong>
          <span>
            {fichas.length > 0 && <>{num(fichas.length)} modelos prevén lo que aún no se ha medido. </>}
            {control.length > 0 && <>{num(cumplen)} de {num(control.length)} evaluaciones llegan al {ACIERTO_MINIMO} % de acierto; las demás solo orientan. </>}
            {deciden.length > 0 && <>Cambian la clase: {deciden.map(minuscula).join(", ")}.</>}
          </span>
        </li>
        <li>
          <strong>Viabilidad técnica (0-100)</strong>
          <span>
            Media ponderada de 8 bloques; cada indicador se normaliza de 0 a 100 entre las 52 provincias.
            {bloques.length > 0 && <> Pesan más: {bloques.map(([b, p]) => `${NOMBRE_BLOQUE[b] ?? b} (${num(p * 100)} %)`).join(", ")}.</>}
            {" "}Antes, los filtros eliminatorios (red, latencia, agua, zonas protegidas) pueden descartar la provincia.
          </span>
        </li>
        <li>
          <strong>Idoneidad</strong>
          <span>
            {tipo?.peso_demanda
              ? <>{num(tipo.peso_demanda * 100)} % demanda de clientes (población) + {num((1 - tipo.peso_demanda) * 100)} % viabilidad técnica.</>
              : tipo?.peso_red_otorgada
                ? <>{num(tipo.peso_red_otorgada * 100)} % red ya otorgada a grandes consumos + {num((1 - tipo.peso_red_otorgada) * 100)} % viabilidad técnica.</>
                : <>Igual a la viabilidad técnica.</>}
          </span>
        </li>
        <li>
          <strong>Rentabilidad (VAN)</strong>
          <span>
            Ingresos por alquiler menos CAPEX y OPEX. La energía depende del PUE (clima) y de la luz real de los últimos 12 meses
            {precio != null && <> ({num(precio, 1)} €/MWh)</>}; la previsión del precio solo se usa en los escenarios de la ficha.
          </span>
        </li>
        <li>
          <strong>Clase</strong>
          <span className="decision-clases">
            {CLASES.map((c) => <span key={c}><IconoClase clase={c} tam={14} /> {NOMBRE_CLASE[c]}</span>)}
          </span>
          <span>
            Alta, media y baja son los tercios de la idoneidad entre las provincias viables con VAN positivo; descartada si no es
            viable o pierde dinero; como mucho «baja» si no llega la red o la mano de obra para la obra.
          </span>
        </li>
      </ol>
    </section>
  );
}

function textoImportancia(f: ImportanciaModelo): string {
  const partes = [f.variante];
  if (f.spearman != null) partes.push(`orden: correlación ${num(f.spearman, 2)}`);
  if (f.max_salto_puesto) partes.push(`mayor salto ${num(f.max_salto_puesto)} ${f.max_salto_puesto === 1 ? "puesto" : "puestos"}`);
  return partes.join(" · ");
}

const nombreClase = (c: string | null) => (c ? NOMBRE_CLASE[c as ClaseRentabilidad] ?? c : "sin clase");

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
        <Barra key={f.id} etiqueta={f.nombre + (f.tipo === "dato" ? " · dato" : "")} valor={f.cambian_clase} max={PROVINCIAS}
          texto={`${num(f.cambian_clase)} de ${PROVINCIAS}`} nota={textoImportancia(f)} />
      ))}
    </div>
  );
  return (
    <section className="bloque" aria-labelledby="modelos-importancia">
      <h3 id="modelos-importancia">
        Cuánto decide cada modelo <span className="h-nota">CPD {tipo.nombre} · provincias que cambian de clase</span>
      </h3>
      <p className="dato-linea">
        Se repite el cálculo completo del mapa quitando o cambiando una sola entrada y se cuentan las provincias que cambian de
        clase. Mide cuánto pesa cada modelo en la decisión, no cuánto acierta. La correlación compara el orden de las 52
        provincias con el publicado (1 = mismo orden).
      </p>
      {decision.length > 0 && <><h4 className="datos-h4">Entran en la clase publicada</h4>{grupo(decision)}</>}
      {escenario.length > 0 && (
        <>
          <h4 className="datos-h4">Si el VAN usara el precio previsto</h4>
          <p className="dato-linea">
            El mapa usa la media real de 12 meses porque la previsión del precio no llega al {ACIERTO_MINIMO} %; esto dice cuánto
            cambiaría el mapa si se usara.
          </p>
          {grupo(escenario)}
        </>
      )}
      {conCambios.length > 0 && (
        <details className="importancia-cambios">
          <summary>Qué provincias cambian</summary>
          <ul>
            {conCambios.map((f) => (
              <li key={f.id}>
                <span className="importancia-variante">{f.nombre}</span>
                <span className="importancia-detalle">{f.variante}</span>
                {transiciones(f).map(([clave, t]) => (
                  <p key={clave} className="importancia-cambio">
                    <span className="importancia-paso">
                      <IconoClase clase={t.de as ClaseRentabilidad} tam={12} /> {nombreClase(t.de)}
                      {" → "}<IconoClase clase={(t.a ?? null) as ClaseRentabilidad | null} tam={12} /> {nombreClase(t.a)}
                      <strong> ({num(t.provincias.length)})</strong>
                    </span>{" "}
                    {t.provincias.join(", ")}
                  </p>
                ))}
              </li>
            ))}
          </ul>
        </details>
      )}
      {contexto.length > 0 && (
        <p className="dato-linea">
          No cambian la clase: {contexto.map((f) => minuscula(f.nombre)).join("; ")}. Se muestran en la ficha de cada
          provincia como contexto o alimentan a otro modelo.
        </p>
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
          <th scope="col">Candidato</th>
          {clasificador
            ? <><th scope="col">Log-loss</th><th scope="col">ROC-AUC</th><th scope="col">Acierto (0,5)</th></>
            : <><th scope="col">Validación</th><th scope="col">Prueba</th></>}
        </tr>
      </thead>
      <tbody>
        {candidatos.map((c) => (
          <tr key={c.modelo} className={c.elegido ? "es-elegido" : undefined}>
            <th scope="row">
              {nombreCandidato(c.modelo, nombres)}
              {c.elegido ? <small>elegido</small> : c.enCombinacion ? <small>en la combinación</small> : null}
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

function FichaTecnica({ ficha, filas, tipo, previsiones, prediccion }: {
  ficha: FichaModelo; filas: EvaluacionModelo[]; tipo: TipoCpd | undefined; previsiones: Previsiones; prediccion: Prediccion | undefined;
}) {
  const nombres = previsiones.nombresModelo;
  const ablacion = (tipo?.importancia ?? []).filter((f) => ficha.importancia.includes(f.id));
  return (
    <div className="modelo-detalle ficha-modelo">
      <p className="ficha-pregunta">{ficha.pregunta}</p>

      <h4 className="datos-h4">Para qué se usa</h4>
      <p>{ficha.usoTexto}</p>
      {ablacion.length > 0 && (
        <ul className="modelo-metodos">
          {ablacion.map((f) => (
            <li key={f.id}>{f.variante}: cambian de clase <strong>{num(f.cambian_clase)} de {PROVINCIAS}</strong> provincias (CPD {tipo?.nombre}).</li>
          ))}
        </ul>
      )}

      <h4 className="datos-h4">Datos</h4>
      <table className="datos-tabla ficha-datos">
        <thead>
          <tr><th scope="col">Dato y fuente</th><th scope="col">Periodo</th><th scope="col">Valores</th><th scope="col">Series</th></tr>
        </thead>
        <tbody>
          {ficha.datos.map((d) => (
            <tr key={d.fuente + d.variable}>
              <th scope="row">{d.variable}{d.unidad && <> ({d.unidad})</>}<small>{d.fuente}</small></th>
              <td>{d.desde && d.hasta ? (d.desde === d.hasta ? d.desde : `${d.desde} a ${d.hasta}`) : "fijo"}</td>
              <td>{d.observaciones == null ? "—" : num(d.observaciones)}</td>
              <td>{d.series == null ? "1" : num(d.series)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="ficha-nota">Valores no vacíos en la tabla curada. Series: provincias, comunidades o cuencas (1 = dato nacional).</p>

      <h4 className="datos-h4">Método</h4>
      <p>{ficha.metodo}</p>
      {ficha.grupos.map((g) => g.elegido && (
        <div key={g.etiqueta ?? "unico"} className="ficha-elegido">
          <p>
            {g.etiqueta && <>{g.etiqueta} · </>}Elegido: <strong>{nombreCandidato(g.elegido, nombres)}</strong>
            {g.elegido === "combinacion" && g.miembros.length > 0 && <>, media de las previsiones de {g.miembros.length}:</>}
          </p>
          {g.elegido === "combinacion" && g.miembros.length > 0 ? (
            <ul className="modelo-metodos">
              {g.miembros.map((m) => <li key={m}><strong>{nombreCandidato(m, nombres)}</strong>{describir(m) && <> · {describir(m)}</>}</li>)}
            </ul>
          ) : describir(g.elegido) && <p>{describir(g.elegido)}</p>}
        </div>
      ))}

      <h4 className="datos-h4">Cálculo</h4>
      {ficha.calculo.map((c) => <p key={c} className="ficha-calculo">{c}</p>)}

      <h4 className="datos-h4">Evaluación</h4>
      <p>{ficha.evaluacion}</p>
      {filas.map((f) => (
        <div key={f.modelo} className="ficha-evaluacion">
          <p><strong>{f.modelo}</strong> · {f.estado}</p>
          <NotasEvaluacion fila={f} previsiones={previsiones} prediccion={prediccion} conFormula={false} />
        </div>
      ))}

      {ficha.grupos.some((g) => g.candidatos.length > 0) && <h4 className="datos-h4">Candidatos probados</h4>}
      {ficha.grupos.map((g) => g.candidatos.length > 0 && (
        <div key={g.etiqueta ?? "unico"} className="ficha-grupo">
          {g.etiqueta && <p className="ficha-grupo-titulo">{g.etiqueta}</p>}
          <TablaCandidatos candidatos={g.candidatos} nombres={nombres} />
        </div>
      ))}

      <h4 className="datos-h4">Limitaciones</h4>
      <p>{ficha.limitaciones}</p>
    </div>
  );
}

/** Una fila por modelo con su ficha técnica desplegable. */
export function ListaFichas({ fichas, control, previsiones, prediccion, tipo }: {
  fichas: FichaModelo[]; control: EvaluacionModelo[]; previsiones: Previsiones; prediccion: Prediccion | undefined; tipo: TipoCpd | undefined;
}) {
  const ordenadas = [...fichas].sort((a, b) => ORDEN_USO[a.uso] - ORDEN_USO[b.uso]);
  return (
    <>
      <div className="modelo-columnas modelo-columnas-ficha modelo-cabecera" aria-hidden="true">
        <span>Modelo y uso</span><span>Peor acierto</span>
      </div>
      {ordenadas.map((ficha) => {
        const filas = control.filter((f) => ficha.filas.includes(f.modelo));
        const peores = filas.map(peorAcierto).filter((v): v is number => v != null);
        const peor = peores.length ? Math.min(...peores) : null;
        return (
          <details className="modelo-fila" key={ficha.id}>
            <summary className="modelo-columnas modelo-columnas-ficha">
              <span className="modelo-nombre">{ficha.nombre}<small>{ficha.usoEtiqueta}</small></span>
              <span className="modelo-cifra"><span className="sr-only">Peor acierto </span>{porcentaje(peor)}</span>
            </summary>
            <FichaTecnica ficha={ficha} filas={filas} tipo={tipo} previsiones={previsiones} prediccion={prediccion} />
          </details>
        );
      })}
    </>
  );
}
