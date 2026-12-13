/**
 * El precio de la luz con el mismo método a dos plazos: mañana (acierta) y dentro de un año (no sirve). Enseña hasta
 * dónde llega, por qué y para qué vale. Rosa = previsto, azul = real, gris = la mejor regla sin entrenar.
 */
import { useId, useState, type KeyboardEvent, type PointerEvent } from "react";
import type { EstrategiaAhorro, PlazoLuz, PrecioLuz as DatosLuz } from "../data/luz";
import { ultimoPlazoUtil } from "../data/luz";
import { ACIERTO_MINIMO } from "../data/previsiones";
import { num } from "../format";
import { localeActivo, t, td } from "../i18n";
import { pIgual } from "./EstadisticaModelo";
import { pctN } from "./EvaluacionesModelos";
import { conGlosario, nombreModelo } from "./Glosario";
import { ejeRedondo, useAncho } from "./GraficoPrevision";
import { Barra } from "./Piezas";

type Trazo = "real" | "prev" | "regla";
interface SerieLinea { trazo: Trazo; nombre: string; valores: (number | null)[] }

const MARGEN = { arriba: 14, derecha: 14, abajo: 24, izquierda: 40 };
const ANCHO_TIP = 172;

/** «2026-11-14» → «14 nov» (o «14 de noviembre de 2026» con `largo`). */
function dia(fecha: string, largo = false): string {
  return new Intl.DateTimeFormat(localeActivo(), { day: "numeric", month: largo ? "long" : "short", year: largo ? "numeric" : undefined, timeZone: "UTC" })
    .format(new Date(`${fecha}T00:00:00Z`));
}

/** Líneas sobre un mismo eje, con cruz y recuadro de valores al pasar el ratón, tocar o usar las flechas. */
function GraficoLineas({ titulo, descripcion, puntos, marcas, series, max, unidad, decimales, umbral, marcadores = false, alto = 200 }: {
  titulo: string; descripcion: string;
  /** Nombre de cada posición del eje X (para el recuadro). */
  puntos: string[];
  marcas: { i: number; texto: string }[];
  series: SerieLinea[]; max: number; unidad: string; decimales: number;
  umbral?: { valor: number; texto: string }; marcadores?: boolean; alto?: number;
}) {
  const id = useId();
  const [refMarco, medido] = useAncho();
  const [activo, setActivo] = useState<number | null>(null);
  const n = puntos.length;
  if (n < 2) return null;
  const w = Math.max(medido || 480, 250);
  const ancho = w - MARGEN.izquierda - MARGEN.derecha;
  const eje = ejeRedondo(0, max);
  const x = (i: number) => MARGEN.izquierda + (i / (n - 1)) * ancho;
  const y = (v: number) => MARGEN.arriba + (1 - v / eje.fin) * (alto - MARGEN.arriba - MARGEN.abajo);
  const ruta = (valores: (number | null)[]) => valores.reduce<{ d: string; corte: boolean }>((r, v, i) => (v == null
    ? { d: r.d, corte: true } : { d: `${r.d}${r.corte ? "M" : "L"}${x(i).toFixed(1)},${y(v).toFixed(1)}`, corte: false }), { d: "", corte: true }).d;
  const senalar = (e: PointerEvent<SVGSVGElement>) => {
    const caja = e.currentTarget.getBoundingClientRect();
    setActivo(Math.min(n - 1, Math.max(0, Math.round(((e.clientX - caja.left - MARGEN.izquierda) / ancho) * (n - 1)))));
  };
  const teclado = (e: KeyboardEvent<SVGSVGElement>) => {
    const destino = { ArrowRight: Math.min(n - 1, (activo ?? -1) + 1), ArrowLeft: Math.max(0, (activo ?? n) - 1), Home: 0, End: n - 1 }[e.key];
    if (destino != null) { e.preventDefault(); setActivo(destino); } else if (e.key === "Escape") setActivo(null);
  };
  const tipX = activo == null ? 0 : Math.max(0, x(activo) + 12 + ANCHO_TIP > w ? x(activo) - 12 - ANCHO_TIP : x(activo) + 12);
  return (
    <figure className="grafico-prevision luz-grafico" aria-labelledby={`${id}-t`}>
      <figcaption id={`${id}-t`} className="salida-titulo">{conGlosario(titulo)}</figcaption>
      <div className="gp-marco" ref={refMarco}>
        <svg width={w} height={alto} viewBox={`0 0 ${w} ${alto}`} role="img" tabIndex={0} aria-label={descripcion}
          onPointerMove={senalar} onPointerDown={senalar} onPointerLeave={() => setActivo(null)} onKeyDown={teclado} onBlur={() => setActivo(null)}>
          {eje.marcas.map((m) => (
            <g key={m}>
              <line x1={MARGEN.izquierda} x2={w - MARGEN.derecha} y1={y(m)} y2={y(m)} className="gp-rejilla" />
              <text x={MARGEN.izquierda - 8} y={y(m)} className="gp-eje" textAnchor="end" dominantBaseline="middle">{num(m)}</text>
            </g>
          ))}
          {marcas.map((m) => <text key={m.i} x={x(m.i)} y={alto - 5} className="gp-eje" textAnchor="middle">{m.texto}</text>)}
          {umbral && (
            <>
              <line x1={MARGEN.izquierda} x2={w - MARGEN.derecha} y1={y(umbral.valor)} y2={y(umbral.valor)} className="gp-hoy" />
              <text x={w - MARGEN.derecha} y={y(umbral.valor) - 5} className="gp-eje" textAnchor="end">{umbral.texto}</text>
            </>
          )}
          {series.map((s) => <path key={s.nombre} d={ruta(s.valores)} className={`luz-linea es-${s.trazo}`} />)}
          {marcadores && series.map((s) => s.valores.map((v, i) => v != null && <circle key={`${s.nombre}-${i}`} cx={x(i)} cy={y(v)} r={4} className={`gp-punto luz-punto es-${s.trazo}`} />))}
          {activo != null && (
            <g pointerEvents="none" aria-hidden="true">
              <line x1={x(activo)} x2={x(activo)} y1={MARGEN.arriba} y2={alto - MARGEN.abajo} className="gp-cruz" />
              {series.map((s) => s.valores[activo] != null && <circle key={s.nombre} cx={x(activo)} cy={y(s.valores[activo]!)} r={4.5} className={`gp-punto luz-punto es-${s.trazo}`} />)}
            </g>
          )}
        </svg>
        {activo != null && (
          <div className="gp-tip" style={{ left: tipX, width: ANCHO_TIP }} role="status">
            <span className="gp-tip-mes">{puntos[activo]}</span>
            {series.map((s) => s.valores[activo] != null && (
              <span key={s.nombre} className="gp-tip-fila"><i className={`luz-ley es-${s.trazo}`} aria-hidden="true" />{s.nombre} <strong>{num(s.valores[activo], decimales)}</strong></span>
            ))}
            <span className="gp-tip-int">{unidad}</span>
          </div>
        )}
      </div>
      <p className="gp-leyenda">
        {series.map((s) => <span key={s.nombre}><i className={`luz-ley es-${s.trazo}`} aria-hidden="true" /> {s.nombre}</span>)}
        <span>{unidad}</span>
      </p>
    </figure>
  );
}

/** Los últimos 90 días: el precio real y el que el modelo había previsto, el día antes o un año antes (misma escala). */
export function SerieLuz({ luz, plazo }: { luz: DatosLuz; plazo: "dia" | "anio" }) {
  const s = luz.serie;
  if (s.length < 2) return null;
  const max = Math.max(...s.flatMap((p) => [p.real, p.dia ?? 0, p.anio ?? 0]));
  const marcas = s.flatMap((p, i) => (p.fecha.endsWith("-01") ? [{ i, texto: dia(p.fecha) }] : []));
  const cuando = plazo === "dia" ? t("el día antes", "the day before") : t("un año antes", "a year before");
  const titulo = t(`Precio real y previsto ${cuando}, últimos ${num(s.length)} días`, `Actual price and price forecast ${cuando}, last ${num(s.length)} days`);
  const conDato = s.filter((p) => p[plazo] != null);
  const error = conDato.reduce((a, p) => a + Math.abs(p.real - p[plazo]!), 0) / Math.max(1, conDato.length);
  return (
    <GraficoLineas titulo={titulo} puntos={s.map((p) => dia(p.fecha, true))} marcas={marcas} max={max} unidad="€/MWh" decimales={0}
      descripcion={t(`${titulo}. Se separan ${num(error, 0)} €/MWh de media. Flechas izquierda y derecha para recorrer los días.`,
        `${titulo}. They differ by ${num(error, 0)} €/MWh on average. Use the left and right arrows to move through the days.`)}
      series={[
        { trazo: "real", nombre: t("real", "actual"), valores: s.map((p) => p.real) },
        { trazo: "prev", nombre: t(`previsto ${cuando}`, `forecast ${cuando}`), valores: s.map((p) => p[plazo]) },
      ]} />
  );
}

/** Acierto del modelo y de la mejor regla sin entrenar según los días vista. */
export function PlazosLuz({ luz }: { luz: DatosLuz }) {
  const p = luz.plazos;
  const titulo = t("Acierto en el último año, según los días vista", "Accuracy over the last year, by days ahead");
  return (
    <GraficoLineas titulo={titulo} alto={232} marcadores max={100} unidad="%" decimales={1}
      descripcion={t(`${titulo}. A 1 día, ${pctN(p[0]!.acierto.prueba, 1)}; a ${num(p.at(-1)!.dias)} días, ${pctN(p.at(-1)!.acierto.prueba, 1)}.`,
        `${titulo}. At 1 day, ${pctN(p[0]!.acierto.prueba, 1)}; at ${num(p.at(-1)!.dias)} days, ${pctN(p.at(-1)!.acierto.prueba, 1)}.`)}
      puntos={p.map((h) => t(`${num(h.dias)} ${h.dias === 1 ? "día" : "días"} antes`, `${num(h.dias)} ${h.dias === 1 ? "day" : "days"} before`))}
      marcas={p.map((h, i) => ({ i, texto: num(h.dias) }))}
      umbral={{ valor: ACIERTO_MINIMO, texto: t(`${ACIERTO_MINIMO} % exigido`, `${ACIERTO_MINIMO}% required`) }}
      series={[
        { trazo: "prev", nombre: t("modelo", "model"), valores: p.map((h) => h.acierto.prueba) },
        { trazo: "regla", nombre: t("mejor regla sin entrenar", "best untrained rule"), valores: p.map((h) => h.aciertoRegla.prueba) },
      ]} />
  );
}

/** Una de las dos mitades del duelo: el plazo, su acierto, el veredicto frente a la regla y los últimos 90 días. */
function Mitad({ luz, plazo, nombres }: { luz: DatosLuz; plazo: PlazoLuz; nombres: Record<string, string> }) {
  const regla = td(nombreModelo(plazo.regla, nombres)).toLowerCase();
  const manana = plazo.dias === 1;
  return (
    <div className={`luz-mitad ${plazo.gana ? "es-bueno" : "es-flojo"}`}>
      <h4 className="examen-titulo">{manana ? t("Previsto el día antes", "Forecast the day before") : t("Previsto un año antes", "Forecast a year before")}</h4>
      <p className="luz-cifra">
        <strong>{pctN(plazo.acierto.prueba, 1)}</strong>
        <span>{conGlosario(t("de acierto en el último año", "accuracy over the last year"))}</span>
      </p>
      <p className="luz-veredicto">
        <strong>{plazo.gana ? t("Gana a la mejor regla.", "It beats the best rule.") : t("No gana a la mejor regla.", "It does not beat the best rule.")}</strong>{" "}
        {conGlosario(plazo.gana
          ? t(`La regla es «${regla}» y acierta un ${pctN(plazo.aciertoRegla.prueba, 1)}. La ventaja no es azar (${pIgual(plazo.pValor)}).`,
            `The rule is “${regla}” and is ${pctN(plazo.aciertoRegla.prueba, 1)} accurate. The advantage is not chance (${pIgual(plazo.pValor)}).`)
          : t(`La regla es «${regla}». En validación quedan casi igual: ${pctN(plazo.acierto.validacion, 1)} el modelo y ${pctN(plazo.aciertoRegla.validacion, 1)} la regla (${pIgual(plazo.pValor)}).`,
            `The rule is “${regla}”. In validation they are nearly level: ${pctN(plazo.acierto.validacion, 1)} the model and ${pctN(plazo.aciertoRegla.validacion, 1)} the rule (${pIgual(plazo.pValor)}).`))}
      </p>
      <SerieLuz luz={luz} plazo={manana ? "dia" : "anio"} />
    </div>
  );
}

/** Cuánto se equivoca el modelo para mañana si se le quita cada dato (error = 100 − acierto). */
function QuePasaSin({ luz, manana }: { luz: DatosLuz; manana: PlazoLuz }) {
  const filas = [
    { id: "modelo", nombre: t("Con todos los datos", "With all the data"), acierto: manana.acierto.prueba },
    { id: "sin_gas", nombre: t("Sin el precio del gas", "Without the gas price"), acierto: luz.sinGas?.prueba },
    { id: "con_error", nombre: t("Con el tiempo mal previsto", "With a wrong weather forecast"), acierto: manana.conError?.prueba },
    { id: "sin_tiempo", nombre: t("Sin el tiempo de mañana", "Without tomorrow's weather"), acierto: manana.sinTiempo?.prueba },
    { id: "regla", nombre: t("Sin modelo: repetir el precio de hoy", "Without a model: repeat today's price"), acierto: manana.regla === "precio_hoy" ? manana.aciertoRegla.prueba : null },
  ].flatMap((f) => (f.acierto == null ? [] : [{ ...f, error: 100 - f.acierto }]));
  const max = Math.max(...filas.map((f) => f.error)) * 1.1;
  return (
    <figure className="candidatos">
      <figcaption className="salida-titulo">{conGlosario(t("Error para mañana si le falta un dato", "Error for tomorrow when one piece of data is missing"))}</figcaption>
      <div className="barras luz-barras">
        {filas.map((f) => <div key={f.id} className={f.id === "modelo" ? "es-modelo" : undefined}><Barra etiqueta={f.nombre} valor={f.error} max={max} texto={pctN(f.error, 1)} /></div>)}
      </div>
    </figure>
  );
}

const ESTRATEGIA = (): Record<EstrategiaAhorro, string> => ({
  perfecto: t("Sabiendo ya los precios (máximo posible)", "Already knowing the prices (best possible)"),
  modelo: t("Con el modelo", "With the model"),
  modelo_con_error: t("Con el modelo y el tiempo mal previsto", "With the model and a wrong weather forecast"),
  fin_de_semana: t("Regla: dejarlo para el fin de semana", "Rule: leave it for the weekend"),
  modelo_sin_tiempo: t("Con el modelo, sin saber el tiempo", "With the model, without the weather"),
  semana_pasada: t("Regla: los días baratos de la semana pasada", "Rule: last week's cheap days"),
});

/** Para qué sirve: lo que ahorra pasar trabajo de los 2 días más caros de la semana a los 2 más baratos. */
function AhorroLuz({ luz }: { luz: DatosLuz }) {
  if (!luz.ahorro.length) return null;
  const nombres = ESTRATEGIA();
  const max = Math.max(...luz.ahorro.map((a) => a.valor.prueba)) * 1.05;
  return (
    <figure className="candidatos">
      <figcaption className="salida-titulo">{t("Ahorro por cada MWh que se pasa de los 2 días más caros a los 2 más baratos", "Saving for each MWh moved from the 2 dearest days to the 2 cheapest")}</figcaption>
      <div className="barras luz-barras">
        {[...luz.ahorro].sort((a, b) => b.valor.prueba - a.valor.prueba).map((a) => (
          <div key={a.id} className={a.id === "modelo" ? "es-modelo" : undefined}><Barra etiqueta={nombres[a.id]} valor={a.valor.prueba} max={max} texto={`${num(a.valor.prueba, 1)} €`} /></div>
        ))}
      </div>
    </figure>
  );
}

function TablaPlazos({ luz, nombres }: { luz: DatosLuz; nombres: Record<string, string> }) {
  const doble = (p: { validacion: number; prueba: number } | null) => (p ? `${num(p.validacion, 1)} / ${num(p.prueba, 1)}` : "—");
  return (
    <details className="plegable">
      <summary>{t("Todas las cifras por días vista", "All the figures by days ahead")}</summary>
      <p className="dato-linea">{conGlosario(t("Acierto en % (validación / prueba). El tiempo solo se usa hasta 7 días vista: más lejos nadie lo conoce.", "Accuracy in % (validation / test). The weather is only used up to 7 days ahead: nobody knows it further out."))}</p>
      <div className="tabla-quitados">
        <table className="datos-tabla">
          <thead><tr>
            <th scope="col">{t("Días vista", "Days ahead")}</th><th scope="col">{t("Elegido", "Chosen")}</th><th scope="col">{t("Modelo", "Model")}</th><th scope="col">{t("Mejor regla", "Best rule")}</th>
            <th scope="col">{t("Sin el tiempo", "Without weather")}</th><th scope="col">{t("Tiempo mal previsto", "Wrong weather")}</th><th scope="col">{t("¿Gana?", "Does it win?")}</th>
          </tr></thead>
          <tbody>
            {luz.plazos.map((p) => (
              <tr key={p.dias}>
                <th scope="row">{num(p.dias)}</th><td>{td(nombreModelo(p.modelo, nombres))}</td><td>{doble(p.acierto)}</td><td>{doble(p.aciertoRegla)}</td>
                <td>{doble(p.sinTiempo)}</td><td>{doble(p.conError)}</td><td>{p.gana ? t("sí", "yes") : "no"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}

/** Sección de la página de modelos: el mismo método, un resultado bueno y otro malo, y por qué. */
export function PrecioLuz({ luz, nombres }: { luz: DatosLuz; nombres: Record<string, string> }) {
  const manana = luz.plazos.find((p) => p.dias === 1)!, anio = luz.plazos.find((p) => p.dias === 365)!;
  const util = ultimoPlazoUtil(luz);
  const gas = luz.gas.find((g) => g.dias === 1), gasAnio = luz.gas.find((g) => g.dias === 365);
  const e = luz.ejemplo;
  return (
    <section className="seccion" aria-labelledby="s-luz">
      <h3 id="s-luz" className="seccion-titulo">{t("Un modelo que acierta y otro que no: el precio de la luz", "One model that works and one that does not: the electricity price")}</h3>
      <p className="lema">{conGlosario(t("El mismo método y los mismos datos. Solo cambia con cuánta antelación se pregunta.", "The same method and the same data. The only change is how far ahead the question is asked."))}</p>
      <div className="rejilla-2 rejilla-arriba">
        <Mitad luz={luz} plazo={manana} nombres={nombres} />
        <Mitad luz={luz} plazo={anio} nombres={nombres} />
      </div>
      <div className="rejilla-2 rejilla-arriba luz-bloque">
        <PlazosLuz luz={luz} />
        <div className="pila-secciones">
          <QuePasaSin luz={luz} manana={manana} />
          <div className="examen-lectura">
            <p><strong>{t("Por qué acierta.", "Why it works.")}</strong> {conGlosario(t(
              `Con viento y sol hay mucha luz barata, y el tiempo de los próximos días se conoce. El modelo gana a la regla hasta ${num(util)} días vista, justo hasta donde llega la previsión del tiempo.`,
              `Wind and sun bring plenty of cheap power, and the weather for the next few days is known. The model beats the rule up to ${num(util)} days ahead, exactly as far as the weather forecast reaches.`))}</p>
            <p><strong>{t("Por qué falla.", "Why it fails.")}</strong> {conGlosario(t("A un año nadie sabe qué tiempo hará ese día ni a cuánto estará el gas.", "A year ahead nobody knows that day's weather or what gas will cost."))}
              {gasAnio && !gasAnio.gana && <> {conGlosario(t(`El gas también se intentó prever con un modelo y a un año acierta un ${pctN(gasAnio.acierto.prueba, 1)}, sin ganar de forma clara a repetir el último precio.`,
                `A model was also tried for gas: a year ahead it is ${pctN(gasAnio.acierto.prueba, 1)} accurate, with no clear win over repeating the last price.`))}</>}
            </p>
            {gas && !gas.gana && (
              <p><strong>{t("Un acierto alto no basta.", "High accuracy is not enough.")}</strong> {conGlosario(t(
                `El modelo del gas acierta un ${pctN(gas.acierto.prueba, 1)} para mañana, pero repetir el precio de hoy acierta un ${pctN(gas.aciertoRegla.prueba, 1)}. No aporta nada.`,
                `The gas model is ${pctN(gas.acierto.prueba, 1)} accurate for tomorrow, but repeating today's price is ${pctN(gas.aciertoRegla.prueba, 1)} accurate. It adds nothing.`))}</p>
            )}
          </div>
        </div>
      </div>
      <div className="rejilla-2 rejilla-arriba luz-bloque">
        <AhorroLuz luz={luz} />
        <div className="examen-lectura">
          <p><strong>{t("Para qué sirve.", "What it is for.")}</strong> {t("Un CPD puede dejar para los días baratos el trabajo que no corre prisa: copias de seguridad o entrenamiento de IA.", "A data centre can leave work that is not urgent for the cheap days: backups or AI training.")}
            {e && <> {t(`Si moviera un ${pctN(e.pctMovible)} de su consumo, el CPD de referencia ahorraría unos ${num(Math.round(e.eurAnio / 1e4) * 10)} mil € al año. Ese ${pctN(e.pctMovible)} es un supuesto.`,
              `If it moved ${pctN(e.pctMovible)} of its consumption, the reference data centre would save about €${num(Math.round(e.eurAnio / 1e4) * 10)} thousand a year. That ${pctN(e.pctMovible)} is an assumption.`)}</>}
          </p>
          <p><strong>{t("Qué no hace.", "What it does not do.")}</strong> {conGlosario(t("No cambia el color del mapa ni entra en el VAN, que usa el precio real de los últimos 12 meses.", "It does not change the map colour or enter the NPV, which uses the actual price of the last 12 months."))}</p>
          <p><strong>{t("Límites.", "Limits.")}</strong> {conGlosario(t(
            `Se examina con el tiempo que hizo de verdad, porque no hay guardadas previsiones antiguas.${manana.conError ? ` Con el tiempo mal previsto a propósito, el acierto para mañana baja a ${pctN(manana.conError.prueba, 1)}.` : ""} Además, el mercado ya publica el precio de mañana a mediodía: lo que aporta el modelo son los días siguientes.`,
            `It is tested with the weather that actually happened, because no old forecasts are stored.${manana.conError ? ` With a deliberately wrong forecast, accuracy for tomorrow falls to ${pctN(manana.conError.prueba, 1)}.` : ""} Also, the market already publishes tomorrow's price around midday: what the model adds is the days after that.`))}</p>
        </div>
      </div>
      <TablaPlazos luz={luz} nombres={nombres} />
    </section>
  );
}
