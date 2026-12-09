/**
 * Qué importa en cada fase del CPD (cpd.fases, publicado en tipos_cpd[].fases): el flujo de caja de cada año de su vida
 * (obra, arranque y operación) y, para cada factor, si separa a las provincias ese año. Cada año es una regresión con
 * los tres factores a la vez; un factor cuenta si su aporte único es significativo (contraste F al 5 %) y su intensidad
 * es el R² del factor solo. Los años seguidos iguales se juntan en una columna. Solo dibuja cifras publicadas.
 */
import type { AporteFactor, FasesTipo, Prediccion } from "../data/prediccion";
import { millones, num, pct } from "../format";
import { t, td } from "../i18n";
import { conGlosario } from "./Glosario";
import { pIgual } from "./EstadisticaModelo";

const NOMBRE_FASE: Record<string, string> = {
  get obra() { return t("Obra", "Build"); },
  get arranque() { return t("Arranque", "Ramp-up"); },
  get operacion() { return t("Operación", "Operation"); },
};
const CORTO: Record<string, string> = {
  get mano_obra() { return t("Obreros que faltan", "Missing workers"); },
  get suelo() { return t("Precio del suelo", "Land price"); },
  get temperatura() { return t("Temperatura", "Temperature"); },
  get medio_plazo() { return t("Clima previsto (PUE)", "Forecast climate (PUE)"); },
};
const EN_FASE: Record<string, string> = {
  get obra() { return t("la obra", "the build"); },
  get arranque() { return t("el arranque", "the ramp-up"); },
  get operacion() { return t("la operación", "operation"); },
};

interface Columna { desde: number; hasta: number; fase: string; etiqueta: string }

const igual = (a: AporteFactor | null | undefined, b: AporteFactor | null | undefined) =>
  (a == null && b == null) || (a != null && b != null && a.significativo === b.significativo && Math.abs((a.r2Simple ?? 0) - (b.r2Simple ?? 0)) < 1e-3);

/** Junta los años seguidos de la misma fase con el mismo flujo y la misma importancia de cada factor. */
function columnas(f: FasesTipo): Columna[] {
  const cols: Columna[] = [];
  f.calendario.forEach((a, i) => {
    const previa = cols[cols.length - 1];
    const repetido = previa && previa.fase === a.fase
      && Math.abs((f.flujo[i]?.media ?? 0) - (f.flujo[previa.desde]?.media ?? 0)) < 1
      && f.factores.every((x) => igual(x.porAnio[i], x.porAnio[previa.desde]));
    if (repetido) previa.hasta = i;
    else cols.push({ desde: i, hasta: i, fase: a.fase, etiqueta: "" });
  });
  for (const c of cols) {
    const a = td(f.calendario[c.desde]!.etiqueta), b = td(f.calendario[c.hasta]!.etiqueta);
    c.etiqueta = c.desde === c.hasta ? a : `${a.replace(/^(Año|Year) /, t("Años ", "Years "))} ${t("a", "to")} ${b.replace(/^(Año|Year) /, "")}`;
  }
  return cols;
}

/** Una frase por factor: en qué fases separa a las provincias y cuánto como mucho. */
function resumenFactor(f: FasesTipo["factores"][number], cols: Columna[]): string {
  const cuenta = cols.filter((c) => f.porAnio[c.desde]?.significativo);
  const corto = CORTO[f.id] ?? td(f.nombre);
  if (!cuenta.length) return `${corto}: ${t("no separa a las provincias en ningún año.", "does not tell the provinces apart in any year.")}`;
  const fases = [...new Set(cuenta.map((c) => c.fase))];
  const maximo = Math.max(...cuenta.map((c) => f.porAnio[c.desde]?.r2Simple ?? 0));
  const resto = [...new Set(cols.map((c) => c.fase))].filter((x) => !fases.includes(x));
  const y = t(" y ", " and ");
  const donde = fases.length === 1 && fases[0] === "obra" ? t("solo en la obra", "only during the build")
    : fases.includes("arranque") && fases.includes("operacion") && !fases.includes("obra")
      ? t("desde que el CPD funciona, todos los años", "from when the data centre is running, every year")
      : `${t("en", "in")} ${fases.map((x) => EN_FASE[x]).join(y)}`;
  return `${corto}: ${t("cuenta", "matters")} ${donde} (${t("explica hasta el", "explains up to")} ${pct(maximo)} ${t("de las diferencias de un año", "of the differences in a year")})${
    resto.length ? `; ${t("en", "in")} ${resto.map((x) => EN_FASE[x]).join(y)} ${t("no separa a las provincias", "it does not tell the provinces apart")}` : ""}.`;
}

export function FasesCpd({ prediccion }: { prediccion: Prediccion }) {
  const tipo = prediccion.tipos?.find((x) => x.id === prediccion.tipoActivo);
  const f = tipo?.fases;
  if (!tipo || !f || !f.flujo.length) return null;
  const cols = columnas(f);
  // Filas que mueven el flujo entre provincias (con su aporte de cada año) y el resto de modelos (con su motivo).
  const dinero = f.factores.filter((x) => !x.motivo);
  const otros = f.factores.filter((x) => x.motivo);
  const maximo = Math.max(...cols.map((c) => Math.abs(f.flujo[c.desde]?.media ?? 0)), 1);
  const vanBase = [...prediccion.provincias.values()].map((p) => p.van_eur).filter((v): v is number => v != null);
  const vanBaseMedia = vanBase.length ? vanBase.reduce((s, v) => s + v, 0) / vanBase.length : null;
  const recuperacionBase = [...prediccion.provincias.values()].map((p) => p.payback_anos).filter((v): v is number => v != null);
  const s = f.supuestos;
  const plantilla = { gridTemplateColumns: `minmax(9rem, 13rem) repeat(${cols.length}, minmax(3.6rem, 1fr))` };
  const tramos = cols.reduce<{ fase: string; n: number }[]>((acc, c) => {
    const ultimo = acc[acc.length - 1];
    if (ultimo && ultimo.fase === c.fase) ultimo.n += 1;
    else acc.push({ fase: c.fase, n: 1 });
    return acc;
  }, []);

  return (
    <section className="seccion fases" aria-labelledby="fases-titulo">
      <h3 id="fases-titulo" className="seccion-titulo">
        {t("Qué importa en cada fase del CPD", "What matters in each phase of the data centre")} <span className="h-nota">{t("CPD", "Data centre")} {td(tipo.nombre)} · {f.calendario.length} {t("años", "years")}</span>
      </h3>
      <p className="lema">
        {conGlosario(t(`Cada año, una regresión lineal entre las 52 provincias del flujo de caja de ese año sobre los ${dinero.length} factores que lo mueven, a la vez. Una celda rellena es significativa (p < 0,05): ese año el factor separa a las provincias. Debajo, los demás modelos y por qué no separan a las provincias en el dinero.`,
          `Each year, a linear regression across the 52 provinces of that year's cash flow on the ${dinero.length} factors that move it, all at once. A filled cell is significant (p < 0.05): that year the factor tells the provinces apart. Below, the other models and why they do not tell the provinces apart in money terms.`))}
      </p>

      <div className="fases-marco">
        <div className="fases-rejilla" style={plantilla} role="table" aria-label={t(`Qué separa a las provincias cada año de la vida de un CPD ${tipo.nombre}`, `What tells the provinces apart in each year of the life of a ${td(tipo.nombre)} data centre`)}>
          <div className="fases-fila fases-tramos" role="row">
            <span role="columnheader" />
            {tramos.map((tr, i) => (
              <span key={i} role="columnheader" className={`fases-tramo es-${tr.fase}`} style={{ gridColumn: `span ${tr.n}` }}>{NOMBRE_FASE[tr.fase]}</span>
            ))}
          </div>
          <div className="fases-fila" role="row">
            <span role="rowheader" className="fases-nombre">{t("Año", "Year")}</span>
            {cols.map((c) => <span key={c.desde} role="columnheader" className="fases-anio">{c.etiqueta}</span>)}
          </div>
          <div className="fases-fila fases-flujo" role="row">
            <span role="rowheader" className="fases-nombre">{t("Flujo de caja medio", "Average cash flow")}<small>{t("M€ por año", "M€ per year")}</small></span>
            {cols.map((c) => {
              const v = f.flujo[c.desde]?.media ?? 0;
              const alto = `${(Math.abs(v) / maximo) * 100}%`;
              return (
                <span key={c.desde} role="cell" className="fases-barra"
                  title={`${c.etiqueta}: ${millones(v)} ${t("de media", "on average")} (${t("de", "from")} ${millones(f.flujo[c.desde]?.min)} ${t("a", "to")} ${millones(f.flujo[c.desde]?.max)})`}>
                  <span className="fases-pos">{v > 0 && <i style={{ height: alto }} />}</span>
                  <span className="fases-neg">{v < 0 && <i style={{ height: alto }} />}</span>
                  <b>{v > 0 ? "+" : ""}{num(v / 1e6, Math.abs(v) >= 1e8 ? 0 : 1)}</b>
                </span>
              );
            })}
          </div>
          {dinero.map((x) => (
            <div key={x.id} className="fases-fila" role="row">
              <span role="rowheader" className="fases-nombre">{CORTO[x.id] ?? td(x.nombre)}<small>{td(x.unidad)}</small></span>
              {cols.map((c) => {
                const a = x.porAnio[c.desde];
                if (!a) return <span key={c.desde} role="cell" className="fases-celda es-nada" title={`${c.etiqueta}: ${t("no varía entre provincias", "does not vary between provinces")}`}>—</span>;
                const fuerza = a.significativo ? Math.max(0.12, a.r2Simple ?? 0) : 0;
                return (
                  <span key={c.desde} role="cell"
                    className={`fases-celda${a.significativo ? " es-significativo" : ""}${a.significativo && fuerza < 0.5 ? " es-debil" : ""}`}
                    style={a.significativo ? { background: `color-mix(in oklab, var(--texto) ${Math.round(fuerza * 70)}%, transparent)` } : undefined}
                    title={`${c.etiqueta} · ${CORTO[x.id] ?? td(x.nombre)}: ${a.significativo ? `${t("explica el", "explains")} ${pct(a.r2Simple)} ${t("de las diferencias", "of the differences")}` : t("no significativo", "not significant")} (${pIgual(a.pValor)})`}>
                    {a.significativo ? pct(a.r2Simple) : "·"}
                  </span>
                );
              })}
            </div>
          ))}
          {otros.length > 0 && (
            <div className="fases-fila" role="row">
              <span role="rowheader" className="fases-grupo" style={{ gridColumn: "1 / -1" }}>
                {t("Los demás modelos: no separan a las provincias en el dinero", "The other models: they do not tell the provinces apart in money terms")}
              </span>
            </div>
          )}
          {otros.map((x) => (
            <div key={x.id} className="fases-fila" role="row">
              <span role="rowheader" className="fases-nombre es-otro">{td(x.nombre)}</span>
              <span role="cell" className="fases-motivo" style={{ gridColumn: `span ${cols.length}` }}>{conGlosario(td(x.motivo))}</span>
            </div>
          ))}
        </div>
      </div>

      <ul className="fases-resumen">
        {dinero.map((x) => <li key={x.id}>{conGlosario(resumenFactor(x, cols))}</li>)}
      </ul>

      <dl className="fases-cifras">
        <div>
          <dt>{t("VAN con obra y arranque", "NPV with build and ramp-up")}</dt>
          <dd><strong>{millones(f.van.media)}</strong> {t("de media", "on average")}<small>{t("de", "from")} {millones(f.van.min)} {t("a", "to")} {millones(f.van.max)}</small></dd>
        </div>
        <div>
          <dt>{t("VAN del mapa (opera desde el primer día)", "Map NPV (operates from day one)")}</dt>
          <dd><strong>{millones(vanBaseMedia)}</strong> {t("de media", "on average")}</dd>
        </div>
        <div>
          <dt>{t("Se recupera", "Pays back")}</dt>
          <dd>
            <strong>{num(f.recuperacionAnios.media, 1)} {t("años", "years")}</strong> {t("desde que empieza la obra", "from the start of the build")}
            {recuperacionBase.length > 0 && <small>{num(recuperacionBase.reduce((a, b) => a + b, 0) / recuperacionBase.length, 1)} {t("años contando desde que opera", "years counted from when it operates")}</small>}
          </dd>
        </div>
        <div>
          <dt>{t("Provincias sin obreros suficientes", "Provinces without enough workers")}</dt>
          <dd><strong>{num(f.provinciasConDesplazados)} {t("de", "of")} {num(prediccion.provincias.size)}</strong><small>{t("para", "for")} {num(s.obrerosPico)} {t("obreros en el pico", "workers at the peak")}</small></dd>
        </div>
      </dl>

      <p className="fases-nota">
        {conGlosario(t(
          `Supuestos a calibrar: obra de ${num(s.obraAnios)} años (${s.repartoInversion.map((v) => pct(v)).join(" y ")} de la inversión), ${num(s.obrerosPico)} obreros en el pico (${pct(s.obrerosPorAnio[0])} el primer año); los que la provincia no cubre con sus parados de construcción e industria vienen de fuera con una dieta de ${num(s.dietaDesplazadoEurDia, 2)} € al día (convenio de la construcción de Cáceres, 2025); ocupación del ${s.arranqueOcupacion.map((v) => pct(v)).join(" y ")} los primeros años (después, ${pct(s.ocupacion)}); y suelo de ${num((s.superficieM2 ?? 0) / 10_000, 1)} ha al precio medio del suelo urbano (cota alta). El VAN baja porque se paga la obra antes de ingresar nada.`,
          `Assumptions to calibrate: a ${num(s.obraAnios)}-year build (${s.repartoInversion.map((v) => pct(v)).join(" and ")} of the investment), ${num(s.obrerosPico)} workers at the peak (${pct(s.obrerosPorAnio[0])} in the first year); those the province cannot cover with its unemployed in construction and industry come from elsewhere on a per diem of ${num(s.dietaDesplazadoEurDia, 2)} € a day (Cáceres construction collective agreement, 2025); occupancy of ${s.arranqueOcupacion.map((v) => pct(v)).join(" and ")} in the first years (afterwards, ${pct(s.ocupacion)}); and ${num((s.superficieM2 ?? 0) / 10_000, 1)} ha of land at the average urban land price (upper bound). The NPV falls because the build is paid for before any income arrives.`))}
      </p>

      <details className="gp-datos">
        <summary>
          <svg width="14" height="12" viewBox="0 0 14 12" aria-hidden="true" focusable="false">
            <path d="M1 1h12v10H1zM1 4.5h12M1 8h12M5.5 1v10" fill="none" stroke="currentColor" strokeWidth="1.2" />
          </svg>
          {t("Ver los datos", "View the data")}
          <small>{num(f.calendario.length)} {t("años", "years")}</small>
        </summary>
        <div className="gp-tabla">
          <table>
            <caption className="sr-only">{t("Flujo de caja y qué separa a las provincias en cada año", "Cash flow and what tells the provinces apart in each year")}</caption>
            <thead>
              <tr>
                <th scope="col">{t("Año", "Year")}</th><th scope="col">{t("Fase", "Phase")}</th><th scope="col">{t("Flujo medio (M€)", "Average cash flow (M€)")}</th>
                <th scope="col">{t("De … a … (M€)", "From … to … (M€)")}</th><th scope="col">{t("R² juntos", "Combined R²")}</th><th scope="col">{t("Qué separa", "What tells them apart")}</th>
              </tr>
            </thead>
            <tbody>
              {f.calendario.map((a, i) => {
                const separa = f.factores.filter((x) => x.porAnio[i]?.significativo).map((x) => `${CORTO[x.id] ?? td(x.nombre)} (${pct(x.porAnio[i]!.r2Simple)})`);
                return (
                  <tr key={a.t}>
                    <th scope="row">{td(a.etiqueta)}</th>
                    <td>{NOMBRE_FASE[a.fase]}</td>
                    <td>{num((f.flujo[i]?.media ?? 0) / 1e6, 1)}</td>
                    <td>{num((f.flujo[i]?.min ?? 0) / 1e6, 1)} {t("a", "to")} {num((f.flujo[i]?.max ?? 0) / 1e6, 1)}</td>
                    <td>{f.r2[i] == null ? "—" : num(f.r2[i]!, 2)}</td>
                    <td>{separa.length ? separa.join(", ") : t("nada (igual en todas)", "nothing (the same in all)")}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </details>
    </section>
  );
}
