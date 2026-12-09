import { useMemo, useState } from "react";
import type { ProvinciaMeta } from "../data/types";
import { rangoVanClasificadas, type ClaseRentabilidad, type Prediccion, type ProvinciaPrediccion } from "../data/prediccion";
import { diaHora, millones, normalizar, num, pct } from "../format";
import { t, td } from "../i18n";
import { COLOR_CLASE, nombreClaseDe, ORDEN_CLASE } from "../model/colores";
import { IconoClase } from "./IconoClase";
import { conGlosario } from "./Glosario";
import { InfoTipo, SelectorTipo } from "./TipoCpd";

interface Props {
  meta: ProvinciaMeta[];
  prediccion: Prediccion;
  onProvincia: (codigo: string) => void;
  onResaltar: (codigo: string | null) => void;
  /** Cambia el tipo de CPD (escala); sin él, no se enseña el selector. */
  onTipo?: (tipo: string) => void;
}

interface Fila {
  meta: ProvinciaMeta;
  d: ProvinciaPrediccion | undefined;
}

/**
 * Qué es la cifra en M€: el VAN, no lo que cuesta el CPD. Frase con la inversión (CAPEX, €) y los supuestos del VAN
 * (tasa de descuento y vida útil). Null si falta la inversión.
 */
export function fraseVan(
  inversion: number | null | undefined, potenciaMw: number | null | undefined, prediccion: Prediccion, d?: ProvinciaPrediccion,
): string | null {
  if (inversion == null) return null;
  const s = prediccion.supuestosFinancieros;
  const tasa = s?.tasa_descuento != null ? ` ${t("y ganar un", "and earn")} ${pct(s.tasa_descuento)} ${t("al año", "a year")}` : "";
  const vida = s?.vida_util_anos ? ` ${t("durante", "over")} ${num(s.vida_util_anos)} ${t("años", "years")}` : "";
  const mw = potenciaMw ? ` (${num(potenciaMw)} MW × ${num(inversion / potenciaMw / 1e6, 1)} M€/MW)` : "";
  const opex = d?.opex_eur_anual != null ? ` ${t("y operarlo", "and run it for")} ${millones(d.opex_eur_anual)} ${t("al año", "a year")}` : "";
  let texto = `${t("Construirlo cuesta", "Building it costs")} ${millones(inversion)}${mw}${opex}.`;
  if (d) {
    const ganancia = gananciaNeta(d);
    texto += d.payback_anos == null
      ? ` ${t("No se recupera en su vida útil.", "It does not pay back within its useful life.")}`
      : ` ${t("Se recupera en", "It pays back in")} ${num(d.payback_anos, 1)} ${t("años", "years")}${ganancia != null && s?.vida_util_anos
        ? ` ${t("y en", "and over")} ${num(s.vida_util_anos)} ${t("años deja", "years it leaves")} ${millones(ganancia)} ${t("netos", "net")}` : ""}.`;
  }
  return `${texto} ${t("El VAN es lo que queda tras recuperar esa inversión", "The NPV is what is left after recovering that investment")}${tasa}${vida}.`;
}

/** Lo que deja el CPD en toda su vida útil, sin descontar (€): ROI × inversión = Σ flujos − inversión. */
export function gananciaNeta(d: ProvinciaPrediccion): number | null {
  return d.roi != null && d.capex_eur != null ? d.roi * d.capex_eur : null;
}

/** Millones sin la unidad (va en la cabecera de la columna): 6,1 o 397. */
function cifraM(v: number | null | undefined): string {
  if (v == null) return "—";
  const m = v / 1e6;
  return num(m, Math.abs(m) >= 100 ? 0 : 1);
}

/** «54–57» o «55» si los dos extremos se escriben igual. */
function rango(valores: number[], decimales: number): string | null {
  if (!valores.length) return null;
  const a = num(Math.min(...valores), decimales), b = num(Math.max(...valores), decimales);
  return a === b ? a : `${a}–${b}`;
}

/** Cuánto cuesta, cuánto gasta al año, cuándo se recupera y cuánto deja: de la provincia peor a la mejor. */
function ResumenInversion({ prediccion, inversion, potenciaMw }: {
  prediccion: Prediccion; inversion: number | null; potenciaMw: number | null | undefined;
}) {
  const vida = prediccion.supuestosFinancieros?.vida_util_anos;
  const conVan = [...prediccion.provincias.values()].filter((d) => d.van_eur != null);
  const opex = rango(conVan.map((d) => d.opex_eur_anual).filter((v): v is number => v != null).map((v) => v / 1e6), 0);
  const recupera = rango(conVan.map((d) => d.payback_anos).filter((v): v is number => v != null), 1);
  const gana = rango(conVan.map(gananciaNeta).filter((v): v is number => v != null).map((v) => v / 1e6), 0);
  if (inversion == null || !conVan.length) return null;
  return (
    <ol className="inversion-pasos" aria-label={t("Cuánto cuesta y cuánto deja el CPD, de la peor a la mejor provincia", "What the data centre costs and what it leaves, from the worst to the best province")}>
      <li>
        <span>{t("Construirlo", "Build it")}</span>
        <strong>{millones(inversion)}</strong>
        {potenciaMw ? <small>{num(potenciaMw)} MW × {num(inversion / potenciaMw / 1e6, 1)} M€/MW</small> : null}
      </li>
      {opex && <li><span>{t("Operarlo", "Run it")}</span><strong>{opex} M€</strong><small>{t("al año: luz, agua, personal, mantenimiento", "a year: electricity, water, staff, maintenance")}</small></li>}
      {recupera && <li><span>{t("Se recupera en", "Pays back in")}</span><strong>{recupera} {t("años", "years")}</strong><small>{t("según la provincia", "depending on the province")}</small></li>}
      {gana && vida ? <li><span>{t("En", "Over")} {num(vida)} {t("años deja", "years it leaves")}</span><strong>{gana} M€</strong><small>{t("netos, sin descontar", "net, undiscounted")}</small></li> : null}
    </ol>
  );
}

/** Inversión del tipo de CPD elegido; si no hay tipos, la de las provincias cuando es la misma en todas. */
function inversionComun(prediccion: Prediccion, tipo: { inversion_eur: number | null } | undefined): number | null {
  if (tipo?.inversion_eur != null) return tipo.inversion_eur;
  const valores = new Set([...prediccion.provincias.values()].map((d) => d.capex_eur).filter((v): v is number => v != null));
  return valores.size === 1 ? [...valores][0]! : null;
}

const porValor = (a: Fila, b: Fila) =>
  (b.d?.van_eur ?? -Infinity) - (a.d?.van_eur ?? -Infinity) ||
  (b.d?.score ?? -1) - (a.d?.score ?? -1) ||
  a.meta.nombre.localeCompare(b.meta.nombre, "es");

/** Vista nacional: reparto por clase (una barra) y las provincias agrupadas por rentabilidad. */
export function Ranking({ meta, prediccion, onProvincia, onResaltar, onTipo }: Props) {
  const tipoInfo = prediccion.tipos?.find((x) => x.id === prediccion.tipoActivo);
  const [busca, setBusca] = useState("");
  const filas = useMemo(() => meta.map((m) => ({ meta: m, d: prediccion.provincias.get(m.codigo) })), [meta, prediccion]);
  const q = normalizar(busca.trim());
  const coincide = (f: Fila) => !q || normalizar(f.meta.nombre).includes(q) || normalizar(f.meta.capital).includes(q);

  const rango = useMemo(() => rangoVanClasificadas(prediccion), [prediccion]);
  const grupos = ORDEN_CLASE.map((c) => ({ clase: c, filas: filas.filter((f) => f.d?.clase === c).sort(porValor) }));
  const sinDatos = filas.filter((f) => !f.d?.clase).sort((a, b) => a.meta.nombre.localeCompare(b.meta.nombre, "es"));
  const total = filas.length;
  const legado = prediccion.origen === "legado" || prediccion.tipo === "demo";
  const nombreClase = (clase: ClaseRentabilidad) => nombreClaseDe(clase, null, legado);
  const descartes = filas.filter((f) => f.d?.estado === "No viable").length;
  const pendientes = filas.filter((f) => f.d?.estado === "Pendiente de verificar").length;
  const hayVan = filas.some((f) => f.d?.van_eur != null);
  const vida = prediccion.supuestosFinancieros?.vida_util_anos;
  const tasa = prediccion.supuestosFinancieros?.tasa_descuento;
  const inversion = inversionComun(prediccion, tipoInfo);
  const etiquetaDinero = (d: ProvinciaPrediccion | undefined) => {
    if (d?.van_eur == null) return "";
    const g = gananciaNeta(d);
    return `${d.payback_anos == null ? `, ${t("no se recupera", "does not pay back")}` : `, ${t("se recupera en", "pays back in")} ${num(d.payback_anos, 1)} ${t("años", "years")}`}${g != null && vida ? `, ${t("deja", "leaves")} ${millones(g)} ${t("en", "over")} ${num(vida)} ${t("años", "years")}` : ""}, ${t("VAN", "NPV")} ${millones(d.van_eur)}`;
  };

  const fila = (f: Fila) => (
    <li key={f.meta.codigo}>
      <button
        type="button"
        className="fila"
        onClick={() => onProvincia(f.meta.codigo)}
        onMouseEnter={() => onResaltar(f.meta.codigo)}
        onMouseLeave={() => onResaltar(null)}
        onFocus={() => onResaltar(f.meta.codigo)}
        onBlur={() => onResaltar(null)}
        aria-label={`${f.meta.nombre}: ${t("idoneidad", "suitability")} ${f.d?.clase ? nombreClase(f.d.clase).toLowerCase() : t("sin datos", "no data")}${etiquetaDinero(f.d)}${f.d?.estado ? ", " + td(f.d.estado).toLowerCase() : ""}`}
      >
        <span className="fila-nombre">{f.meta.nombre}</span>
        {f.d?.van_eur != null && (
          <>
            <span className="fila-dato">{f.d.payback_anos == null ? "—" : num(f.d.payback_anos, 1)}</span>
            <span className="fila-dato">{cifraM(gananciaNeta(f.d))}</span>
            <span className="fila-valor">{cifraM(f.d.van_eur)}</span>
          </>
        )}
      </button>
    </li>
  );

  return (
    <section className="ranking" aria-labelledby="r-titulo">
      <header className="ranking-cab">
        <h2 id="r-titulo">{t("Idoneidad de un CPD por provincia", "Data-centre suitability by province")}</h2>
        <p className="sub">
          {prediccion.tipo === "real"
            ? `${t("Predicción del modelo", "Model prediction")}${prediccion.generado ? ` · ${diaHora(Date.parse(prediccion.generado))}` : ""}`
            : prediccion.tipo === "simulacion"
              ? `${t("Simulación con datos reales", "Simulation with real data")}${prediccion.actualizado ? ` · ${t("actualizados el", "updated on")} ${diaHora(Date.parse(prediccion.actualizado))}` : ""}`
              : `${t("Demostración con datos sintéticos", "Demo with synthetic data")} · ${prediccion.provincias.size} ${t("de", "of")} ${total} ${t("provincias", "provinces")}`}
        </p>
        {prediccion.tipos && onTipo && (
          <SelectorTipo tipos={prediccion.tipos} activo={prediccion.tipoActivo} onTipo={onTipo} />
        )}
        {tipoInfo && <InfoTipo tipo={tipoInfo} prediccion={prediccion} />}
        <div className="reparto" role="img" aria-label={`${grupos.map((g) => `${g.filas.length} ${nombreClase(g.clase).toLowerCase()}`).join(", ")}, ${sinDatos.length} ${t("sin datos", "no data")}`}>
          {grupos.map((g) =>
            g.filas.length ? <span key={g.clase} style={{ flexGrow: g.filas.length, background: COLOR_CLASE[g.clase] }} /> : null,
          )}
          {sinDatos.length > 0 && <span className="reparto-sin" style={{ flexGrow: sinDatos.length }} />}
        </div>
        <ul className="reparto-ley">
          {grupos.map((g) => (
            <li key={g.clase}>
              <IconoClase clase={g.clase} tam={13} />
              <strong>{g.filas.length}</strong> {nombreClase(g.clase).toLowerCase()}
            </li>
          ))}
          {sinDatos.length > 0 && (
            <li>
              <span className="muestra-rayado" aria-hidden="true" />
              <strong>{sinDatos.length}</strong> {t("sin datos", "no data")}
            </li>
          )}
        </ul>
        {prediccion.tipo !== "real" && (
          <p className="nota-clase">
            {conGlosario(legado
              ? t("Las clases son los tercios del VAN simulado. La última clase agrupa descartes de esta copia y casos con VAN ≤ 0.",
                "The classes are the thirds of the simulated NPV. The last class groups the rejections in this copy and cases with NPV ≤ 0.")
              : t("Las clases son los tercios de la idoneidad del tipo de CPD elegido: para edge y colocation pesa sobre todo la demanda (donde están los clientes, como en la realidad), y para hiperescala y campus de IA la red y la energía. Si la red de la comunidad o los trabajadores de la provincia no llegan, como mucho «baja». «Descartada»: no viable o VAN ≤ 0. Más detalle en «Qué tiene en cuenta».",
                "The classes are the thirds of the suitability of the chosen data-centre type: for edge and colocation, demand weighs most (where the customers are, as in reality), and for hyperscale and AI campus, the grid and energy. If the region's grid or the province's workforce fall short, it is “low” at best. “Discarded”: not viable or NPV ≤ 0. More detail under “What it takes into account”."))}
            {rango ? ` ${t("VAN de las clasificadas: de", "NPV of the classified provinces: from")} ${millones(rango.min)} ${t("a", "to")} ${millones(rango.max)}.` : ""}
          </p>
        )}
        {(pendientes > 0 || descartes > 0) && (
          <p className="nota-clase">
            {t("Verificación territorial", "Territorial verification")} · {pendientes} {t("pendientes", "pending")} · {descartes} {t("descartes técnicos", "technical rejections")}
          </p>
        )}
        <label className="buscador">
          <span className="sr-only">{t("Buscar provincia", "Search province")}</span>
          <input type="search" value={busca} onChange={(e) => setBusca(e.target.value)} placeholder={t("Buscar provincia", "Search province")} autoComplete="off" spellCheck={false} />
        </label>
      </header>

      {hayVan && (
        <div className="lista-cab">
          <ResumenInversion prediccion={prediccion} inversion={inversion} potenciaMw={tipoInfo?.potencia_ti_mw} />
          <p className="lista-nota">
            {conGlosario(`${t("El VAN es lo que queda tras recuperar la inversión", "The NPV is what is left after recovering the investment")}${tasa != null ? ` ${t("y ganar un", "and earn")} ${pct(tasa)} ${t("al año", "a year")}` : ""}${vida ? ` ${t("durante", "over")} ${num(vida)} ${t("años", "years")}` : ""}${t("; ordena cada grupo.", "; it sorts each group.")}`)}
          </p>
          <p className="lista-columnas" aria-hidden="true">
            <span>{t("Provincia", "Province")}</span>
            <span>{t("Recupera", "Payback")}<small>{t("años", "years")}</small></span>
            <span>{t("Deja", "Leaves")}<small>{vida ? `M€, ${num(vida)} ${t("a.", "yr")}` : "M€"}</small></span>
            <span>{t("VAN", "NPV")}<small>M€</small></span>
          </p>
        </div>
      )}

      {grupos.map((g) => {
        const visibles = g.filas.filter(coincide);
        if (!visibles.length) return null;
        return (
          <section key={g.clase} className="grupo" aria-labelledby={`g-${g.clase}`}>
            <h3 id={`g-${g.clase}`}>
              <IconoClase clase={g.clase as ClaseRentabilidad} tam={15} />
              {nombreClase(g.clase)}
              <span className="grupo-n">{g.filas.length}</span>
            </h3>
            <ol>{visibles.map(fila)}</ol>
          </section>
        );
      })}

      {sinDatos.some(coincide) && (
        <details className="grupo grupo-sin" open={Boolean(q)}>
          <summary>
            <span className="muestra-rayado" aria-hidden="true" />
            {t("Sin datos todavía", "No data yet")}
            <span className="grupo-n">{sinDatos.length}</span>
          </summary>
          <ol>{sinDatos.filter(coincide).map(fila)}</ol>
        </details>
      )}
      {!filas.some(coincide) && <p className="vacio">{t("Ninguna provincia coincide con", "No province matches")} {t("«", "“")}{busca}{t("»", "”")}.</p>}
    </section>
  );
}
