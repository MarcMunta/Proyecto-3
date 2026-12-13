/**
 * Piezas visuales que explican cómo sale cada cifra del mapa: la idoneidad y su clase, la viabilidad técnica por
 * bloques, el flujo de caja de un año, el VAN y su dependencia del precio de la luz, los pesos de cada tipo de CPD y
 * el acierto de los modelos. Todas leen cifras ya calculadas por la simulación (frontend/scripts/simular_provincias.py):
 * aquí no se recalcula la decisión, solo se dibuja.
 */
import { useId, type ReactNode } from "react";
import { vanConEscenario, type ClaseRentabilidad, type EscenarioPrecio, type Prediccion, type ProvinciaPrediccion, type TipoCpd } from "../data/prediccion";
import type { DatoFicha, EvaluacionModelo } from "../data/previsiones";
import { ACIERTO_MINIMO } from "../data/previsiones";
import { mesLegible, millones, num } from "../format";
import { t, td } from "../i18n";
import { COLOR_CLASE, NOMBRE_CLASE, ORDEN_CLASE } from "../model/colores";
import { IconoClase } from "./IconoClase";
import { conGlosario } from "./Glosario";
import { etiquetaCpd, legible, pctN } from "./EvaluacionesModelos";
import { NOMBRE_BLOQUE } from "./TipoCpd";

/** Valor hoy de 1 € cobrado cada año durante `anos` años con la tasa de descuento dada: Σ 1 ÷ (1 + tasa)^t. */
export function factorAnualidad(tasa: number, anos: number): number {
  if (anos <= 0) return 0;
  if (tasa === 0) return anos;
  return (1 - (1 + tasa) ** -anos) / tasa;
}

/** Idoneidad mínima con la que una provincia entra en «alta» y en «media» en el mapa activo. */
export function umbralesClase(p: Prediccion): { alta: number | null; media: number | null } {
  const minimo = (c: ClaseRentabilidad) => {
    const v = [...p.provincias.values()].filter((d) => d.clase === c && d.score_idoneidad != null).map((d) => d.score_idoneidad!);
    return v.length ? Math.min(...v) : null;
  };
  return { alta: minimo("alta"), media: minimo("media") };
}

const mill = (v: number, dec = 1) => num(v / 1e6, dec);
const signo = (v: number, dec = 1) => `${v < 0 ? "−" : "+"}${num(Math.abs(v), dec)}`;

/* ------------------------------------------------------------------ Idoneidad y viabilidad técnica */

interface Parte { id: string; nombre: string; corto: string; score: number; peso: number }

/** La idoneidad (de la que sale la clase) como suma de piezas ponderadas, y la viabilidad técnica por bloques. */
export function DesgloseClase({ d, tipo, prediccion, bloques = true }: {
  d: ProvinciaPrediccion; tipo: TipoCpd | undefined; prediccion: Prediccion; bloques?: boolean;
}) {
  const titulo = useId();
  const idoneidad = d.score_idoneidad;
  const tecnica = d.score;
  if (idoneidad == null || tecnica == null || !tipo) return null;
  const pd = tipo.peso_demanda ?? 0;
  const po = tipo.peso_red_otorgada ?? 0;
  const partes: Parte[] = [];
  if (pd > 0 && d.score_demanda != null)
    partes.push({ id: "demanda", nombre: t("Demanda de clientes (población)", "Customer demand (population)"), corto: t("demanda", "demand"), score: d.score_demanda, peso: pd });
  if (po > 0 && d.score_red_otorgada != null)
    partes.push({ id: "red", nombre: t("Red ya otorgada a grandes consumos", "Grid already granted to large consumers"), corto: t("red otorgada", "granted grid"), score: d.score_red_otorgada, peso: po });
  partes.push({ id: "tecnica", nombre: t("Viabilidad técnica", "Technical score"), corto: t("viabilidad técnica", "technical score"), score: tecnica, peso: 1 - pd - po });
  const umbral = umbralesClase(prediccion);
  const tope = d.clase === "baja" && umbral.media != null && idoneidad >= umbral.media
    ? (d.red_suficiente === false ? t("la red", "the grid") : (d.cobertura_mano_obra_obra != null && d.cobertura_mano_obra_obra < 1) ? t("la mano de obra", "the workforce") : null)
    : null;
  return (
    <section className="bloque calculo" aria-labelledby={titulo}>
      <h3 id={titulo}>{t("Cómo sale su clase", "How its class is worked out")} <span className="h-nota">{etiquetaCpd(tipo.nombre)}</span></h3>
      <p className="ecuacion">
        <span className="ecuacion-total"><strong>{num(idoneidad, 1)}</strong> {conGlosario(t("idoneidad", "suitability"))}</span>
        <span className="ecuacion-op">=</span>
        {partes.map((x, i) => (
          <span key={x.id} className="ecuacion-parte">
            {i > 0 && <span className="ecuacion-op">+</span>}
            <span><strong>{num(x.score, 0)}</strong> {conGlosario(x.corto)} <span className="ecuacion-peso">× {pctN(x.peso * 100)}</span></span>
          </span>
        ))}
      </p>
      <div className="pila-marco">
        <div className="pila" role="img"
          aria-label={t(
            `Idoneidad ${num(idoneidad, 1)} de 100: ${partes.map((x) => `${x.nombre} aporta ${num(x.score * x.peso, 1)}`).join(", ")}`,
            `Suitability ${num(idoneidad, 1)} out of 100: ${partes.map((x) => `${x.nombre} contributes ${num(x.score * x.peso, 1)}`).join(", ")}`)}>
          {partes.map((x, i) => (
            <span key={x.id} className={`pila-tramo pila-tramo-${i}`} style={{ width: `${x.score * x.peso}%` }}
              title={`${x.nombre}: ${num(x.score, 1)} × ${pctN(x.peso * 100)} = ${num(x.score * x.peso, 1)}`}>
              {x.score * x.peso >= 12 && <span>{num(x.score * x.peso, 1)}</span>}
            </span>
          ))}
          {(["media", "alta"] as const).map((c) => umbral[c] != null && (
            <i key={c} className="pila-umbral" style={{ left: `${umbral[c]}%` }} aria-hidden="true" />
          ))}
        </div>
        <div className="pila-eje" aria-hidden="true">
          <span style={{ left: "0%" }}>0</span>
          {(["media", "alta"] as const).map((c) => umbral[c] != null && (
            <span key={c} className="pila-eje-clase" style={{ left: `${umbral[c]}%` }}>
              <IconoClase clase={c} tam={12} /> {num(umbral[c], 0)}
            </span>
          ))}
          <span style={{ left: "100%" }}>100</span>
        </div>
      </div>
      <ul className="pila-leyenda">
        {partes.map((x, i) => (
          <li key={x.id}>
            <i className={`pila-muestra pila-tramo-${i}`} aria-hidden="true" />
            {x.nombre}: <strong>{num(x.score, 1)}</strong> × {pctN(x.peso * 100)} = <strong>{num(x.score * x.peso, 1)}</strong>
          </li>
        ))}
      </ul>
      <p className="dato-linea">
        {t("Marcas: dónde empiezan", "Marks: where")} {NOMBRE_CLASE.media.toLowerCase()} {t("y", "and")} {NOMBRE_CLASE.alta.toLowerCase()} {t("(tercios de las provincias viables).", "start (thirds of the viable provinces).")}
        {tope && <> {t(`Aquí ${tope} no llega: se queda en «baja».`, `Here ${tope} falls short: it stays at “low”.`)}</>}
      </p>
      {bloques && <BloquesViabilidad d={d} tipo={tipo} />}
    </section>
  );
}

/** Viabilidad técnica = Σ bloque × peso: una fila por bloque con su nota 0-100 y lo que aporta. */
export function BloquesViabilidad({ d, tipo }: { d: ProvinciaPrediccion; tipo: TipoCpd }) {
  const sub = d.sub_scores;
  if (!sub || d.score == null) return null;
  const filas = Object.entries(tipo.pesos).sort((a, b) => b[1] - a[1]);
  const conDato = filas.filter(([b]) => sub[b] != null);
  const pesoConDato = conDato.reduce((s, [, p]) => s + p, 0) || 1;
  const completo = conDato.length === filas.length;
  return (
    <div className="bloques-aporte">
      <h4 className="datos-h4">
        {conGlosario(t("Viabilidad técnica", "Technical score"))} <strong className="cifra-linea">{num(d.score, 1)}</strong> / 100 = {t(`suma de ${num(filas.length)} bloques × su peso`, `sum of ${num(filas.length)} blocks × their weight`)}
      </h4>
      <ol>
        {filas.map(([bloque, peso]) => {
          const v = sub[bloque];
          const aporte = v == null ? null : (v * peso) / pesoConDato;
          return (
            <li key={bloque}>
              <span className="ba-nombre">{NOMBRE_BLOQUE[bloque] ?? bloque} <small>{pctN(peso * 100)}</small></span>
              <span className={`ba-pista${v == null ? " ba-sin" : ""}`} aria-hidden="true">
                {v != null && <span style={{ width: `${v}%` }} />}
              </span>
              <span className="ba-valor">
                {v == null ? t("sin dato", "no data") : <>{num(v, 0)} <small>→ +{num(aporte, 1)}</small></>}
              </span>
            </li>
          );
        })}
      </ol>
      <p className="dato-linea">
        {t("0 = la peor provincia, 100 = la mejor. → puntos que suma.", "0 = the worst province, 100 = the best. → points it adds.")}{!completo && ` ${t("Sin dato: no cuenta.", "No data: not counted.")}`}
      </p>
    </div>
  );
}

/* ------------------------------------------------------------------ Rentabilidad: un año y el VAN */

interface Paso { nombre: string; valor: number; nota?: string }

/** Flujo de caja de un año como cascada (ingresos suben, costes bajan) y el VAN como balanza frente a la inversión. */
export function CascadaVan({ d, tipo, prediccion }: { d: ProvinciaPrediccion; tipo: TipoCpd | undefined; prediccion: Prediccion }) {
  const titulo = useId();
  const f = d.finanzas;
  const s = prediccion.supuestosFinancieros;
  if (!f || !s || d.capex_eur == null || d.van_eur == null || f.flujo_caja_anual_eur == null) return null;
  const flujo = f.flujo_caja_anual_eur;
  const precio = d.precio_luz_usado_eur_mwh ?? s.precio_luz_eur_mwh;
  const pasos: Paso[] = [
    { nombre: t("Alquiler de la capacidad", "Capacity rental"), valor: f.ingresos_alquiler_eur ?? 0 },
    { nombre: t("Electricidad que paga el cliente", "Electricity paid by the customer"), valor: f.ingresos_energia_eur ?? 0,
      nota: s.repercusion_energia_pct != null ? t(`${num(s.repercusion_energia_pct * 100)} % de la factura`, `${num(s.repercusion_energia_pct * 100)}% of the bill`) : undefined },
    { nombre: t("Electricidad", "Electricity"), valor: -(f.opex_energia_eur ?? 0) },
    { nombre: t("Mantenimiento", "Maintenance"), valor: -(f.opex_mantenimiento_eur ?? 0) },
    { nombre: t("Personal", "Staff"), valor: -(f.opex_personal_eur ?? 0) },
    { nombre: t("Impuestos locales", "Local taxes"), valor: -(f.opex_impuestos_eur ?? 0) },
    { nombre: t("Agua", "Water"), valor: -(f.opex_agua_eur ?? 0) },
  ].filter((p) => p.valor !== 0);
  let acumulado = 0;
  const tramos = pasos.map((p) => {
    const desde = acumulado;
    acumulado += p.valor;
    return { ...p, desde, hasta: acumulado };
  });
  const maximo = Math.max(...tramos.map((t) => Math.max(t.desde, t.hasta)), flujo) || 1;
  const x = (v: number) => `${(Math.max(0, v) / maximo) * 100}%`;
  const tasa = s.tasa_descuento;
  const anos = s.vida_util_anos;
  const factor = tasa != null && anos != null ? factorAnualidad(tasa, anos) : null;
  const valorHoy = d.van_eur + d.capex_eur;
  const escala = Math.max(valorHoy, d.capex_eur) || 1;
  const potencia = tipo?.potencia_ti_mw;
  const venta = tipo?.precio_venta_eur_kw_mes;
  return (
    <section className="bloque calculo" aria-labelledby={titulo}>
      <h3 id={titulo}>{t("Cómo sale el VAN", "How the NPV is worked out")} <span className="h-nota">{t("un año del CPD, en M€", "one year of the data centre, in M€")}</span></h3>
      <ol className="cascada" aria-label={t("Flujo de caja de un año, en millones de euros", "Cash flow for one year, in millions of euros")}>
        {tramos.map((t) => (
          <li key={t.nombre} className={t.valor >= 0 ? "es-ingreso" : "es-coste"}>
            <span className="cascada-et">{t.nombre}{t.nota && <small>{t.nota}</small>}</span>
            <span className="cascada-pista" aria-hidden="true">
              <span style={{ left: x(Math.min(t.desde, t.hasta)), width: `${(Math.abs(t.valor) / maximo) * 100}%` }} />
            </span>
            <span className="cascada-v">{signo(t.valor / 1e6)}</span>
          </li>
        ))}
        <li className="es-total">
          <span className="cascada-et">{conGlosario(t("Flujo de caja de cada año", "Cash flow each year"))}</span>
          <span className="cascada-pista" aria-hidden="true">
            <span style={{ left: "0%", width: x(flujo) }} />
          </span>
          <span className="cascada-v">{mill(flujo)}</span>
        </li>
      </ol>
      <div className="balanza" role="img"
        aria-label={t(`Valor hoy de los flujos ${millones(valorHoy)} frente a una inversión de ${millones(d.capex_eur)}: VAN ${millones(d.van_eur)}`,
          `Present value of the cash flows ${millones(valorHoy)} against an investment of ${millones(d.capex_eur)}: NPV ${millones(d.van_eur)}`)}>
        <div className="balanza-fila">
          <span>{anos != null ? t(`Valor hoy de ${num(anos)} años de flujo`, `Present value of ${num(anos)} years of cash flow`) : t("Valor hoy de los años de flujo", "Present value of the years of cash flow")}</span>
          <span className="balanza-pista"><span className="es-ingreso" style={{ width: `${(Math.max(valorHoy, 0) / escala) * 100}%` }} /></span>
          <strong>{mill(valorHoy, 0)}</strong>
        </div>
        <div className="balanza-fila">
          <span>{conGlosario(t("Inversión (CAPEX)", "Investment (CAPEX)"))}</span>
          <span className="balanza-pista"><span className="es-coste" style={{ width: `${(d.capex_eur / escala) * 100}%` }} /></span>
          <strong>{mill(d.capex_eur, 0)}</strong>
        </div>
      </div>
      <p className="ecuacion ecuacion-van">
        <span className="ecuacion-total"><strong>{signo(d.van_eur / 1e6)}</strong> M€ {conGlosario(t("VAN", "NPV"))}</span>
        <span className="ecuacion-op">=</span>
        <span>{mill(flujo)} {t("M€/año", "M€/year")} <span className="ecuacion-peso">× {factor != null ? num(factor, 2) : "—"}</span></span>
        <span className="ecuacion-op">−</span>
        <span>{mill(d.capex_eur, 0)} M€</span>
      </p>
      <ul className="formulas">
        {potencia != null && venta != null && s.ocupacion != null && (
          <li>{t(`Alquiler = ${num(potencia)} MW × 1.000 kW × ${num(venta)} €/kW/mes × 12 meses × ${num(s.ocupacion * 100)} % ocupado`,
            `Rent = ${num(potencia)} MW × ${num(1000)} kW × ${num(venta)} €/kW/month × 12 months × ${num(s.ocupacion * 100)}% occupied`)}
            {" "}= <strong>{mill(f.ingresos_alquiler_eur ?? 0)} M€</strong></li>
        )}
        {f.consumo_mwh != null && precio != null && (
          <li>{t(`Electricidad = ${num(f.consumo_mwh / 1e3)} GWh al año × ${num(precio, 1)} €/MWh (media real de 12 meses)`,
            `Electricity = ${num(f.consumo_mwh / 1e3)} GWh a year × ${num(precio, 1)} €/MWh (actual 12-month mean)`)}
            {" "}= <strong>{mill(f.opex_energia_eur ?? 0)} M€</strong></li>
        )}
        {factor != null && tasa != null && anos != null && (
          <li>{t(`${num(anos)} años al ${num(tasa * 100)} %: cada euro que entra al año vale hoy`, `${num(anos)} years at ${num(tasa * 100)}%: each euro received per year is worth today`)} <strong>{num(factor, 2)} €</strong>
            {" "}= (1 − {num(1 + tasa, 2)}<sup>−{num(anos)}</sup>) ÷ {num(tasa, 2)}</li>
        )}
      </ul>
      <p className="dato-linea">{t("Alquiler, ocupación, tasa y vida útil: supuestos a calibrar", "Rent, occupancy, rate and service life: assumptions to calibrate")} (<code>config/settings.yaml</code>).</p>
    </section>
  );
}

/** Escalones «bonitos» para un eje: 1, 2, 2,5 o 5 × 10^n. */
function paso(rango: number, marcas: number): number {
  const bruto = Math.max(rango, 1e-6) / Math.max(marcas, 1);
  const p = 10 ** Math.floor(Math.log10(bruto));
  const n = bruto / p;
  return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10) * p;
}

interface PuntoPrecio { id: string; precio: number; van: number; etiqueta: string; corto: string }

/**
 * VAN frente al precio de la luz. El VAN baja en línea recta con el precio: cada €/MWh de más cuesta
 * (1 − repercusión) × consumo anual × factor de anualidad. Marca el precio del mapa, el de equilibrio y los que ya han
 * ocurrido: los 12 meses más baratos, los más caros y el último mes (a un año el precio no se puede prever).
 */
export function CurvaVanPrecio({ d, prediccion }: { d: ProvinciaPrediccion; prediccion: Prediccion }) {
  const titulo = useId();
  const s = prediccion.supuestosFinancieros;
  const escenarios = prediccion.escenariosPrecio ?? [];
  const p0 = d.precio_luz_usado_eur_mwh ?? s?.precio_luz_eur_mwh ?? null;
  const v0 = d.van_eur;
  if (p0 == null || v0 == null) return null;
  let k: number | null = null;
  if (d.finanzas?.consumo_mwh && s?.repercusion_energia_pct != null && s.tasa_descuento != null && s.vida_util_anos)
    k = (1 - s.repercusion_energia_pct) * d.finanzas.consumo_mwh * factorAnualidad(s.tasa_descuento, s.vida_util_anos);
  const pe = d.precio_equilibrio_electricidad_eur_mwh;
  if (k == null && pe != null && pe !== p0) k = v0 / (pe - p0);
  if (!k) return null;
  const pendiente = k;
  const van = (p: number) => v0 - pendiente * (p - p0);
  const puntos: PuntoPrecio[] = [
    { id: "mapa", precio: p0, van: v0, etiqueta: t("Media real de 12 meses (la que usa el mapa)", "Actual 12-month mean (the one the map uses)"), corto: t("mapa", "map") },
  ];
  if (pe != null) puntos.push({ id: "equilibrio", precio: pe, van: 0, etiqueta: t("Precio de equilibrio: VAN = 0", "Break-even price: NPV = 0"), corto: t("VAN 0", "NPV 0") });
  const ROTULO: Record<EscenarioPrecio["id"], { id: string; corto: string; etiqueta: (e: EscenarioPrecio) => string }> = {
    minimo_12m: { id: "barato", corto: t("más barata", "cheapest"),
      etiqueta: (e) => t(`Los 12 meses más baratos (hasta ${mesLegible(e.hasta ?? "")})`, `The 12 cheapest months (to ${mesLegible(e.hasta ?? "")})`) },
    maximo_12m: { id: "caro", corto: t("más cara", "dearest"),
      etiqueta: (e) => t(`Los 12 meses más caros (hasta ${mesLegible(e.hasta ?? "")})`, `The 12 dearest months (to ${mesLegible(e.hasta ?? "")})`) },
    ultimo_mes: { id: "ultimo", corto: t("último mes", "last month"),
      etiqueta: (e) => t(`Si la luz sigue como en ${mesLegible(e.hasta ?? "")}`, `If electricity stays as in ${mesLegible(e.hasta ?? "")}`) },
  };
  for (const e of escenarios) {
    const r = ROTULO[e.id];
    puntos.push({ id: r.id, precio: e.precio, van: vanConEscenario(d, e.id) ?? van(e.precio), etiqueta: r.etiqueta(e), corto: r.corto });
  }
  const barato = escenarios.find((e) => e.id === "minimo_12m"), caro = escenarios.find((e) => e.id === "maximo_12m");
  const banda = barato && caro ? [barato.precio, caro.precio] as const : null;

  const W = 460, H = 232, L = 50, R = 14, T = 20, B = 36;
  const xMax = Math.ceil((Math.max(200, ...puntos.map((q) => q.precio), banda?.[1] ?? 0) * 1.08) / 50) * 50;
  const yA = van(0), yB = van(xMax);
  const yPaso = paso((Math.max(yA, yB, 0) - Math.min(yA, yB, 0)) / 1e6, 4);
  const yMax = Math.ceil(Math.max(yA, yB, 0) / 1e6 / yPaso) * yPaso;
  const yMin = Math.floor(Math.min(yA, yB, 0) / 1e6 / yPaso) * yPaso;
  const sx = (p: number) => L + (p / xMax) * (W - L - R);
  const sy = (v: number) => T + ((yMax - v / 1e6) / (yMax - yMin || 1)) * (H - T - B);
  const marcasY: number[] = [];
  for (let v = yMin; v <= yMax + 1e-9; v += yPaso) marcasY.push(Math.round(v * 1000) / 1000);
  const marcasX: number[] = [];
  for (let p = 0; p <= xMax; p += 50) marcasX.push(p);
  const cero = sy(0);
  return (
    <section className="bloque calculo" aria-labelledby={titulo}>
      <h3 id={titulo}>{t("VAN según el precio de la luz", "NPV by electricity price")} <span className="h-nota">{t("M€ · €/MWh nacional (peninsular)", "M€ · national (mainland) €/MWh")}</span></h3>
      <figure className="curva-van">
        <svg viewBox={`0 0 ${W} ${H}`} role="img"
          aria-label={t(
            `El VAN baja ${num(pendiente / 1e6, 2)} M€ por cada €/MWh. ${puntos.map((q) => `${q.etiqueta}: ${num(q.precio, 0)} €/MWh, VAN ${millones(q.van)}`).join("; ")}`,
            `The NPV falls ${num(pendiente / 1e6, 2)} M€ for every €/MWh. ${puntos.map((q) => `${q.etiqueta}: ${num(q.precio, 0)} €/MWh, NPV ${millones(q.van)}`).join("; ")}`)}>
          <rect x={L} y={cero} width={W - L - R} height={Math.max(0, H - B - cero)} className="curva-perdida" />
          {banda && <rect x={sx(banda[0])} y={T} width={sx(banda[1]) - sx(banda[0])} height={H - T - B} className="curva-banda" />}
          {marcasY.map((v) => (
            <g key={`y${v}`}>
              <line x1={L} x2={W - R} y1={sy(v * 1e6)} y2={sy(v * 1e6)} className={v === 0 ? "curva-cero" : "curva-rejilla"} />
              <text x={L - 6} y={sy(v * 1e6) + 4} className="eje" textAnchor="end">{num(v, yPaso < 1 ? 1 : 0)}</text>
            </g>
          ))}
          {marcasX.map((p) => (
            <text key={`x${p}`} x={sx(p)} y={H - B + 16} className="eje" textAnchor="middle">{num(p)}</text>
          ))}
          <text x={W - R} y={H - 3} className="eje" textAnchor="end">€/MWh</text>
          {H - B - cero > 18 && <text x={W - R - 4} y={H - B - 6} className="curva-nota" textAnchor="end">{t("pierde dinero", "loses money")}</text>}
          {banda && <text x={(sx(banda[0]) + sx(banda[1])) / 2} y={T - 5} className="curva-nota" textAnchor="middle">{t("ya ha ocurrido (media de 12 meses)", "has already happened (12-month mean)")}</text>}
          <line x1={sx(0)} y1={sy(yA)} x2={sx(xMax)} y2={sy(yB)} className="curva-linea" />
          {puntos.map((q, i) => (
            <g key={q.id} className={`curva-punto curva-${q.id}`}>
              <circle cx={sx(q.precio)} cy={sy(q.van)} r={4.5}><title>{`${q.etiqueta}: ${num(q.precio, 1)} €/MWh → ${t("VAN", "NPV")} ${millones(q.van)}`}</title></circle>
              <text x={sx(q.precio) + (i === 0 ? -8 : 8)} y={sy(q.van) + (i === 1 ? 15 : -8)}
                textAnchor={i === 0 ? "end" : "start"} className="curva-etiqueta">{q.corto}</text>
            </g>
          ))}
        </svg>
        <figcaption>
          <ul className="curva-lista">
            {puntos.map((q) => (
              <li key={q.id} className={`curva-${q.id}`}>
                <i aria-hidden="true" />
                <span>{conGlosario(q.etiqueta)}</span>
                <strong>{num(q.precio, 1)} €/MWh</strong>
                <strong>{signo(q.van / 1e6)} M€</strong>
              </li>
            ))}
            {banda && (
              <li className="curva-rango">
                <i aria-hidden="true" />
                <span>{t("Entre la más barata y la más cara", "Between the cheapest and the dearest")}</span>
                <strong>{num(banda[0], 0)}-{num(banda[1], 0)} €/MWh</strong>
                <strong>{signo(van(banda[1]) / 1e6)} {t("a", "to")} {signo(van(banda[0]) / 1e6)} M€</strong>
              </li>
            )}
          </ul>
          <p className="dato-linea">
            {t("Cada €/MWh de más resta", "Each extra €/MWh takes")} <strong>{num(pendiente / 1e6, 2)} M€</strong> {t("al VAN. El mapa usa la media real de 12 meses", "off the NPV. The map uses the actual 12-month mean")}{" "}
            {t("y la supone igual los 20 años; el resto de puntos son precios que ya han ocurrido.", "and assumes it stays the same for 20 years; the other points are prices that have already happened.")}
          </p>
        </figcaption>
      </figure>
    </section>
  );
}

/* ------------------------------------------------------------------ Página de modelos */

interface PasoFlujo { titulo: string; cifra: string; unidad: string; texto: string; visual?: ReactNode }

/** Cadena de la decisión como diagrama: datos → modelos → filtros → viabilidad → idoneidad → VAN → clase. */
export function FlujoDecision({ tipo, prediccion, fuentes, modelos, cumplen, evaluaciones }: {
  tipo: TipoCpd | undefined; prediccion: Prediccion | undefined; fuentes: number; modelos: number; cumplen: number; evaluaciones: number;
}) {
  const filas = prediccion ? [...prediccion.provincias.values()] : [];
  const cuenta = (c: ClaseRentabilidad) => filas.filter((d) => d.clase === c).length;
  const descartes = filas.filter((d) => d.estado === "No viable").length;
  const s = prediccion?.supuestosFinancieros;
  const pd = tipo?.peso_demanda ?? 0;
  const po = tipo?.peso_red_otorgada ?? 0;
  const pasos: PasoFlujo[] = [
    { titulo: t("Datos medidos", "Measured data"), cifra: num(fuentes), unidad: t("fuentes oficiales en los modelos", "official sources in the models"),
      texto: t("Red Eléctrica, INE, NASA, MITECO…", "Red Eléctrica, INE, NASA, MITECO…") },
    { titulo: t("Modelos", "Models"), cifra: num(modelos), unidad: t("previsiones", "forecasts"),
      texto: t(`${num(cumplen)} de ${num(evaluaciones)} pruebas llegan al ${ACIERTO_MINIMO} %`, `${num(cumplen)} of ${num(evaluaciones)} tests reach ${ACIERTO_MINIMO}%`) },
    { titulo: t("Filtros", "Filters"), cifra: num(descartes), unidad: descartes === 1 ? t("provincia descartada", "province discarded") : t("provincias descartadas", "provinces discarded"),
      texto: t("Red, latencia, agua o zona protegida", "Grid, latency, water or protected area") },
    { titulo: t("Viabilidad técnica", "Technical score"), cifra: tipo ? num(Object.keys(tipo.pesos).length) : "8", unidad: t("bloques de 0 a 100", "blocks scored 0 to 100"),
      texto: t("Media ponderada de los bloques", "Weighted mean of the blocks"),
      visual: tipo ? <MiniPesos pesos={tipo.pesos} /> : undefined },
    { titulo: t("Idoneidad", "Suitability"), cifra: pd > 0 ? `${num(pd * 100)}/${num((1 - pd - po) * 100)}` : po > 0 ? `${num(po * 100)}/${num((1 - po) * 100)}` : "100",
      unidad: pd > 0 ? t("% demanda / % técnica", "% demand / % technical") : po > 0 ? t("% red otorgada / % técnica", "% granted grid / % technical") : t("% técnica", "% technical"),
      texto: pd > 0 ? t("Mandan los clientes cercanos", "Nearby customers rule") : t("Mandan la red y la energía", "The grid and energy rule") },
    { titulo: t("Rentabilidad", "Profitability"), cifra: s?.vida_util_anos != null ? num(s.vida_util_anos) : "—",
      unidad: s?.tasa_descuento != null ? t(`años al ${num(s.tasa_descuento * 100)} %`, `years at ${num(s.tasa_descuento * 100)}%`) : t("años", "years"),
      texto: t(`VAN con la luz real${s?.precio_luz_eur_mwh != null ? ` (${num(s.precio_luz_eur_mwh, 1)} €/MWh)` : ""}`,
        `NPV with the actual electricity price${s?.precio_luz_eur_mwh != null ? ` (${num(s.precio_luz_eur_mwh, 1)} €/MWh)` : ""}`) },
    { titulo: t("Clase", "Class"), cifra: num(filas.length), unidad: ORDEN_CLASE.map((c) => `${num(cuenta(c))} ${NOMBRE_CLASE[c].toLowerCase()}`).join(" · "),
      texto: t("Tercios de la idoneidad", "Thirds of suitability"),
      visual: <MiniReparto cuentas={ORDEN_CLASE.map((c) => [c, cuenta(c)] as const)} /> },
  ];
  return (
    <ol className="flujo">
      {pasos.map((p) => (
        <li key={p.titulo}>
          <span className="flujo-titulo">{conGlosario(p.titulo)}</span>
          <strong className="flujo-cifra">{p.cifra}</strong>
          <span className="flujo-unidad">{p.unidad}</span>
          {p.visual}
          <span className="flujo-texto">{conGlosario(p.texto)}</span>
        </li>
      ))}
    </ol>
  );
}

function MiniPesos({ pesos }: { pesos: Record<string, number> }) {
  const filas = Object.entries(pesos).sort((a, b) => b[1] - a[1]);
  return (
    <span className="mini-pila" aria-hidden="true">
      {filas.map(([b, p], i) => <span key={b} style={{ flexGrow: p, opacity: 1 - i * 0.09 }} title={`${NOMBRE_BLOQUE[b] ?? b} ${pctN(p * 100)}`} />)}
    </span>
  );
}

function MiniReparto({ cuentas }: { cuentas: readonly (readonly [ClaseRentabilidad, number])[] }) {
  return (
    <span className="mini-pila mini-reparto" aria-hidden="true">
      {cuentas.filter(([, n]) => n > 0).map(([c, n]) => <span key={c} style={{ flexGrow: n, background: COLOR_CLASE[c] }} />)}
    </span>
  );
}

/** Pesos de cada pieza por tipo de CPD: una columna por tipo, la del mapa resaltada. */
export function PesosPorTipo({ tipos, activo, onTipo }: { tipos: TipoCpd[]; activo: string | null | undefined; onTipo?: (t: string) => void }) {
  const bloques = [...new Set(tipos.flatMap((t) => Object.keys(t.pesos)))];
  const primero = tipos.find((t) => t.id === activo) ?? tipos[0];
  if (primero) bloques.sort((a, b) => (primero.pesos[b] ?? 0) - (primero.pesos[a] ?? 0));
  const maximo = Math.max(...tipos.flatMap((t) => Object.values(t.pesos)), 0.01);
  const clase = (t: TipoCpd) => (t.id === activo ? "es-activo" : undefined);
  const celda = (valor: number, max: number) => (
    <span className="matriz-celda">
      <span className="matriz-barra" aria-hidden="true"><span style={{ width: `${(valor / max) * 100}%` }} /></span>
      <span className="matriz-v">{pctN(valor * 100)}</span>
    </span>
  );
  return (
    <div className="matriz-marco">
      <table className="matriz">
        <caption className="sr-only">{t("Peso de cada pieza por tipo de CPD", "Weight of each piece by data-centre type")}</caption>
        <thead>
          <tr>
            <th scope="col"><span className="sr-only">{t("Pieza", "Piece")}</span></th>
            {tipos.map((t) => (
              <th scope="col" key={t.id} className={clase(t)}>
                {onTipo ? <button type="button" onClick={() => onTipo(t.id)} aria-pressed={t.id === activo}>{td(t.nombre)}</button> : td(t.nombre)}
                {t.potencia_ti_mw != null && <small>{num(t.potencia_ti_mw)} MW</small>}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          <tr className="matriz-grupo"><th scope="colgroup" colSpan={tipos.length + 1}>{conGlosario(t("Idoneidad", "Suitability"))} {t("(de ella sale la clase)", "(the class comes from it)")}</th></tr>
          <tr>
            <th scope="row">{t("Demanda de clientes", "Customer demand")}</th>
            {tipos.map((t) => <td key={t.id} className={clase(t)}>{celda(t.peso_demanda ?? 0, 1)}</td>)}
          </tr>
          {tipos.some((t) => (t.peso_red_otorgada ?? 0) > 0) && (
            <tr>
              <th scope="row">{t("Red ya otorgada", "Grid already granted")}</th>
              {tipos.map((t) => <td key={t.id} className={clase(t)}>{celda(t.peso_red_otorgada ?? 0, 1)}</td>)}
            </tr>
          )}
          <tr>
            <th scope="row">{t("Viabilidad técnica", "Technical score")}</th>
            {tipos.map((t) => <td key={t.id} className={clase(t)}>{celda(1 - (t.peso_demanda ?? 0) - (t.peso_red_otorgada ?? 0), 1)}</td>)}
          </tr>
          <tr className="matriz-grupo"><th scope="colgroup" colSpan={tipos.length + 1}>{t("Dentro de la", "Within the")} {conGlosario(t("viabilidad técnica", "technical score"))}</th></tr>
          {bloques.map((b) => (
            <tr key={b}>
              <th scope="row">{NOMBRE_BLOQUE[b] ?? b}</th>
              {tipos.map((t) => <td key={t.id} className={clase(t)}>{celda(t.pesos[b] ?? 0, maximo)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Acierto de cada evaluación en un eje común: validación (hueco) y prueba (lleno), con el mínimo exigido. */
export function PuntosAcierto({ filas }: { filas: EvaluacionModelo[] }) {
  const conDato = filas
    .map((f) => ({ f, valores: [f.aciertoValidacion, f.aciertoTest].filter((v): v is number => v != null) }))
    .filter((x) => x.valores.length)
    .map((x) => ({ ...x, peor: Math.min(...x.valores) }))
    .sort((a, b) => b.peor - a.peor);
  if (!conDato.length) return null;
  const minimo = Math.min(50, Math.floor(Math.min(...conDato.map((x) => x.peor)) / 10) * 10);
  const pos = (v: number) => `${((Math.max(v, minimo) - minimo) / (100 - minimo)) * 100}%`;
  const cumplen = conDato.filter((x) => x.peor >= ACIERTO_MINIMO).length;
  const marcas: number[] = [];
  for (let v = minimo; v <= 100; v += 10) marcas.push(v);
  return (
    <div className="aciertos">
      <p className="aciertos-resumen"><strong>{num(cumplen)}</strong> {t("de", "of")} {num(conDato.length)} {t(`evaluaciones llegan al ${ACIERTO_MINIMO} %`, `evaluations reach ${ACIERTO_MINIMO}%`)}</p>
      <div className="aciertos-fila aciertos-cab" aria-hidden="true">
        <span />
        <span className="aciertos-eje">{marcas.map((v) => <span key={v} style={{ left: pos(v) }}>{v}</span>)}</span>
        <span />
      </div>
      <ul>
        {conDato.map(({ f, peor }) => (
          <li key={f.modelo} className={`aciertos-fila ${peor >= ACIERTO_MINIMO ? "cumple" : "no-cumple"}`}>
            <span className="aciertos-nombre">{legible(f.modelo)}</span>
            <span className="aciertos-pista" aria-hidden="true">
              <i className="aciertos-umbral" style={{ left: pos(ACIERTO_MINIMO) }} />
              {f.aciertoValidacion != null && f.aciertoTest != null && (
                <i className="aciertos-tramo" style={{
                  left: pos(Math.min(f.aciertoValidacion, f.aciertoTest)),
                  width: `calc(${pos(Math.max(f.aciertoValidacion, f.aciertoTest))} - ${pos(Math.min(f.aciertoValidacion, f.aciertoTest))})`,
                }} />
              )}
              {f.aciertoValidacion != null && <i className="aciertos-val" style={{ left: pos(f.aciertoValidacion) }} />}
              {f.aciertoTest != null && <i className="aciertos-test" style={{ left: pos(f.aciertoTest) }} />}
            </span>
            <span className="aciertos-v">
              {pctN(peor, 1)}
              <span className="sr-only">
                {f.aciertoValidacion != null ? `, ${t("validación", "validation")} ${pctN(f.aciertoValidacion, 1)}` : ""}
                {f.aciertoTest != null ? `, ${t("prueba", "test")} ${pctN(f.aciertoTest, 1)}` : ""}
                {peor >= ACIERTO_MINIMO ? t(", cumple", ", meets the target") : t(", no cumple", ", below the target")}
              </span>
            </span>
          </li>
        ))}
      </ul>
      <p className="aciertos-leyenda">
        <span><i className="aciertos-val" aria-hidden="true" /> {conGlosario(t("validación", "validation"))}</span>
        <span><i className="aciertos-test" aria-hidden="true" /> {conGlosario(t("prueba", "test"))}</span>
        <span><i className="aciertos-umbral-ley" aria-hidden="true" /> {t("mínimo exigido", "minimum required")} ({pctN(ACIERTO_MINIMO)})</span>
        <span>{conGlosario(t("La cifra es el peor de los dos. Acierto = 100 − WAPE.", "The figure is the worse of the two. Accuracy = 100 − WAPE."))}</span>
      </p>
    </div>
  );
}

/** «2015-01» → 2015,0; «2024» → 2024,0 (año con fracción, para dibujar periodos). */
export function anioDe(v: string | null): number | null {
  if (!v) return null;
  const m = v.match(/^(\d{4})(?:-(\d{2}))?/);
  return m ? Number(m[1]) + (m[2] ? (Number(m[2]) - 1) / 12 : 0) : null;
}

/** Periodo de cada dato de un modelo sobre un eje de años común (la tabla de al lado da las cifras exactas). */
export function LineaDatos({ datos }: { datos: DatoFicha[] }) {
  const tramos = datos.map((d) => ({ d, desde: anioDe(d.desde), hasta: anioDe(d.hasta) }));
  const anios = tramos.flatMap((t) => [t.desde, t.hasta]).filter((v): v is number => v != null);
  if (!anios.length) return null;
  const ini = Math.floor(Math.min(...anios));
  const fin = Math.ceil(Math.max(...anios) + 1 / 12);
  const pos = (v: number) => ((v - ini) / (fin - ini || 1)) * 100;
  const pasoAnios = fin - ini > 24 ? 10 : fin - ini > 10 ? 5 : 2;
  const marcas: number[] = [];
  for (let a = Math.ceil(ini / pasoAnios) * pasoAnios; a <= fin; a += pasoAnios) marcas.push(a);
  return (
    <div className="linea-datos" aria-hidden="true">
      {tramos.map(({ d, desde, hasta }) => (
        <div key={d.fuente + d.variable} className="linea-datos-fila">
          <span className="linea-datos-et">{td(d.variable)}</span>
          <span className="linea-datos-pista">
            {desde != null && hasta != null
              ? <span style={{ left: `${pos(desde)}%`, width: `${Math.max(pos(hasta + 1 / 12) - pos(desde), 0.8)}%` }} />
              : <i>{t("fijo", "fixed")}</i>}
          </span>
        </div>
      ))}
      <div className="linea-datos-fila">
        <span />
        <span className="linea-datos-eje">{marcas.map((a) => <span key={a} style={{ left: `${pos(a)}%` }}>{a}</span>)}</span>
      </div>
    </div>
  );
}
