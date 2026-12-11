/**
 * Estadística de cada modelo en su ficha: si acierta más que una referencia ingenua por algo más que azar
 * (significancia) y cuánto mueve la rentabilidad (regresión lineal del VAN de las provincias sobre su salida).
 * Solo dibuja cifras publicadas: cpd.modelos.significancia (contrastes) y frontend/scripts/simular_provincias.py
 * (regresión del VAN de cada tipo de CPD y salida de cada modelo por provincia).
 */
import { useId } from "react";
import type { Prediccion, ProvinciaPrediccion } from "../data/prediccion";
import type { ContrasteModelo, FichaModelo } from "../data/previsiones";
import { num } from "../format";
import { t, td } from "../i18n";
import { conGlosario, nombreModelo } from "./Glosario";
import { etiquetaCpd } from "./EvaluacionesModelos";

const ALFA = 0.05;

/** p-valor legible: «< 0,001», «0,003», «0,16». */
export function textoP(p: number | null): string {
  if (p == null) return "—";
  if (p < 0.001) return `< ${num(0.001, 3)}`;
  return num(p, p < 0.01 ? 3 : 2);
}

/** «p = 0,02» o «p < 0,001». */
export const pIgual = (p: number | null) => (p != null && p < 0.001 ? `p ${textoP(p)}` : `p = ${textoP(p)}`);

/** Posición (%) de un p-valor en una escala logarítmica de 0,0001 a 1: así se ve lo lejos que queda del 0,05. */
const posP = (p: number) => `${((Math.log10(Math.min(Math.max(p, 1e-4), 1)) + 4) / 4) * 100}%`;
const MARCAS_P = [0.001, 0.01, 0.05, 1];
const decimalesMarca = (m: number) => (m < 0.01 ? 3 : m < 0.1 ? 2 : m < 1 ? 1 : 0);

/** ¿Acierta más que la referencia ingenua por algo más que azar? Veredicto, p-valor sobre su escala y detalle. */
export function ContrasteTarjeta({ contraste, etiqueta, nombres, elegido }: {
  contraste: ContrasteModelo | null; etiqueta: string | null; nombres: Record<string, string>; elegido?: string | null;
}) {
  const titulo = `${t("¿Acierta más que la referencia ingenua?", "Is it more accurate than the naive baseline?")}${etiqueta ? ` · ${td(etiqueta)}` : ""}`;
  if (!contraste) {
    return (
      <figure className="contraste es-vacio">
        <figcaption className="salida-titulo">{conGlosario(titulo)}</figcaption>
        <p className="contraste-veredicto"><strong>{elegido ? t("Es la referencia", "It is the baseline") : t("Sin contraste", "No test")}</strong></p>
        <p className="contraste-detalle">
          {conGlosario(elegido
            ? t(`El mejor candidato ya es una referencia ingenua («${td(nombreModelo(elegido, nombres))}»): no tiene que superar a nadie.`,
              `The best candidate is already a naive baseline (“${td(nombreModelo(elegido, nombres))}”): it does not have to beat anyone.`)
            : t("No hay una referencia ingenua entre los candidatos.", "There is no naive baseline among the candidates."))}
        </p>
      </figure>
    );
  }
  const c = contraste;
  const clasificador = c.prueba.startsWith("Mann");
  // La referencia o el candidato son un identificador («estacional») o, en los modelos encadenados, una frase suelta.
  const nombreDe = (id: string) => (/\s/.test(id) ? td(id.charAt(0).toUpperCase() + id.slice(1)) : td(nombreModelo(id, nombres)));
  const referencia = clasificador ? td(c.referencia) : nombreDe(c.referencia);
  const candidato = c.candidato ? nombreDe(c.candidato) : null;
  const prueba = td(c.prueba);
  const detalle = clasificador
    ? t(`${prueba}: AUC ${num(c.estadistico, 2)} frente a 0,5 (azar), con ${num(c.n)} casos fuera de muestra${c.positivos != null ? ` (${num(c.positivos)} positivos)` : ""}.`,
      `${prueba}: AUC ${num(c.estadistico, 2)} against 0.5 (chance), with ${num(c.n)} out-of-sample cases${c.positivos != null ? ` (${num(c.positivos)} positive)` : ""}.`)
    : c.motivo
      ? t(`${prueba} frente a «${referencia}»: ${c.motivo}`, `${prueba} against “${referencia}”: ${td(c.motivo)}`)
      : t(`${prueba}${candidato ? ` de «${candidato}»` : ""} frente a «${referencia}», con ${num(c.n)} orígenes de validación${
        c.mejoraPct != null ? `: yerra un ${num(Math.abs(c.mejoraPct), 1)} % ${c.mejoraPct >= 0 ? "menos" : "más"}` : ""}.`,
      `${prueba}${candidato ? ` of “${candidato}”` : ""} against “${referencia}”, with ${num(c.n)} validation origins${
        c.mejoraPct != null ? `: its error is ${num(Math.abs(c.mejoraPct), 1)}% ${c.mejoraPct >= 0 ? "lower" : "higher"}` : ""}.`);
  // Regla del proyecto: o significativo, o se usa la referencia (que no tiene que demostrar nada).
  const veredicto = c.usaReferencia
    ? t(`No lo supera: se usa «${referencia}»`, `It does not beat it: “${referencia}” is used`)
    : c.significativo
      ? (clasificador ? t("Sí, es significativo", "Yes, it is significant") : t("Sí, es significativo: se usa el modelo", "Yes, it is significant: the model is used"))
      : t("No es significativo", "Not significant");
  return (
    <figure className={`contraste${c.significativo ? " es-significativo" : ""}${c.usaReferencia ? " usa-referencia" : ""}`}>
      <figcaption className="salida-titulo">{conGlosario(titulo)}</figcaption>
      <p className="contraste-veredicto">
        <strong>{veredicto}</strong>
        {c.pValor != null && <span>{conGlosario(pIgual(c.pValor))}</span>}
      </p>
      {c.pValor != null && (
        <div className="pvalor" aria-hidden="true">
          <div className="pvalor-pista">
            <span className="pvalor-zona" style={{ width: posP(ALFA) }} />
            <i className="pvalor-umbral" style={{ left: posP(ALFA) }} />
            <i className="pvalor-punto" style={{ left: posP(c.pValor) }} />
          </div>
          <div className="pvalor-eje">
            {MARCAS_P.map((m) => <span key={m} style={{ left: posP(m) }}>{num(m, decimalesMarca(m))}</span>)}
          </div>
          <p className="pvalor-ley"><span>{t("significativo (p < 0,05)", "significant (p < 0.05)")}</span><span>{t("puede ser azar", "could be chance")}</span></p>
        </div>
      )}
      <p className="contraste-detalle">{conGlosario(detalle)}</p>
      {c.aUnPaso && c.aUnPaso.pValor != null && (
        <p className="contraste-detalle">
          {conGlosario(t(`A 1 mes vista (sin solapes, ${num(c.aUnPaso.n)} orígenes): ${pIgual(c.aUnPaso.pValor)}${
            c.aUnPaso.mejoraPct != null ? `, yerra un ${num(Math.abs(c.aUnPaso.mejoraPct), 1)} % ${c.aUnPaso.mejoraPct >= 0 ? "menos" : "más"}` : ""}.`,
          `1 month ahead (no overlaps, ${num(c.aUnPaso.n)} origins): ${pIgual(c.aUnPaso.pValor)}${
            c.aUnPaso.mejoraPct != null ? `, its error is ${num(Math.abs(c.aUnPaso.mejoraPct), 1)}% ${c.aUnPaso.mejoraPct >= 0 ? "lower" : "higher"}` : ""}.`))}
        </p>
      )}
      {c.usaReferencia && (
        <p className="contraste-detalle">
          {conGlosario(t(`Regla del proyecto: o es significativo, o se usa la referencia. ${candidato ? `«${candidato}» era el mejor en la validación, pero` : "El modelo"} no demuestra que acierte más, así que el mapa y las gráficas usan «${referencia}».`,
            `Project rule: either it is significant, or the baseline is used. ${candidato ? `“${candidato}” was the best in validation, but` : "The model"} does not show that it is more accurate, so the map and the charts use “${referencia}”.`))}
        </p>
      )}
    </figure>
  );
}

interface PuntoRegresion { codigo: string; nombre: string; x: number; y: number; etiqueta?: string }

/** Marcas «redondas» de un eje (1, 2 o 5 × 10^k). */
function marcas(min: number, max: number, cuantas = 4): number[] {
  const rango = max - min || Math.abs(max) || 1;
  const bruto = rango / cuantas;
  const base = 10 ** Math.floor(Math.log10(bruto));
  const paso = [1, 2, 5, 10].map((f) => f * base).find((p) => p >= bruto) ?? 10 * base;
  const salida: number[] = [];
  // De la marca redonda por debajo del mínimo a la de encima del máximo: el eje siempre tiene al menos dos.
  for (let v = Math.floor(min / paso) * paso; v <= Math.ceil(max / paso) * paso + paso * 1e-9; v += paso) salida.push(Math.round(v / paso) * paso);
  return salida;
}
const decimalesDe = (paso: number) => Math.max(0, Math.min(3, -Math.floor(Math.log10(paso || 1))));

/** Puntos (salida del modelo, VAN) de cada provincia; en el precio, el VAN de cada provincia con cada precio. */
function puntosRegresion(ficha: FichaModelo, prediccion: Prediccion): { puntos: PuntoRegresion[]; variable: string; unidad: string } | null {
  const provincias = [...prediccion.provincias.values()];
  if (ficha.id === "precio") {
    const m = prediccion.modelos?.precio_luz;
    const escenarios: [string, number | null | undefined, (p: ProvinciaPrediccion) => number | null | undefined][] = [
      [t("media de 12 meses", "12-month mean"), null, (p) => p.van_eur],
      [t("previsto", "forecast"), m?.media_prevista_eur_mwh, (p) => p.van_eur_precio_previsto],
      [t("rango bajo", "low range"), m?.inferior_eur_mwh, (p) => p.van_eur_precio_inferior],
      [t("rango alto", "high range"), m?.superior_eur_mwh, (p) => p.van_eur_precio_superior],
      [t("último mes", "last month"), m?.ultimo_mes_eur_mwh, (p) => p.van_eur_precio_ultimo_mes],
    ];
    const puntos = provincias.flatMap((p) => escenarios.flatMap(([etiqueta, precio, van]) => {
      const x = precio ?? p.precio_luz_usado_eur_mwh;
      const y = van(p);
      return x != null && y != null ? [{ codigo: p.codigo, nombre: p.nombre, x, y, etiqueta }] : [];
    }));
    return { puntos, variable: t("Precio de la luz", "Electricity price"), unidad: "€/MWh" };
  }
  const salida = prediccion.salidasModelos?.get(ficha.id);
  if (!salida) return null;
  const puntos = provincias.flatMap((p) => {
    const x = salida.valores.get(p.codigo);
    return x != null && p.van_eur != null ? [{ codigo: p.codigo, nombre: p.nombre, x, y: p.van_eur }] : [];
  });
  return { puntos, variable: td(salida.variable), unidad: td(salida.unidad) };
}

/**
 * ¿Cuánto mueve la rentabilidad? Nube de las provincias (salida del modelo frente a su VAN) con la recta de regresión,
 * el efecto por un paso «redondo» de la salida, R², p-valor, intervalo al 95 % y la tabla «Ver los datos».
 */
export function RegresionVanGrafico({ ficha, prediccion, d }: { ficha: FichaModelo; prediccion: Prediccion; d: ProvinciaPrediccion | undefined }) {
  const id = useId();
  const tipo = prediccion.tipos?.find((t) => t.id === prediccion.tipoActivo);
  const reg = tipo?.regresion_van?.[ficha.id];
  const titulo = `${t("¿Cuánto mueve la rentabilidad?", "How much does it move profitability?")}${tipo ? ` · ${etiquetaCpd(tipo.nombre)}` : ""}`;
  if (!reg) return null;
  const datos = reg.motivo ? null : puntosRegresion(ficha, prediccion);
  if (reg.motivo || reg.pendiente == null || reg.ordenada == null || !datos || datos.puntos.length < 3) {
    return (
      <figure className="regresion es-vacio">
        <figcaption className="salida-titulo">{titulo}</figcaption>
        <p className="contraste-detalle">{conGlosario(t(`Sin regresión lineal: ${reg.motivo ?? "faltan datos por provincia."}`, `No linear regression: ${reg.motivo ? td(reg.motivo) : "data by province are missing."}`))}</p>
      </figure>
    );
  }
  const { puntos, variable, unidad } = datos;
  const pendiente = reg.pendiente, ordenada = reg.ordenada;
  const xs = puntos.map((p) => p.x), ys = puntos.map((p) => p.y / 1e6);
  const xMin = Math.min(...xs), xMax = Math.max(...xs);
  const recta = (x: number) => (ordenada + pendiente * x) / 1e6;
  const yMin = Math.min(...ys, recta(xMin), recta(xMax)), yMax = Math.max(...ys, recta(xMin), recta(xMax));
  const mx = marcas(xMin, xMax), my = marcas(yMin, yMax);
  const x0 = Math.min(xMin, mx[0] ?? xMin), x1 = Math.max(xMax, mx[mx.length - 1] ?? xMax);
  const y0 = Math.min(yMin, my[0] ?? yMin), y1 = Math.max(yMax, my[my.length - 1] ?? yMax);
  const W = 460, H = 232, L = 46, R = 12, T = 24, B = 34;
  const sx = (x: number) => L + ((x - x0) / (x1 - x0 || 1)) * (W - L - R);
  const sy = (y: number) => T + ((y1 - y) / (y1 - y0 || 1)) * (H - T - B);
  const decX = decimalesDe((mx[1] ?? x1) - (mx[0] ?? x0));
  const decY = decimalesDe((my[1] ?? y1) - (my[0] ?? y0));
  const u = unidad ? ` ${unidad}` : "";

  // Efecto por un paso «redondo» de la salida (10^k por debajo de un cuarto del rango): 0,01 de PUE, 1 °C, 10 %…
  const pasoX = 10 ** Math.floor(Math.log10((xMax - xMin) / 4 || 1));
  const efecto = (pendiente * pasoX) / 1e6;
  const decEfecto = Math.abs(efecto) < 0.1 ? 3 : Math.abs(efecto) < 1 ? 2 : 1;
  const ic = reg.ic95 ? reg.ic95.map((v) => (v * pasoX) / 1e6) : null;
  const elegidos = d ? puntos.filter((p) => p.codigo === d.codigo) : [];
  // Sin unidad (PUE, sociedades por 10.000 habitantes), se nombra la variable: «por cada 0,01 más de PUE previsto».
  const variableMin = /^[A-Z]{2}/.test(variable) ? variable : variable.charAt(0).toLowerCase() + variable.slice(1);
  const paso = num(pasoX, decimalesDe(pasoX));
  const resumen = t(`${num(Math.abs(efecto), decEfecto)} M€ ${efecto >= 0 ? "más" : "menos"} de VAN por cada ${paso}${unidad ? `${u} más` : ` más de ${variableMin}`}`,
    `${num(Math.abs(efecto), decEfecto)} M€ ${efecto >= 0 ? "more" : "less"} NPV for every ${paso}${unidad ? `${u} more` : ` more ${variableMin}`}`);
  const filas = ficha.id === "precio" ? null : [...puntos].sort((a, b) => a.x - b.x);
  // Con la misma temperatura (la que fija el PUE): separa la relación propia del modelo de la que viene del clima.
  const ctrl = reg.controlada;
  const efectoCtrl = ctrl?.pendiente != null ? (ctrl.pendiente * pasoX) / 1e6 : null;
  const decCtrl = efectoCtrl != null && Math.abs(efectoCtrl) < 0.1 ? 3 : decEfecto;
  // Por debajo de 500 € por paso se escribe 0: con la temperatura fija, el VAN de algunos tipos no cambia nada.
  const esCero = (v: number) => Math.abs(v) < 5e-4;
  const millones = (v: number) => (esCero(v) ? "0" : `${v >= 0 ? "+" : "−"}${num(Math.abs(v), decCtrl)}`);
  const icBruto = ctrl?.ic95 ? ctrl.ic95.map((v) => (v * pasoX) / 1e6) : null;
  const icCtrl = icBruto && !icBruto.every(esCero) ? icBruto : null;
  const veredicto = !reg.significativo
    ? t("no significativa", "not significant")
    : ctrl && !ctrl.significativo
      ? t("no significativa con la misma temperatura", "not significant at the same temperature")
      : t("relación significativa", "significant relationship");
  const etiquetaPunto = (p: PuntoRegresion) =>
    `${p.nombre}${p.etiqueta ? ` (${p.etiqueta})` : ""}: ${num(p.x, decX + 1)}${u} · ${t("VAN", "NPV")} ${num(p.y / 1e6, 1)} M€`;
  return (
    <figure className="regresion" aria-labelledby={`${id}-t`}>
      <figcaption id={`${id}-t`} className="salida-titulo">{titulo}</figcaption>
      <p className="contraste-veredicto">
        <strong>{resumen}</strong>
        <span>{veredicto}</span>
      </p>
      <svg viewBox={`0 0 ${W} ${H}`} role="img"
        aria-label={t(`Regresión lineal del VAN sobre ${variable.toLowerCase()}: ${resumen}; R² ${num(reg.r2, 2)}, ${pIgual(reg.pValor)}, ${num(reg.n)} puntos`,
          `Linear regression of the NPV on ${variableMin}: ${resumen}; R² ${num(reg.r2, 2)}, ${pIgual(reg.pValor)}, ${num(reg.n)} points`)}>
        {my.map((v) => (
          <g key={`y${v}`}>
            <line x1={L} x2={W - R} y1={sy(v)} y2={sy(v)} className={v === 0 ? "curva-cero" : "curva-rejilla"} />
            <text x={L - 6} y={sy(v) + 4} textAnchor="end" className="eje">{num(v, decY)}</text>
          </g>
        ))}
        {mx.map((v) => (
          <text key={`x${v}`} x={sx(v)} y={H - B + 16} textAnchor="middle" className="eje">{num(v, decX)}</text>
        ))}
        <text x={W - R} y={H - 3} textAnchor="end" className="eje">{variable.length > 46 ? `${variable.slice(0, 45)}…` : variable}{u}</text>
        <text x={L - 6} y={12} textAnchor="end" className="eje">M€</text>
        {puntos.map((p, i) => (
          <circle key={`${p.codigo}-${i}`} cx={sx(p.x)} cy={sy(p.y / 1e6)} r={3.6} className="reg-punto">
            <title>{etiquetaPunto(p)}</title>
          </circle>
        ))}
        <line x1={sx(xMin)} x2={sx(xMax)} y1={sy(recta(xMin))} y2={sy(recta(xMax))} className="reg-linea" />
        {elegidos.map((p, i) => (
          <circle key={`e${i}`} cx={sx(p.x)} cy={sy(p.y / 1e6)} r={5.5} className="reg-punto es-elegido">
            <title>{etiquetaPunto(p)}</title>
          </circle>
        ))}
      </svg>
      <p className="contraste-detalle">
        {conGlosario(t(`Regresión lineal: R² ${num(reg.r2, 2)} · ${pIgual(reg.pValor)}${
          ic ? ` · IC 95 %: de ${num(ic[0]!, decEfecto)} a ${num(ic[1]!, decEfecto)} M€` : ""} · ${num(reg.n)} ${ficha.id === "precio" ? "puntos" : "provincias"}.`,
        `Linear regression: R² ${num(reg.r2, 2)} · ${pIgual(reg.pValor)}${
          ic ? ` · 95% CI: ${num(ic[0]!, decEfecto)} to ${num(ic[1]!, decEfecto)} M€` : ""} · ${num(reg.n)} ${ficha.id === "precio" ? "points" : "provinces"}.`))}
        {ctrl?.exacta && <> {conGlosario(t(
          `Con la misma temperatura (la que fija el PUE), el VAN no cambia: depende solo del clima${reg.significativo ? ", así que la relación viene del clima y no de este modelo" : ""}.`,
          `At the same temperature (the one that sets the PUE), the NPV does not change: it depends only on the climate${reg.significativo ? ", so the relationship comes from the climate, not from this model" : ""}.`))}</>}
        {ctrl && !ctrl.exacta && efectoCtrl != null && <> {conGlosario(t(
          `Con la misma temperatura (la que fija el PUE): ${millones(efectoCtrl)} M€ por el mismo paso${icCtrl ? ` (IC 95 %: de ${millones(icCtrl[0]!)} a ${millones(icCtrl[1]!)})` : ""} · ${pIgual(ctrl.pValor)}${
            reg.significativo && !ctrl.significativo ? ": la relación se explica por el clima, no por este modelo" : ""}.`,
          `At the same temperature (the one that sets the PUE): ${millones(efectoCtrl)} M€ per the same step${icCtrl ? ` (95% CI: ${millones(icCtrl[0]!)} to ${millones(icCtrl[1]!)})` : ""} · ${pIgual(ctrl.pValor)}${
            reg.significativo && !ctrl.significativo ? ": the climate explains the relationship, not this model" : ""}.`))}</>}
        {elegidos.length > 0 && <> {t(`En azul, ${d!.nombre}.`, `In blue, ${d!.nombre}.`)}</>}
        {reg.nota && <> {td(reg.nota)}.</>}
        {ficha.id === "precio"
          ? ` ${t("Es el propio cálculo del VAN: la luz es el mayor gasto del CPD.", "This is the NPV calculation itself: electricity is the data centre's biggest cost.")}`
          : ` ${t("Es una asociación entre provincias, no una causa.", "This is an association between provinces, not a cause.")}`}
      </p>
      {filas && (
        <details className="gp-datos">
          <summary>
            <svg width="14" height="12" viewBox="0 0 14 12" aria-hidden="true" focusable="false">
              <path d="M1 1h12v10H1zM1 4.5h12M1 8h12M5.5 1v10" fill="none" stroke="currentColor" strokeWidth="1.2" />
            </svg>
            {t("Ver los datos", "View the data")}
            <small>{num(filas.length)} {t("provincias", "provinces")}</small>
          </summary>
          <div className="gp-tabla">
            <table>
              <caption className="sr-only">{t(`${variable} y VAN de cada provincia`, `${variable} and NPV of each province`)}</caption>
              <thead>
                <tr>
                  <th scope="col">{t("Provincia", "Province")}</th><th scope="col">{variable}{u && ` (${unidad})`}</th>
                  <th scope="col">{t("VAN (M€)", "NPV (M€)")}</th><th scope="col">{t("Según la recta", "According to the line")}</th>
                </tr>
              </thead>
              <tbody>
                {filas.map((p) => (
                  <tr key={p.codigo} className={p.codigo === d?.codigo ? "es-prevision" : undefined}>
                    <th scope="row">{p.nombre}</th>
                    <td>{num(p.x, decX + 1)}</td>
                    <td>{num(p.y / 1e6, 1)}</td>
                    <td>{num(recta(p.x), 1)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      )}
    </figure>
  );
}
