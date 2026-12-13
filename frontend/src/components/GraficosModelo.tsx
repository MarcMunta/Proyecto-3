/**
 * Gráficos de la ficha de cada modelo: qué sale (la serie real y prevista, o el valor de cada provincia) y por qué se
 * eligió (el acierto de cada candidato probado). Solo dibujan cifras ya publicadas en previsiones.json y en el mapa.
 */
import type { ReactElement } from "react";
import type { Prediccion, ProvinciaPrediccion } from "../data/prediccion";
import type { CandidatoFicha, FichaModelo, Previsiones, SeriePrevista } from "../data/previsiones";
import { ACIERTO_MINIMO } from "../data/previsiones";
import { num } from "../format";
import { t, td } from "../i18n";
import { GraficoPrevision } from "./GraficoPrevision";
import { conGlosario, nombreModelo } from "./Glosario";
import { pctN } from "./EvaluacionesModelos";
import { Barra } from "./Piezas";
import { SerieLuz } from "./PrecioLuz";

const peor = (s: { aciertoValidacion: number | null; aciertoTest: number | null }) => {
  const v = [s.aciertoValidacion, s.aciertoTest].filter((x): x is number => x != null);
  return v.length ? Math.min(...v) : null;
};
const nota = (s: SeriePrevista) => {
  const p = peor(s);
  return p == null ? undefined : t(`Acierto ${num(p, 1)} %${p < ACIERTO_MINIMO ? `, por debajo del ${ACIERTO_MINIMO} % exigido: solo orienta` : ""}`,
    `Accuracy ${num(p, 1)}%${p < ACIERTO_MINIMO ? `, below the required ${ACIERTO_MINIMO}%: indicative only` : ""}`);
};

/**
 * Serie real (azul) y prevista (rosa, con su banda y la tabla «Ver los datos») del modelo, para la provincia de ejemplo, su
 * comunidad o su cuenca. Null si el modelo no publica una serie.
 */
export function serieModelo({ ficha, previsiones, d }: { ficha: FichaModelo; previsiones: Previsiones; d: ProvinciaPrediccion | undefined }): ReactElement | null {
  const ccaa = d?.codigo_ccaa ?? null;
  switch (ficha.id) {
    case "generacion_renovable": {
      const s = ccaa ? previsiones.generacion.get(ccaa) : undefined;
      return s ? <GraficoPrevision titulo={t(`Generación renovable de ${s.nombre}`, `Renewable generation in ${s.nombre}`)} historia={s.historia} prevision={s.prevision} unidad="GWh" escala={1000} nota={nota(s)} /> : null;
    }
    case "demanda": {
      const s = ccaa ? previsiones.demanda.get(ccaa) : undefined;
      return s ? <GraficoPrevision titulo={t(`Demanda eléctrica de ${s.nombre}`, `Electricity demand of ${s.nombre}`)} historia={s.historia} prevision={s.prevision} unidad="GWh" escala={1000} nota={nota(s)} /> : null;
    }
    case "temperatura": {
      const s = d ? previsiones.temperatura.get(d.codigo) : undefined;
      return s ? <GraficoPrevision titulo={t(`Temperatura media en ${s.nombre}`, `Mean temperature in ${s.nombre}`)} historia={s.historia} prevision={s.prevision} unidad="°C" decimales={1} nota={nota(s)} /> : null;
    }
    case "reservas": {
      const ambito = d?.ambito_hidrografico ?? null;
      const s = ambito ? previsiones.reservas.get(ambito) : undefined;
      return s ? <GraficoPrevision titulo={t(`Reserva de los embalses (${ambito})`, `Reservoir level (${ambito})`)} historia={s.historia} prevision={s.prevision} unidad={t("% de la capacidad", "% of capacity")} nota={nota(s)} /> : null;
    }
    case "precio_luz_dia":
    case "precio_luz_anio":
      return previsiones.precioLuz ? <SerieLuz luz={previsiones.precioLuz} plazo={ficha.id === "precio_luz_dia" ? "dia" : "anio"} /> : null;
    default:
      return null;
  }
}

interface Salida { titulo: string; unidad: string; decimales: number; valor: (d: ProvinciaPrediccion) => number | null | undefined }

/** Qué sale del modelo en cada provincia, para los modelos sin serie temporal publicada. */
function salidaDe(ficha: FichaModelo): Salida | null {
  switch (ficha.id) {
    case "operacion": return { titulo: t("PUE del CPD por provincia", "Data-centre PUE by province"), unidad: "", decimales: 2, valor: (d) => d.pue };
    case "generacion_renovable":
      return { titulo: t("Renovable generada frente a la demanda, por provincia", "Renewable generation against demand, by province"), unidad: "%", decimales: 0, valor: (d) => d.cobertura_renovable_pct };
    default: return null;
  }
}

/** Una fila de puntos con las 52 provincias: dónde cae la de ejemplo frente a la mínima y la máxima. */
export function SalidaProvincias({ ficha, prediccion, d }: {
  ficha: FichaModelo; prediccion: Prediccion; d: ProvinciaPrediccion | undefined;
}) {
  const titulo = `salida-${ficha.id}`;
  const salida = salidaDe(ficha);
  if (!salida) return null;
  const puntos = [...prediccion.provincias.values()]
    .map((p) => ({ p, v: salida.valor(p) }))
    .filter((x): x is { p: ProvinciaPrediccion; v: number } => x.v != null && Number.isFinite(x.v))
    .sort((a, b) => a.v - b.v);
  if (puntos.length < 2) return null;
  const min = puntos[0]!, max = puntos[puntos.length - 1]!;
  const W = 460, H = 96, L = 12, R = 12, Y = 40;
  const x = (v: number) => L + ((v - min.v) / (max.v - min.v || 1)) * (W - L - R);
  const fmt = (v: number) => `${num(v, salida.decimales)}${salida.unidad ? ` ${salida.unidad}` : ""}`;
  const elegido = d ? puntos.find((q) => q.p.codigo === d.codigo) : undefined;
  return (
    <figure className="salida" aria-labelledby={titulo}>
      <figcaption id={titulo} className="salida-titulo">{salida.titulo}</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img"
        aria-label={t(`${salida.titulo}: de ${fmt(min.v)} en ${min.p.nombre} a ${fmt(max.v)} en ${max.p.nombre}${elegido ? `; ${elegido.p.nombre}, ${fmt(elegido.v)}` : ""}`,
          `${salida.titulo}: from ${fmt(min.v)} in ${min.p.nombre} to ${fmt(max.v)} in ${max.p.nombre}${elegido ? `; ${elegido.p.nombre}, ${fmt(elegido.v)}` : ""}`)}>
        <line x1={L} x2={W - R} y1={Y} y2={Y} className="salida-eje" />
        {puntos.map(({ p, v }) => (
          <circle key={p.codigo} cx={x(v)} cy={Y} r={p.codigo === elegido?.p.codigo ? 6 : 4.5}
            className={p.codigo === elegido?.p.codigo ? "salida-punto es-elegido" : "salida-punto"}>
            <title>{`${p.nombre}: ${fmt(v)}`}</title>
          </circle>
        ))}
        {elegido && (
          <text x={Math.min(Math.max(x(elegido.v), L + 40), W - R - 40)} y={Y - 14} textAnchor="middle" className="salida-et es-elegido">
            {elegido.p.nombre} · {fmt(elegido.v)}
          </text>
        )}
        <text x={L} y={Y + 26} className="salida-et">{fmt(min.v)}</text>
        <text x={L} y={Y + 42} className="salida-sub">{min.p.nombre}</text>
        <text x={W - R} y={Y + 26} textAnchor="end" className="salida-et">{fmt(max.v)}</text>
        <text x={W - R} y={Y + 42} textAnchor="end" className="salida-sub">{max.p.nombre}</text>
      </svg>
    </figure>
  );
}

/**
 * Por qué se eligió este modelo: el acierto de cada candidato probado en validación (hueco) y en prueba (lleno), con el
 * mínimo exigido. El elegido va resaltado; los que entran en la media, marcados.
 */
export function CandidatosGrafico({ candidatos, nombres, etiqueta }: {
  candidatos: CandidatoFicha[]; nombres: Record<string, string>; etiqueta: string | null;
}) {
  const filas = candidatos
    .filter((c) => c.validacion != null || c.prueba != null)
    .sort((a, b) => (b.validacion ?? -1) - (a.validacion ?? -1));
  if (!filas.length) return null;
  const valores = filas.flatMap((c) => [c.validacion, c.prueba]).filter((v): v is number => v != null);
  // El eje empieza justo por debajo del peor candidato (y del mínimo exigido) para que se vean las diferencias.
  const minimo = Math.max(0, Math.min(ACIERTO_MINIMO - 5, Math.floor(Math.min(...valores) / 5) * 5));
  const pos = (v: number) => `${((Math.max(v, minimo) - minimo) / (100 - minimo)) * 100}%`;
  const paso = 100 - minimo <= 30 ? 5 : 100 - minimo <= 60 ? 10 : 20;
  const marcas: number[] = [];
  for (let v = minimo; v <= 100; v += paso) marcas.push(v);
  const negativo = valores.some((v) => v < 0);
  return (
    <figure className="candidatos">
      <figcaption className="salida-titulo">
        {etiqueta ? `${td(etiqueta)}: ` : ""}{num(filas.length)} {t("candidatos probados", "candidates tested")}
      </figcaption>
      <div className="aciertos">
        <div className="aciertos-fila aciertos-cab" aria-hidden="true">
          <span />
          <span className="aciertos-eje">{marcas.map((v) => <span key={v} style={{ left: pos(v) }}>{v}</span>)}</span>
          <span />
        </div>
        <ul>
          {filas.map((c) => {
            const p = c.prueba ?? c.validacion!;
            return (
              <li key={c.modelo} className={`aciertos-fila ${c.elegido ? "es-elegido" : c.enCombinacion ? "es-miembro" : ""}`}>
                <span className="aciertos-nombre">
                  {conGlosario(td(nombreModelo(c.modelo, nombres)))}
                  {c.elegido ? <small>{t("elegido", "chosen")}</small> : c.enCombinacion ? <small>{t("en la media", "in the mean")}</small> : null}
                </span>
                <span className="aciertos-pista" aria-hidden="true">
                  <i className="aciertos-umbral" style={{ left: pos(ACIERTO_MINIMO) }} />
                  {c.validacion != null && c.prueba != null && (
                    <i className="aciertos-tramo" style={{
                      left: pos(Math.min(c.validacion, c.prueba)),
                      width: `calc(${pos(Math.max(c.validacion, c.prueba))} - ${pos(Math.min(c.validacion, c.prueba))})`,
                    }} />
                  )}
                  {c.validacion != null && <i className="aciertos-val" style={{ left: pos(c.validacion) }} />}
                  {c.prueba != null && <i className="aciertos-test" style={{ left: pos(c.prueba) }} />}
                </span>
                <span className="aciertos-v">
                  {pctN(p, 1)}
                  <span className="sr-only">
                    {c.validacion != null ? `, ${t("validación", "validation")} ${pctN(c.validacion, 1)}` : ""}
                    {c.prueba != null ? `, ${t("prueba", "test")} ${pctN(c.prueba, 1)}` : ""}
                  </span>
                </span>
              </li>
            );
          })}
        </ul>
        <p className="aciertos-leyenda">
          <span><i className="aciertos-val" aria-hidden="true" /> {conGlosario(t("validación", "validation"))} {t("(con ella se elige)", "(used to choose)")}</span>
          <span><i className="aciertos-test" aria-hidden="true" /> {conGlosario(t("prueba", "test"))} {t("(examen final)", "(final exam)")}</span>
          <span><i className="aciertos-umbral-ley" aria-hidden="true" /> {t(`${ACIERTO_MINIMO} % exigido`, `${ACIERTO_MINIMO}% required`)}</span>
          {negativo && <span>{t("Por debajo de 0 %, se equivoca en más de lo que vale el dato.", "Below 0%, it is wrong by more than the figure itself.")}</span>}
        </p>
      </div>
    </figure>
  );
}

/** Candidatos que dan una probabilidad: su error (log-loss × 1.000) en validación, del que menos falla al que más. */
export function CandidatosError({ candidatos, nombres }: { candidatos: CandidatoFicha[]; nombres: Record<string, string> }) {
  const filas = candidatos.flatMap((c) => (c.devianza == null ? [] : [{ ...c, error: c.devianza }])).sort((a, b) => a.error - b.error);
  if (!filas.length) return null;
  const max = Math.max(...filas.map((c) => c.error)) * 1.05;
  return (
    <figure className="candidatos">
      <figcaption className="salida-titulo">{conGlosario(t("Error de la probabilidad de cada candidato (log-loss × 1.000)", "Error in the probability of each candidate (log loss × 1,000)"))}</figcaption>
      <div className="barras examen-barras">
        {filas.map((c) => (
          <div key={c.modelo} className={c.elegido ? "es-modelo" : undefined}>
            <Barra etiqueta={td(nombreModelo(c.modelo, nombres))} valor={c.error} max={max} texto={num(c.error, 1)} />
          </div>
        ))}
      </div>
    </figure>
  );
}
