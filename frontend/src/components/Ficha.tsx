import { useEffect, useMemo, useRef } from "react";
import type { Municipio, PropsProvincia, ProvinciaMeta, Viabilidad } from "../data/types";
import { rangoVanClasificadas, type ClaseRentabilidad, type Prediccion, type ProvinciaPrediccion } from "../data/prediccion";
import type { EnVivo } from "../live/usePolling";
import type { Demanda, Mix, Precios } from "../live/redata";
import type { TiempoActual } from "../live/openmeteo";
import { diaHora, mesLegible, millones, num, pct } from "../format";
import { t, td } from "../i18n";
import { COLOR_CLASE, nombreClaseDe } from "../model/colores";
import { UMBRAL_FREE_COOLING_C, recalcularConPrecio } from "../model/finanzas";
import { BloqueManoObra, SelectorTipo } from "./TipoCpd";
import { CascadaVan, CurvaVanPrecio, DesgloseClase } from "./Calculos";
import { conGlosario, nombreModelo } from "./Glosario";
import { BloqueTerritorio } from "./BloqueTerritorio";
import { Flap } from "./Flap";
import { IconoClase } from "./IconoClase";
import { fraseVan } from "./Ranking";
import { Barra, Comparativa, Flecha, GraficoPrecio, Vivo, type ItemComparativa } from "./Piezas";
import { GraficoPrevision } from "./GraficoPrevision";
import { ModeloZona } from "./ModeloZona";
import { ACIERTO_MINIMO, type ImpactoLocal, type OperacionPrevista, type PrecioReal, type Previsiones, type RenovableReal, type SeriePrevista, type TemperaturaPrevista } from "../data/previsiones";

interface Props {
  meta: ProvinciaMeta;
  geoProps: PropsProvincia | undefined;
  prediccion: Prediccion;
  previsiones: Previsiones | null;
  estadoPrevisiones: "cargando" | "disponible" | "sin_datos";
  enlaceModelos: string;
  viabilidad: Viabilidad;
  sitio: string | null;
  onSitio: (ine: string) => void;
  onVolver: () => void;
  precios: EnVivo<Precios>;
  demanda: EnVivo<Demanda>;
  mix: EnVivo<Mix>;
  tiempo: EnVivo<Record<string, TiempoActual>>;
  /** Cambia el tipo de CPD (escala) desde la ficha. */
  onTipo?: (tipo: string) => void;
}

/** Signo de porcentaje según el idioma: «12 %» en español, «12%» en inglés. */
const pc = () => t(" %", "%");

/** En la demostración, las cifras de otro municipio analizado de la misma provincia. */
function deMunicipio(m: Municipio, base: ProvinciaPrediccion, clase: ClaseRentabilidad | null): ProvinciaPrediccion {
  return {
    ...base,
    clase,
    score: m.score_global,
    estado: m.estado,
    van_eur: m.salidas.van_eur,
    roi: m.salidas.roi,
    payback_anos: m.salidas.payback_anos,
    capex_eur: m.salidas.capex_total_eur,
    opex_eur_anual: m.salidas.opex_eur,
    temp_media_anual_c: m.entradas.temp_media_c ?? null,
    estres_hidrico: m.entradas.estres_hidrico_idx ?? null,
    motivos: m.motivos,
  };
}


export function Ficha(p: Props) {
  const { meta, geoProps, prediccion, viabilidad } = p;
  const titulo = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    titulo.current?.focus({ preventScroll: true });
  }, [meta.codigo]);

  const demo = prediccion.tipo === "demo";
  const base = prediccion.provincias.get(meta.codigo);
  const porIne = useMemo(() => new Map(viabilidad.municipios.map((m) => [m.codigo_ine, m])), [viabilidad]);
  const sitios = demo && base?.municipios ? base.municipios.map((ine) => porIne.get(ine)).filter((m): m is Municipio => Boolean(m)) : [];
  const elegido = demo ? (sitios.find((m) => m.codigo_ine === p.sitio) ?? sitios[0]) : undefined;
  const d = base && elegido && elegido !== sitios[0] ? deMunicipio(elegido, base, prediccion.clasesMunicipio.get(elegido.codigo_ine) ?? null) : base;
  const tiempo = p.tiempo.datos?.[meta.codigo];
  const socio = p.previsiones?.socioeconomico ?? null;
  const socioProvincia = socio?.provincias.get(meta.codigo);
  const redCcaa = base?.codigo_ccaa ? p.previsiones?.redOtorgada.get(base.codigo_ccaa) : undefined;
  const empresaProvincia = p.previsiones?.empresas?.provincias.get(meta.codigo);
  const rango = useMemo(() => rangoVanClasificadas(prediccion), [prediccion]);
  const precio = p.previsiones?.precio;
  const comunidad = d?.ccaa ?? t("Comunidad autónoma", "Region");
  const ambito = d?.ambito_hidrografico;
  const renovables = d?.codigo_ccaa ? p.previsiones?.renovables.get(d.codigo_ccaa) : undefined;
  const generacion = d?.codigo_ccaa ? p.previsiones?.generacion.get(d.codigo_ccaa) : undefined;
  const reservas = ambito ? p.previsiones?.reservas.get(ambito) : undefined;
  const temperatura = p.previsiones?.temperatura.get(meta.codigo);
  const operacion = p.previsiones?.operacion.get(meta.codigo);
  const impacto = p.previsiones?.impacto.get(meta.codigo);
  const modelos = { previsiones: p.previsiones };
  const tipoInfo = prediccion.tipos?.find((x) => x.id === prediccion.tipoActivo);
  const notaVan = fraseVan(d?.capex_eur ?? tipoInfo?.inversion_eur, tipoInfo?.potencia_ti_mw, prediccion, d);
  const otroTipo = Boolean(prediccion.tipoActivo && prediccion.tipoPorDefecto && prediccion.tipoActivo !== prediccion.tipoPorDefecto);

  return (
    <article className="ficha" aria-labelledby="ficha-titulo">
      <button type="button" className="volver" onClick={p.onVolver}>
        <Flecha /> {t("Toda España", "All of Spain")} <kbd>Esc</kbd>
      </button>
      <header className="ficha-cab">
        <h2 id="ficha-titulo" ref={titulo} tabIndex={-1}>
          {meta.nombre}
        </h2>
        <p className="sub">
          {[d?.ccaa, geoProps?.n_municipios != null ? `${num(geoProps.n_municipios)} ${t("municipios", "municipalities")}` : null, geoProps?.area_km2 != null ? `${num(geoProps.area_km2)} km²` : null]
            .filter(Boolean)
            .join(" · ")}
        </p>
      </header>
      {prediccion.tipos && p.onTipo && (
        <SelectorTipo tipos={prediccion.tipos} activo={prediccion.tipoActivo} onTipo={p.onTipo} compacto />
      )}
      {otroTipo && (
        <p className="dato-linea">
          {t("Idoneidad, VAN, viabilidad, inversión y mano de obra son de un CPD", "Suitability, NPV, technical score, investment and workforce are for a")} <span className="tipo-nombre">{td(tipoInfo?.nombre)}</span>{t(".", " data centre.")} {t("La operación y el impacto se calculan para el CPD de referencia", "Operation and impact are calculated for the reference data centre")} ({td(prediccion.tipos?.find((x) => x.id === prediccion.tipoPorDefecto)?.nombre)}).
        </p>
      )}

      {d?.estado && (
        <p className={d.estado === "Viable" ? "dato-linea" : "aviso-verificacion"} role="status">
          <strong>{td(d.estado)}.</strong>
          {d.estado === "Pendiente de verificar" && (d.filtros_pendientes?.length
            ? ` ${t("Falta comprobar", "Still to check:")} ${d.filtros_pendientes.map((f) => td(f)).join(", ")}.`
            : ` ${t("Faltan comprobaciones territoriales para decidir la viabilidad.", "Territorial checks are still missing to decide viability.")}`)}
          {(d.estado === "No viable" || d.estado === "Viable con condiciones") && d.motivos[0] && ` ${td(d.motivos[0])}.`}
          {d.estado === "No viable" && d.van_eur != null && ` ${t("El VAN es una simulación del escenario de construcción.", "The NPV is a simulation of the construction scenario.")}`}
        </p>
      )}

      {d?.clase ? (
        <div className="clase" style={{ ["--c" as string]: COLOR_CLASE[d.clase] }}>
          <IconoClase clase={d.clase} tam={34} />
          <div>
            <strong>
              {d.clase === "no_rentable"
                ? nombreClaseDe(d.clase, d.estado, prediccion.origen === "legado" || demo)
                : t(`Idoneidad ${nombreClaseDe(d.clase).toLowerCase()}`, `${nombreClaseDe(d.clase).toLowerCase()} suitability`)}
            </strong>
            {demo && <span className="clase-nota">{t("Relativa · demostración", "Relative · demo")}</span>}
            {prediccion.tipo === "simulacion" && <span className="clase-nota">{t("Relativa entre provincias · simulación con datos reales", "Relative across provinces · simulation with real data")}</span>}
          </div>
        </div>
      ) : (
        <div className="clase clase-sin">
          <span className="muestra-rayado grande" aria-hidden="true" />
          <div>
            <strong>{t("Sin datos todavía", "No data yet")}</strong>
          </div>
          <p>
            {demo
              ? t(`La demostración no tiene ningún municipio de ${meta.nombre}. Con la predicción real (data/curated/predicciones_provincia.json) aparecerá aquí.`,
                `The demo has no municipality in ${meta.nombre}. With the real prediction (data/curated/predicciones_provincia.json) it will appear here.`)
              : t(`Los datos no incluyen ${meta.nombre}.`, `The data do not include ${meta.nombre}.`)}
          </p>
        </div>
      )}

      {d?.faltan && d.faltan.length > 0 && <p className="faltan">{t("Sin dato de", "No data on")} {d.faltan.map((f) => td(f)).join(", ")}: {t("esa parte no se ha evaluado.", "that part has not been assessed.")}</p>}

      {sitios.length > 1 && (
        <nav className="sitios" aria-label={t("Municipios analizados", "Municipalities analysed")}>
          {sitios.map((m) => {
            const c = prediccion.clasesMunicipio.get(m.codigo_ine) ?? null;
            return (
              <button key={m.codigo_ine} type="button" aria-pressed={m === elegido} onClick={() => p.onSitio(m.codigo_ine)}>
                <IconoClase clase={c} tam={13} /> {m.municipio}
              </button>
            );
          })}
        </nav>
      )}

      {d && (
        <>
          <dl className="heroes">
            <div>
              <dt>{conGlosario(t("VAN", "NPV"))}</dt>
              <dd>
                <Flap texto={d.van_eur == null ? "—" : num(d.van_eur / 1e6, Math.abs(d.van_eur) >= 1e8 ? 0 : 1)} etiqueta={millones(d.van_eur)} />
                {d.van_eur != null && <span className="hero-u">M€</span>}
              </dd>
            </div>
            <div>
              <dt>{conGlosario("ROI")}</dt>
              <dd>
                <Flap texto={d.roi == null ? "—" : num(d.roi * 100, 0)} retardo={80} etiqueta={pct(d.roi)} />
                {d.roi != null && <span className="hero-u">%</span>}
              </dd>
            </div>
            <div>
              <dt>{conGlosario(t("Recuperación", "Payback"))}</dt>
              <dd>
                {d.payback_anos == null ? (
                  <span className="hero-texto">{t("no se recupera", "does not pay back")}</span>
                ) : (
                  <>
                    <Flap texto={num(d.payback_anos, 1)} retardo={160} />
                    <span className="hero-u">{t("años", "years")}</span>
                  </>
                )}
              </dd>
            </div>
          </dl>
          {d.van_eur != null && notaVan && <p className="heroes-nota">{conGlosario(notaVan)}</p>}

          {prediccion.tipo === "simulacion" && <DesgloseClase d={d} tipo={tipoInfo} prediccion={prediccion} />}

          <section className="modelos-zona" aria-labelledby="titulo-modelos-zona">
            <header className="modelos-zona-cab">
              <h3 id="titulo-modelos-zona">{t("Modelos de", "Models for")} {elegido?.municipio ?? meta.nombre}</h3>
              <a className="enlace-modelos" href={p.enlaceModelos}>{t("Todas las evaluaciones", "All evaluations")}</a>
            </header>
            {p.estadoPrevisiones !== "disponible" && (
              <p className="dato-linea" role="status">
                {p.estadoPrevisiones === "cargando" ? t("Cargando previsiones…", "Loading forecasts…") : t("Previsiones de series no disponibles para esta versión.", "Series forecasts are not available for this version.")}
              </p>
            )}

            <ModeloZona {...modelos} titulo={t("Precio de la luz", "Electricity price")}
              alcance={t("Media real de 12 meses · peninsular", "Actual 12-month average · mainland")}
              cifra={precio?.media12m != null ? `${num(precio.media12m, 1)} €/MWh` : undefined}>
              <BloqueLuz {...p} d={d} municipio={demo ? elegido : undefined} />
            </ModeloZona>

            {(d.capex_eur != null || d.opex_eur_anual != null || d.cpd_existentes != null ||
              d.capacidad_acceso_disponible_mw != null || empresaProvincia) && (
              <ModeloZona {...modelos} titulo={t("Inversión, red y mercado", "Investment, grid and market")}
                alcance={d.capacidad_acceso_disponible_mw != null ? `${t("Red disponible", "Available grid")} · ${comunidad}` : `${t("Provincia de", "Province of")} ${meta.nombre}`}
                cifra={d.capacidad_acceso_disponible_mw != null ? `${num(d.capacidad_acceso_disponible_mw)} MW` : undefined}>
                <section className="bloque" aria-labelledby="b-inv">
                  <h3 id="b-inv">{t("Inversión, red y mercado", "Investment, grid and market")}</h3>
                  <dl className="pares">
                    {d.capex_eur != null && (
                      <div>
                        <dt>{conGlosario(t("Inversión (CAPEX)", "Investment (CAPEX)"))}</dt>
                        <dd>{millones(d.capex_eur)}</dd>
                      </div>
                    )}
                    {d.opex_eur_anual != null && (
                      <div>
                        <dt>{conGlosario(t("Coste anual (OPEX)", "Annual cost (OPEX)"))}</dt>
                        <dd>{millones(d.opex_eur_anual)}</dd>
                      </div>
                    )}
                    {d.precio_equilibrio_electricidad_eur_mwh != null && (
                      <div>
                        <dt>{conGlosario(t("Precio de equilibrio eléctrico", "Electricity break-even price"))}</dt>
                        <dd>
                          {num(d.precio_equilibrio_electricidad_eur_mwh, 1)} €/MWh
                          <span className="h-nota">{t("precio de compra con VAN = 0", "purchase price at NPV = 0")}</span>
                        </dd>
                      </div>
                    )}
                    {d.cpd_existentes != null && (
                      <div>
                        <dt>{conGlosario(t("CPD ya existentes", "Existing data centres"))}</dt>
                        <dd>{num(d.cpd_existentes)}</dd>
                      </div>
                    )}
                    {d.capacidad_demanda_otorgada_mw != null && (
                      <div>
                        <dt>{conGlosario(t("Red otorgada a nuevos grandes consumos (comunidad)", "Grid capacity granted to new large loads (region)"))}</dt>
                        <dd>
                          {num(d.capacidad_demanda_otorgada_mw)} MW
                          {redCcaa?.pctOtorgada != null && (
                            <span className="h-nota">
                              ≈ {num(redCcaa.pctOtorgada)}{pc()} {t("de su demanda actual si se usara", "of its current demand if used")}
                              {redCcaa.factor != null ? ` ${t("al", "at")} ${num(100 * redCcaa.factor)}${pc()}` : ""}
                            </span>
                          )}
                        </dd>
                      </div>
                    )}
                    {d.red_provincia_otorgada_mw != null && d.red_nivel === "provincia" && (
                      <div>
                        <dt>{conGlosario(t("Red de transporte en la provincia", "Transmission grid in the province"))}</dt>
                        <dd>
                          {num(d.red_provincia_otorgada_mw)} MW {t("otorgados", "granted")}
                          {d.red_provincia_max_libre_mw != null && <> · {t("nudo más libre", "freest node")}: {num(d.red_provincia_max_libre_mw)} MW</>}
                          <span className="h-nota">
                            {d.red_nudos != null ? `${num(d.red_nudos)} ${t("nudos de REE", "REE nodes")}` : t("nudos de REE", "REE nodes")} {t("asignados a la provincia con OpenStreetMap y los municipios del INE", "assigned to the province using OpenStreetMap and the INE municipalities")}
                          </span>
                        </dd>
                      </div>
                    )}
                    {d.capacidad_demanda_pendiente_mw != null && (
                      <div>
                        <dt>{conGlosario(t("Pedida y en trámite (comunidad)", "Requested and in process (region)"))}</dt>
                        <dd>{num(d.capacidad_demanda_pendiente_mw)} MW</dd>
                      </div>
                    )}
                    {d.capacidad_acceso_disponible_mw != null && (
                      <div>
                        <dt>{conGlosario(t("Aún disponible para demanda (comunidad)", "Still available for demand (region)"))}</dt>
                        <dd>{num(d.capacidad_acceso_disponible_mw)} MW</dd>
                      </div>
                    )}
                    {d.precio_suelo_urbano_eur_m2 != null && (
                      <div>
                        <dt>{conGlosario(t("Suelo urbano (mediana de 4 trimestres)", "Urban land (median of 4 quarters)"))}</dt>
                        <dd>{num(d.precio_suelo_urbano_eur_m2)} €/m²</dd>
                      </div>
                    )}
                    {d.latencia_hubs_rtt_ms != null && (
                      <div>
                        <dt>{conGlosario(t("Latencia a Madrid y Barcelona (la peor de las dos)", "Latency to Madrid and Barcelona (the worse of the two)"))}</dt>
                        <dd>{num(d.latencia_hubs_rtt_ms, 1)} ms</dd>
                      </div>
                    )}
                    {d.aceleracion_sismica_g != null && (
                      <div>
                        <dt>{conGlosario(t("Aceleración sísmica básica de la capital (NCSE-02)", "Basic seismic acceleration of the capital (NCSE-02)"))}</dt>
                        <dd>{d.aceleracion_sismica_g <= 0.04 ? `≤ ${num(0.04, 2)}` : num(d.aceleracion_sismica_g, 2)} g</dd>
                      </div>
                    )}
                    {d.cobertura_renovable_pct != null && (
                      <div>
                        <dt>{conGlosario(t("Renovable generada / demanda (comunidad, 12 meses previstos)", "Renewables generated / demand (region, 12 forecast months)"))}</dt>
                        <dd>{num(d.cobertura_renovable_pct, 0)}{pc()}</dd>
                      </div>
                    )}
                    {d.pue != null && (
                      <div>
                        <dt>{conGlosario(t("PUE estimado", "Estimated PUE"))}</dt>
                        <dd>{num(d.pue, 2)}</dd>
                      </div>
                    )}
                    {d.latencia_rtt_ms != null && (
                      <div>
                        <dt>{conGlosario(t("Latencia al IXP", "Latency to the IXP"))}</dt>
                        <dd>{d.latencia_rtt_ms < 1 ? t("menos de 1 ms", "under 1 ms") : `${num(d.latencia_rtt_ms, 1)} ms`}</dd>
                      </div>
                    )}
                  </dl>
                  {prediccion.tipo === "simulacion" && d.van_eur != null && (
                    <>
                      <CascadaVan d={d} tipo={tipoInfo} prediccion={prediccion} />
                      <dl className="pares">
                        <div><dt>{conGlosario("ROI")}</dt><dd className="texto-normal">{t("(Suma de los flujos de caja − inversión inicial) ÷ inversión inicial × 100.", "(Sum of the cash flows − initial investment) ÷ initial investment × 100.")}</dd></div>
                        <div><dt>{conGlosario(t("Recuperación", "Payback"))}</dt><dd className="texto-normal">{t("Años hasta que los flujos acumulados cubren la inversión inicial.", "Years until the accumulated cash flows cover the initial investment.")}</dd></div>
                      </dl>
                      {rango && <p className="dato-linea">{t("VAN simulado entre provincias clasificadas de", "Simulated NPV across classified provinces from")} {millones(rango.min)} {t("a", "to")} {millones(rango.max)}.</p>}
                    </>
                  )}
                  {socio && (socio.empleoObra != null || socio.empleoDirecto != null) && (
                    <p className="dato-linea">
                      {t("Empleo y economía (INE, tablas input-output):", "Jobs and economy (INE, input-output tables):")}
                      {socio.empleoObra != null && (
                        <>
                          {" "}
                          {t("obra", "construction")} <strong>{num(socio.empleoObra)} {t("empleos-año", "job-years")}</strong>
                          {socio.inversionEspanaMeur != null && <> ({num(socio.inversionEspanaMeur)} {t("M€ del CAPEX se quedan en España)", "M€ of the CAPEX stay in Spain)")}</>}
                        </>
                      )}
                      {socio.empleoDirecto != null && (
                        <>
                          {" "}
                          · {t("operación", "operation")} <strong>{num(socio.empleoDirecto)} {t("directos", "direct")}</strong>
                          {socio.empleoIndirecto != null && <> + {num(socio.empleoIndirecto)} {t("en proveedores al año", "at suppliers a year")}</>}
                        </>
                      )}
                      {socioProvincia?.pctPib != null && (
                        <>
                          {" "}
                          · {t("VAB del CPD =", "GVA of the data centre =")} <strong>{num(socioProvincia.pctPib, 2)}{pc()}</strong> {t("del PIB de la provincia", "of the province's GDP")}
                          {socio.anioPib != null && <> ({socio.anioPib})</>}
                        </>
                      )}
                      .
                    </p>
                  )}
                  {empresaProvincia?.por10000 != null && (
                    <p className="dato-linea">
                      {t("Atracción empresarial:", "Business attraction:")} <strong>{num(empresaProvincia.por10000, 1)} {t("sociedades nuevas", "new companies")}</strong> {t("por cada 10.000 habitantes en los últimos 12 meses", "per 10,000 inhabitants over the last 12 months")}
                      {empresaProvincia.cambioPct != null && (
                        <> ({empresaProvincia.cambioPct >= 0 ? "+" : ""}{num(empresaProvincia.cambioPct, 1)}{pc()} {t("frente a los 12 anteriores)", "compared with the previous 12)")}</>
                      )}
                      {p.previsiones?.empresas?.hasta ? ` (INE, ${t("datos hasta", "data up to")} ${mesLegible(p.previsiones.empresas.hasta)})` : ""}.
                    </p>
                  )}
                </section>
              </ModeloZona>
            )}

            {(d.demanda_ccaa_prevision_12m_mwh != null || d.demanda_ccaa_ultimos_12m_mwh != null) && (
              <ModeloZona {...modelos} titulo={t("Demanda eléctrica", "Electricity demand")} alcance={`${comunidad} · ${t("próximos 12 meses", "next 12 months")}`}
                cifra={d.demanda_ccaa_prevision_12m_mwh != null ? `${num(d.demanda_ccaa_prevision_12m_mwh / 1e3)} GWh` : undefined}
                evaluaciones={["Demanda por comunidad"]}>
                <BloqueDemanda d={d} previsiones={p.previsiones} />
              </ModeloZona>
            )}

            {(generacion || renovables) && (
              <ModeloZona {...modelos} titulo={t("Renovables", "Renewables")} alcance={`${comunidad} · ${t("generación prevista ÷ demanda prevista, 12 meses", "forecast generation ÷ forecast demand, 12 months")}`}
                cifra={d.cobertura_renovable_pct != null ? `${num(d.cobertura_renovable_pct, 0)}${pc()}` : undefined}
                evaluaciones={generacion ? ["Generación renovable"] : []}>
                <div className="bloque"><Renovables generacion={generacion} cuota={renovables} /></div>
              </ModeloZona>
            )}

            <ModeloZona {...modelos} titulo={t("Clima y agua", "Climate and water")}
              alcance={ambito ? `${t("Provincia y cuenca", "Province and river basin")} (${ambito}) · ${t("12 meses", "12 months")}` : t("Temperatura media prevista · 12 meses", "Forecast average temperature · 12 months")}
              cifra={temperatura?.mediaPrevista != null ? `${num(temperatura.mediaPrevista, 1)} °C` : undefined}
              aviso={operacion?.reservaMinimaPct != null ? `${num(operacion.reservaMinimaPct, 1)}${pc()} ${t("de reserva mínima prevista", "forecast minimum reserve")}` : undefined}
              evaluaciones={[...(temperatura ? ["Temperatura por provincia a 1 año"] : []), ...(reservas ? ["Reservas de agua a 1 año"] : [])]}>
              <BloqueClima d={d} tiempo={tiempo} vivo={p.tiempo} capital={meta.capital} reservas={reservas} ambito={ambito ?? null}
                temperatura={temperatura} />
              {operacion?.reservaMinimaPct != null && <p className="dato-linea">{t("Reserva mínima prevista de los embalses", "Forecast minimum reservoir level")} <strong>{num(operacion.reservaMinimaPct, 1)}{pc()}</strong>
                {operacion.mesReservaMinima ? ` ${t("en", "in")} ${mesLegible(operacion.mesReservaMinima)}` : ` ${t("en los próximos 12 meses", "in the next 12 months")}`}.</p>}
            </ModeloZona>

            {(operacion || impacto) && (
              <ModeloZona {...modelos} titulo={t("Operación e impacto", "Operation and impact")} alcance={`${t("CPD de referencia", "Reference data centre")} · ${comunidad}`}
                cifra={operacion?.consumoMwh != null ? `${num(operacion.consumoMwh / 1e3, 1)} ${t("GWh/año", "GWh/year")}` : undefined}
                evaluaciones={operacion ? ["Operación del CPD a 1 año"] : []}>
                <BloqueOperacion operacion={operacion} impacto={impacto} />
              </ModeloZona>
            )}

          </section>

          <BloqueManoObra d={d} tipo={tipoInfo} />
          <BloqueTerritorio d={d} />

          {(d.motivos.length > 0 || d.score != null || d.filtros_totales != null || d.filtros_evaluados != null ||
            d.cobertura_score_pct != null || (d.filtros_pendientes?.length ?? 0) > 0) && (
            <section className="bloque" aria-labelledby="b-motivos">
              <h3 id="b-motivos">{t("Verificación territorial y motivos", "Territorial verification and reasons")}</h3>
              {d.score != null && <Barra etiqueta={t("Viabilidad", "Technical score")} valor={d.score} max={100} texto={`${num(d.score, 0)}/100${d.estado ? ` · ${td(d.estado)}` : ""}`} />}
              {(d.filtros_totales != null || d.filtros_evaluados != null || d.cobertura_score_pct != null ||
                (d.filtros_pendientes?.length ?? 0) > 0) && (
                <dl className="pares">
                  {(d.filtros_totales != null || d.filtros_evaluados != null) && <div><dt>{conGlosario(t("Filtros evaluados", "Filters assessed"))}</dt><dd>
                    {d.filtros_evaluados ?? "—"}{d.filtros_totales != null ? ` ${t("de", "of")} ${d.filtros_totales}` : ""}
                    {d.cobertura_filtros_pct != null && <span className="h-nota">{num(d.cobertura_filtros_pct, 0)}{pc()} {t("de cobertura", "coverage")}</span>}
                  </dd></div>}
                  {d.cobertura_score_pct != null && <div><dt>{conGlosario(t("Peso de los bloques con datos", "Weight of the blocks with data"))}</dt><dd>{num(d.cobertura_score_pct, 1)}{pc()}</dd></div>}
                  {d.estado !== "Pendiente de verificar" && (d.filtros_pendientes?.length ?? 0) > 0 && <div>
                    <dt>{conGlosario(t("Filtros pendientes", "Pending filters"))}</dt><dd className="texto-normal">{d.filtros_pendientes?.map((f) => td(f)).join(", ")}</dd>
                  </div>}
                </dl>
              )}
              {d.motivos.length > 0 && (
              <ul className="motivos">
                {d.motivos.map((m) => (
                  <li key={m}>
                    <i aria-hidden="true" />
                    {td(m)}
                  </li>
                ))}
              </ul>
              )}
            </section>
          )}
        </>
      )}

      <p className="fuente">
        {demo ? (
          <>
            <strong>{t("Demostración:", "Demo:")}</strong> {t("indicadores sintéticos; clase relativa (tercios del VAN; en la última clase, no pasa un filtro eliminatorio o VAN ≤ 0).", "synthetic indicators; relative class (thirds of the NPV; the last class holds those that fail an exclusion filter or have NPV ≤ 0).")}
          </>
        ) : prediccion.tipo === "simulacion" ? (
          <>
            <strong>{t("Simulación", "Simulation")}</strong> {t("con el modelo del proyecto y datos reales de la provincia", "with the project's model and real data for the province")}
            {prediccion.actualizado ? `, ${t("actualizados el", "updated on")} ${diaHora(Date.parse(prediccion.actualizado))}` : ""}
            {prediccion.mesReferencia ? ` (${t("clima, agua y precio medio hasta", "climate, water and average price up to")} ${mesLegible(prediccion.mesReferencia)})` : ""}. {t("Clase relativa (tercios de la idoneidad entre las provincias viables con VAN positivo; «descartada» si no pasa un filtro eliminatorio o VAN ≤ 0; como mucho «baja» si no llegan la red o la mano de obra).",
              "Relative class (thirds of suitability among the viable provinces with a positive NPV; “discarded” if it fails an exclusion filter or has NPV ≤ 0; “low” at best if the grid or the workforce fall short).")}
            {prediccion.noEvaluado?.length ? ` ${t("A escala provincial no se evalúan:", "Not assessed at province level:")} ${prediccion.noEvaluado.map((x) => td(x)).join(", ")}.` : ""}
          </>
        ) : (
          <>{t("Predicción del modelo", "Model prediction")} (data/curated/predicciones_provincia.json){d?.generado_en ? `, ${t("generada el", "generated on")} ${diaHora(Date.parse(d.generado_en))}` : ""}.</>
        )}
      </p>
    </article>
  );
}

function BloqueLuz(p: Props & { d: ProvinciaPrediccion; municipio: Municipio | undefined }) {
  const { precios, demanda, mix, d, viabilidad, municipio, prediccion } = p;
  const pr = precios.datos;
  const demo = prediccion.tipo === "demo";
  const simulacion = prediccion.tipo === "simulacion";
  const vivos: ItemComparativa[] = [
    { etiqueta: t("Spot ahora", "Spot now"), valor: pr?.spotAhora?.v ?? null, vivo: true, momento: pr?.spotAhora?.t },
    { etiqueta: t("Media de hoy", "Today's average"), valor: pr?.spotMediaHoy ?? null, vivo: true, momento: precios.actualizado },
  ];
  const items: ItemComparativa[] = simulacion
    ? [
        { etiqueta: t("Media de 12 meses (usada en el cálculo)", "12-month average (used in the calculation)"), valor: d.precio_luz_usado_eur_mwh ?? null },
        { etiqueta: t("Media de mañana (OMIE)", "Tomorrow's average (OMIE)"), valor: d.precio_luz_previsto_eur_mwh },
        ...vivos,
      ]
    : [
        { etiqueta: demo ? t("Precio del modelo", "Model price") : t("Precio actual (modelo)", "Current price (model)"), valor: d.precio_luz_actual_eur_mwh },
        { etiqueta: t("Precio previsto", "Forecast price"), valor: d.precio_luz_previsto_eur_mwh },
        ...vivos,
      ];
  const referencia = simulacion ? (d.precio_luz_usado_eur_mwh ?? null) : d.precio_luz_actual_eur_mwh;
  const etiquetaReferencia = simulacion
    ? t("media de 12 meses usada en el cálculo", "12-month average used in the calculation")
    : demo ? t("precio del modelo", "model price") : t("precio actual del modelo", "current model price");
  const mediaHoy = pr?.spotMediaHoy ?? null;
  const recalculo = municipio && mediaHoy != null ? recalcularConPrecio(municipio, mediaHoy, viabilidad) : null;
  return (
    <section className="bloque" aria-labelledby="b-luz">
      <h3 id="b-luz">
        {t("Luz", "Electricity")} <span className="h-nota">€/MWh · {t("precio de mercado nacional (peninsular)", "national market price (mainland)")}</span>
      </h3>
      <Comparativa items={items} unidad="€/MWh" decimales={1} />
      {pr && <GraficoPrecio serie={pr.spot} referencia={referencia} etiquetaReferencia={etiquetaReferencia} ahora={Date.now()} />}
      {precios.error && !pr && (
        <p className="aviso-vivo">
          {t("Sin respuesta de Red Eléctrica.", "No response from Red Eléctrica.")} <button type="button" onClick={precios.reintentar}>{t("Reintentar", "Retry")}</button>
        </p>
      )}
      {recalculo && municipio && (
        <dl className="pares">
          <div>
            <dt>{t("VAN con la luz de hoy", "NPV at today's electricity price")} ({num(mediaHoy, 0)} €/MWh)</dt>
            <dd>{millones(recalculo.van_eur)}</dd>
          </div>
          <div>
            <dt>{t("VAN con", "NPV at")} {num(viabilidad.precios.precio_electricidad_eur_mwh)} €/MWh</dt>
            <dd>{millones(municipio.salidas.van_eur)}</dd>
          </div>
        </dl>
      )}
      {!demo && p.previsiones?.precio && <PrecioObservado precio={p.previsiones.precio} simulacion={simulacion} />}
      {simulacion && <CurvaVanPrecio d={d} prediccion={prediccion} />}
      {(demanda.datos?.ahora || mix.datos?.renovableAyer) && (
        <p className="linea-vivo">
          {demanda.datos?.ahora && <>{t("Demanda", "Demand")} {num(demanda.datos.ahora.v)} MW</>}
          {demanda.datos?.ahora && mix.datos?.renovableAyer && " · "}
          {mix.datos?.renovableAyer && <>{t("renovable ayer", "renewables yesterday")} {pct(mix.datos.renovableAyer.v)}</>}
          <Vivo momento={demanda.datos?.ahora?.t} fuente="Red Eléctrica" />
        </p>
      )}
    </section>
  );
}

/** Precio mensual de los últimos 3 años y los 12 meses seguidos más baratos y más caros. No hay previsión: ninguna supera a «seguirá como ahora». */
function PrecioObservado({ precio, simulacion }: { precio: PrecioReal; simulacion: boolean }) {
  const tramo = (x: PrecioReal["minimo12m"]) => (x?.desde && x.hasta ? `${mesLegible(x.desde)} ${t("a", "to")} ${mesLegible(x.hasta)}` : null);
  const filas = [
    { etiqueta: t("Últimos 12 meses", "Last 12 months"), valor: precio.media12m, nota: precio.media12mHasta ? `${t("hasta", "to")} ${mesLegible(precio.media12mHasta)}` : null },
    { etiqueta: t("Los 12 meses más baratos", "The 12 cheapest months"), valor: precio.minimo12m?.valor ?? null, nota: tramo(precio.minimo12m) },
    { etiqueta: t("Los 12 meses más caros", "The 12 dearest months"), valor: precio.maximo12m?.valor ?? null, nota: tramo(precio.maximo12m) },
  ].filter((f) => f.valor != null);
  return (
    <>
      <GraficoPrevision titulo={t("Precio de la luz: últimos 3 años, dato real", "Electricity price: last 3 years, actual data")} historia={precio.historia} unidad="€/MWh" />
      <dl className="pares">
        {filas.map((f) => (
          <div key={f.etiqueta}>
            <dt>{f.etiqueta}</dt>
            <dd>{num(f.valor, 1)} €/MWh{f.nota && <span className="h-nota">{f.nota}</span>}</dd>
          </div>
        ))}
      </dl>
      <p className="dato-linea">{t("A un año el precio no se puede prever: ningún modelo acierta más que una media reciente.", "The price cannot be forecast a year ahead: no model does better than a recent mean.")}
        {simulacion && ` ${t("El VAN usa la media real de los últimos 12 meses.", "The NPV uses the actual average of the last 12 months.")}`}</p>
    </>
  );
}

/** Generación renovable prevista de la comunidad (la que entra en la clase) y su cuota real sobre toda la generación. */
function Renovables({ generacion, cuota }: { generacion: (SeriePrevista & { nombre: string }) | undefined; cuota: RenovableReal | undefined }) {
  return (
    <>
      {generacion && (
        <GraficoPrevision
          titulo={t(`Generación renovable de ${generacion.nombre}: últimos 3 años y previsión a 1 año`, `Renewable generation in ${generacion.nombre}: last 3 years and 1-year forecast`)}
          historia={generacion.historia}
          prevision={generacion.prevision}
          unidad="GWh"
          escala={1000}
          nota={textoAcierto(generacion)}
          aviso={avisoAcierto(generacion)}
        />
      )}
      {cuota?.media12m != null && (
        <p className="dato-linea">
          {t("De todo lo que generó la comunidad en los últimos 12 meses, fue renovable el", "Renewable share of everything the region generated over the last 12 months:")} <strong>{num(cuota.media12m, 0)}{pc()}</strong>
          {cuota.hasta ? ` (${t("dato real hasta", "actual data to")} ${mesLegible(cuota.hasta)})` : ""}.
        </p>
      )}
    </>
  );
}

/** «acierto 95,6 %» con el peor de validación y test (100 − WAPE). */
function textoAcierto(s: SeriePrevista): string | undefined {
  const valores = [s.aciertoValidacion, s.aciertoTest].filter((v): v is number => v != null);
  return valores.length ? `${t("acierto", "accuracy")} ${num(Math.min(...valores), 1)}${pc()}` : undefined;
}

/** Aviso si el modelo no llega al mínimo de acierto exigido (85 %). */
function avisoAcierto(s: SeriePrevista): string | undefined {
  const valores = [s.aciertoValidacion, s.aciertoTest].filter((v): v is number => v != null);
  if (!valores.length || Math.min(...valores) >= ACIERTO_MINIMO) return undefined;
  // Con un decimal: 84,8 % redondeado a «85 %» parecería que llega al mínimo.
  return t(
    `Previsión orientativa: el modelo acierta un ${num(Math.min(...valores), 1)} %, por debajo del mínimo del ${ACIERTO_MINIMO} % exigido. No se usa en el cálculo del VAN.`,
    `Indicative forecast: the model is ${num(Math.min(...valores), 1)}% accurate, below the required minimum of ${ACIERTO_MINIMO}%. It is not used in the NPV calculation.`,
  );
}

/** Demanda eléctrica de la comunidad: último año con datos válidos y previsión de los 12 meses siguientes. */
function BloqueDemanda({ d, previsiones }: { d: ProvinciaPrediccion; previsiones: Previsiones | null }) {
  const ultimos = d.demanda_ccaa_ultimos_12m_mwh;
  const prevision = d.demanda_ccaa_prevision_12m_mwh;
  if (ultimos == null && prevision == null) return null;
  const gwh = (v: number | null | undefined) => (v == null ? "—" : `${num(v / 1e3)} GWh`);
  const modelo = previsiones?.demandaModelo;
  const serieDemanda = d.codigo_ccaa ? previsiones?.demanda.get(d.codigo_ccaa) : undefined;
  return (
    <section className="bloque" aria-labelledby="b-demanda">
      <h3 id="b-demanda">
        {t("Demanda eléctrica", "Electricity demand")} <span className="h-nota">{d.ccaa ?? t("comunidad autónoma", "region")} · {t("12 meses", "12 months")}</span>
      </h3>
      {serieDemanda && (
        <GraficoPrevision
          titulo={t(`Demanda de ${serieDemanda.nombre}: últimos 3 años y previsión a 1 año`, `Demand in ${serieDemanda.nombre}: last 3 years and 1-year forecast`)}
          historia={serieDemanda.historia}
          prevision={serieDemanda.prevision}
          unidad="GWh"
          escala={1000}
          nota={textoAcierto(serieDemanda)}
          aviso={avisoAcierto(serieDemanda)}
        />
      )}
      <dl className="pares">
        <div>
          <dt>{t("Último año", "Last year")}{d.demanda_ccaa_hasta ? ` (${t("hasta", "up to")} ${mesLegible(d.demanda_ccaa_hasta)})` : ""}</dt>
          <dd>{gwh(ultimos)}</dd>
        </div>
        <div>
          <dt>{conGlosario(t("Previsión de los 12 meses siguientes", "Forecast for the next 12 months"))}</dt>
          <dd>{gwh(prevision)}</dd>
        </div>
      </dl>
      {(d.demanda_ccaa_prevision_inferior_mwh != null || modelo) && (
        <p className="dato-linea">
          {d.demanda_ccaa_prevision_inferior_mwh != null && d.demanda_ccaa_prevision_superior_mwh != null && (
            <>
              {t("Rango probable:", "Likely range:")} {gwh(d.demanda_ccaa_prevision_inferior_mwh)} {t("a", "to")} {gwh(d.demanda_ccaa_prevision_superior_mwh)}.{" "}
            </>
          )}
          {modelo && (
            <>
              {t("Modelo:", "Model:")} {conGlosario(td(nombreModelo(modelo.modelo, previsiones?.nombresModelo)))}.
            </>
          )}
        </p>
      )}
    </section>
  );
}

function BloqueClima({
  d, tiempo, vivo, capital, reservas, ambito, temperatura,
}: {
  d: ProvinciaPrediccion;
  tiempo: TiempoActual | undefined;
  vivo: EnVivo<Record<string, TiempoActual>>;
  capital: string;
  reservas?: SeriePrevista;
  ambito: string | null;
  temperatura?: TemperaturaPrevista;
}) {
  const hayModelo =
    d.horas_free_cooling_anual != null || d.reserva_hidrica_pct != null || d.estres_hidrico != null || d.temp_media_anual_c != null;
  const notaTemperatura = temperatura?.errorTest != null
    ? `${t("Error absoluto medio de", "Mean absolute error of")} ${num(temperatura.errorTest, 1)} °C ${t("al mes", "a month")}`
    : undefined;
  return (
    <section className="bloque" aria-labelledby="b-clima">
      <h3 id="b-clima">{t("Clima y agua", "Climate and water")}</h3>
      {temperatura && (
        <GraficoPrevision
          titulo={t(`Temperatura media en ${temperatura.nombre}: últimos 3 años y previsión a 1 año`, `Average temperature in ${temperatura.nombre}: last 3 years and 1-year forecast`)}
          historia={temperatura.historia}
          prevision={temperatura.prevision}
          unidad="°C"
          decimales={1}
          nota={notaTemperatura || undefined}
        />
      )}
      {reservas && (
        <GraficoPrevision
          titulo={t(`Reserva de los embalses (${ambito}): últimos 3 años y previsión a 1 año`, `Reservoir level (${ambito}): last 3 years and 1-year forecast`)}
          historia={reservas.historia}
          prevision={reservas.prevision}
          unidad={t("% de la capacidad", "% of capacity")}
          nota={textoAcierto(reservas)}
          aviso={avisoAcierto(reservas)}
        />
      )}
      {hayModelo && (
        <div className="barras">
          {d.horas_free_cooling_anual != null && (
            <Barra etiqueta={t("Horas de free cooling al año", "Free cooling hours a year")} valor={d.horas_free_cooling_anual} max={8760} texto={`${num(d.horas_free_cooling_anual)} h`} nota={t("enfriar con aire exterior, sin compresores", "cooling with outside air, without compressors")} />
          )}
          {d.reserva_hidrica_pct != null && (
            <Barra etiqueta={t("Reserva hídrica", "Water reserve")} valor={d.reserva_hidrica_pct} max={100} texto={`${num(d.reserva_hidrica_pct)}${pc()}`} />
          )}
          {d.estres_hidrico != null && (
            <Barra etiqueta={t("Estrés hídrico", "Water stress")} valor={d.estres_hidrico} max={1} umbral={0.7} etiquetaUmbral={`${t("umbral alto", "high threshold")} ${num(0.7, 1)}`} texto={num(d.estres_hidrico, 2)} nota={`${t("0 = sin estrés · 1 = máximo · marca: umbral alto", "0 = no stress · 1 = maximum · mark: high threshold")} (${num(0.7, 1)})`} />
          )}
          {d.temp_media_anual_c != null && (
            <p className="dato-linea">
              {t("Temperatura media anual", "Average annual temperature")} <strong>{num(d.temp_media_anual_c, 1)} °C</strong> ({t("la que usa el PUE", "the one PUE uses")})
              {d.territorio?.tmax_diaria_max_c != null && (
                <> · {t("máxima diaria más alta", "highest daily maximum")} <strong>{num(d.territorio.tmax_diaria_max_c, 1)} °C</strong>
                  {d.territorio.fecha_tmax_max && ` (${d.territorio.fecha_tmax_max}; NASA POWER ${t("desde", "since")} ${d.territorio.tmax_desde?.slice(0, 4) ?? "—"}, ${t("celda de la capital", "cell of the provincial capital")})`}</>
              )}
              {temperatura?.mediaPrevista != null && (
                <>
                  {" "}
                  · {t("próximos 12 meses", "next 12 months")} <strong>{num(temperatura.mediaPrevista, 1)} °C</strong>
                  {temperatura.mediaInferior != null && temperatura.mediaSuperior != null
                    ? ` (${num(temperatura.mediaInferior, 1)}-${num(temperatura.mediaSuperior, 1)} °C)`
                    : ""}
                </>
              )}
            </p>
          )}
        </div>
      )}
      {tiempo ? (
        <p className="linea-vivo">
          {t("Ahora en", "Now in")} {capital}: <strong>{num(tiempo.temperatura_c, 1)} °C</strong> · {num(tiempo.humedad_pct)}{pc()} {t("humedad", "humidity")} · free cooling{" "}
          {tiempo.temperatura_c < UMBRAL_FREE_COOLING_C ? t("sí", "yes") : t("no", "no")}
          <Vivo momento={tiempo.hora} fuente="Open-Meteo" />
        </p>
      ) : (
        <p className="aviso-vivo">
          {vivo.cargando ? t("Cargando el tiempo actual…", "Loading the current weather…") : t("Sin respuesta de Open-Meteo.", "No response from Open-Meteo.")}
          {!vivo.cargando && (
            <>
              {" "}
              <button type="button" onClick={vivo.reintentar}>{t("Reintentar", "Retry")}</button>
            </>
          )}
        </p>
      )}
    </section>
  );
}

/** Consumo, emisiones y carga del CPD de referencia sobre los recursos de su comunidad. */
function BloqueOperacion({ operacion, impacto }: { operacion?: OperacionPrevista; impacto?: ImpactoLocal }) {
  return (
    <dl className="pares">
      {operacion?.pue != null && <div><dt>{conGlosario(t("PUE previsto (12 meses)", "Forecast PUE (12 months)"))}</dt><dd>{num(operacion.pue, 2)}</dd></div>}
      {operacion?.consumoMwh != null && <div><dt>{conGlosario(t("Consumo previsto (12 meses)", "Forecast consumption (12 months)"))}</dt><dd>{num(operacion.consumoMwh / 1e3, 1)} GWh</dd></div>}
      {operacion?.emisionesT != null && <div><dt>{conGlosario(t("Emisiones previstas con el mix de la comunidad", "Forecast emissions with the region's energy mix"))}</dt><dd>{num(operacion.emisionesT)} {t("t CO₂/año", "t CO₂/year")}</dd></div>}
      {impacto?.pctDemanda != null && <div><dt>{conGlosario(t("Consumo del CPD sobre la demanda eléctrica de la comunidad", "Data-centre consumption as a share of the region's electricity demand"))}</dt>
        <dd>{num(impacto.pctDemanda, 2)}{pc()}{impacto.habitantesElectricidad != null && <span className="h-nota">{t("Equivale al consumo de", "Equivalent to the consumption of")} {num(impacto.habitantesElectricidad)} {t("habitantes", "inhabitants")}</span>}</dd></div>}
      {impacto?.sinCapacidadLibre ? <div><dt>{conGlosario(t("Capacidad libre publicada de la red en la comunidad", "Published free grid capacity in the region"))}</dt><dd>0 MW</dd></div> : (
        impacto?.pctCapacidad != null && <div><dt>{conGlosario(t("Potencia del CPD sobre la capacidad libre de la red de la comunidad", "Data-centre power as a share of the region's free grid capacity"))}</dt>
          <dd>{num(impacto.pctCapacidad, 1)}{pc()}{impacto.capacidadLibreMw != null && <span className="h-nota">{num(impacto.capacidadLibreMw)} MW {t("libres en el dato publicado", "free in the published data")}</span>}</dd></div>
      )}
      {impacto?.pctAgua != null && <div><dt>{conGlosario(t("Consumo del CPD sobre el agua distribuida en la comunidad", "Data-centre consumption as a share of the water supplied in the region"))}</dt>
        <dd>{num(impacto.pctAgua, 2)}{pc()}{impacto.habitantesAgua != null && <span className="h-nota">{t("Equivale al consumo de", "Equivalent to the consumption of")} {num(impacto.habitantesAgua)} {t("habitantes", "inhabitants")}{impacto.anioAgua != null ? ` · INE ${impacto.anioAgua}` : ""}</span>}</dd></div>}
    </dl>
  );
}
