import { Fragment, useEffect, useMemo, useRef, useState } from "react";
import { tablasGuardadas, type ApiFuente, type DatosApis, type ObjetoBbdd } from "../data/datosApis";
import type { Prediccion } from "../data/prediccion";
import type { PuntoMes, Previsiones } from "../data/previsiones";
import { normalizar, num } from "../format";
import { idiomaActivo, t, td } from "../i18n";
import { tipoActivo } from "./FichasModelos";
import { ETIQUETA_USO, factoresDecision, familiaFuente, fuentesConPapel, pctPeso, RankingFuentes, type FuenteDatos } from "./Importancia";
import { Buscador } from "./Controles";
import { Comparativa, Flecha } from "./Piezas";
import { SelectorTipo } from "./TipoCpd";
import { conGlosario } from "./Glosario";

const ETIQUETA_CAPA: Record<string, string> = { bronze: "Bronze", silver: "Silver", gold: "Gold" };
// Getters: el texto se calcula al leerlo, así que sigue al idioma activo.
const DESCRIPCION_ESQUEMA: Record<string, string> = {
  get bronze() { return t("Ficheros descargados, tal cual (vistas)", "Downloaded files, as they came (views)"); },
  get silver() { return t("Tablas limpias por fuente (vistas)", "Clean tables per source (views)"); },
  get fuentes() { return t("Una tabla por fuente (capa Silver)", "One table per source (Silver layer)"); },
  get modelo() { return t("Tablas para entrenar y predecir", "Tables for training and predicting"); },
  get dw() { return t("Modelo en estrella: dimensiones y hechos", "Star schema: dimensions and facts"); },
  get gold() { return t("Panel, salidas de los modelos y tablas de este panel", "Province panel, model outputs and tables for this page"); },
  get meta() { return t("Trazabilidad de la carga y de la publicación", "Traceability of loading and publication"); },
};
const DIAS_AL_DIA = 31;

/** «2026-11-18T17:43:48» → «18/11/2026 17:43». */
export function fecha(iso: string | null | undefined, conHora = true): string {
  if (!iso) return "—";
  const m = iso.match(/^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2}))?/);
  if (!m) return iso;
  return `${m[3]}/${m[2]}/${m[1]}${conHora && m[4] ? ` ${m[4]}:${m[5]}` : ""}`;
}

function Indicador({ etiqueta, valor, unidad }: { etiqueta: string; valor: string; unidad?: string }) {
  return (
    <div className="datos-kpi">
      <span>{etiqueta}</span>
      <strong>{valor}{unidad && <small> {unidad}</small>}</strong>
    </div>
  );
}

/** Descargas por día: columnas finas con el valor en el título (tooltip) y en el texto alternativo. */
function ColumnasDias({ dias }: { dias: { dia: string; descargas: number }[] }) {
  if (!dias.length) return null;
  const max = Math.max(...dias.map((d) => d.descargas), 1);
  const ancho = 100 / dias.length;
  return (
    <figure className="datos-columnas">
      <svg viewBox="0 0 100 40" preserveAspectRatio="none" role="img"
        aria-label={dias.map((d) => `${fecha(d.dia, false)}: ${num(d.descargas)} ${t("descargas", "downloads")}`).join("; ")}>
        {dias.map((d, i) => {
          const alto = Math.max(0.6, (d.descargas / max) * 38);
          return (
            <rect key={d.dia} x={i * ancho + ancho * 0.15} y={40 - alto} width={ancho * 0.7} height={alto} rx={0.6}>
              <title>{`${fecha(d.dia, false)}: ${num(d.descargas)} ${t("descargas", "downloads")}`}</title>
            </rect>
          );
        })}
      </svg>
      <figcaption>
        <span>{fecha(dias[0]!.dia, false)}</span>
        <span>{t("máx.", "max.")} {num(max)} {t("descargas en un día", "downloads in one day")}</span>
        <span>{fecha(dias[dias.length - 1]!.dia, false)}</span>
      </figcaption>
    </figure>
  );
}

interface SerieFuente { titulo: string; unidad: string; decimales: number; puntos: PuntoMes[] }

/** Lo que trae la fuente, dibujado: los últimos 3 años de una serie real publicada (azul) con su mínimo y su máximo. */
function MiniSerie({ serie }: { serie: SerieFuente }) {
  const puntos = serie.puntos.slice(-36);
  if (puntos.length < 2) return null;
  const valores = puntos.map((p) => p.valor);
  const min = Math.min(...valores), max = Math.max(...valores);
  const W = 300, H = 74, T = 8, B = 8;
  const x = (i: number) => (i / (puntos.length - 1)) * W;
  const y = (v: number) => T + ((max - v) / (max - min || 1)) * (H - T - B);
  const fmt = (v: number) => `${num(v, serie.decimales)} ${serie.unidad}`;
  const ultimo = puntos[puntos.length - 1]!;
  return (
    <figure className="mini-serie">
      <figcaption>{serie.titulo}</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" role="img"
        aria-label={`${serie.titulo}: ${t("de", "from")} ${puntos[0]!.mes} ${t("a", "to")} ${ultimo.mes}, ${t("entre", "between")} ${fmt(min)} ${t("y", "and")} ${fmt(max)}; ${t("último", "latest")} ${fmt(ultimo.valor)}`}>
        <polyline points={puntos.map((p, i) => `${x(i)},${y(p.valor)}`).join(" ")} />
        {puntos.map((p, i) => (
          <rect key={p.mes} x={x(i) - W / puntos.length / 2} y={0} width={W / puntos.length} height={H} className="mini-serie-hueco">
            <title>{`${p.mes}: ${fmt(p.valor)}`}</title>
          </rect>
        ))}
      </svg>
      <p className="mini-serie-pie">
        <span>{puntos[0]!.mes}</span>
        <span>{t("mín.", "min.")} {fmt(min)} · {t("máx.", "max.")} {fmt(max)}</span>
        <span>{ultimo.mes}: <strong>{fmt(ultimo.valor)}</strong></span>
      </p>
    </figure>
  );
}

/** Serie real publicada que ilustra la fuente (solo las que tienen una en previsiones.json). */
function serieDeFuente(api: ApiFuente, previsiones: Previsiones | null | undefined, codigo: string, ambito: string | null): SerieFuente | null {
  if (!previsiones) return null;
  if (/^Red El[eé]ctrica \(REData/i.test(api.fuente) && previsiones.precio)
    return { titulo: t("Precio de la luz en España, mes a mes", "Electricity price in Spain, month by month"), unidad: "€/MWh", decimales: 0, puntos: previsiones.precio.historia };
  const temp = previsiones.temperatura.get(codigo);
  if (/^NASA POWER/i.test(api.fuente) && temp)
    return { titulo: `${t("Temperatura media en", "Mean temperature in")} ${temp.nombre}`, unidad: "°C", decimales: 1, puntos: temp.historia };
  const res = ambito ? previsiones.reservas.get(ambito) : undefined;
  if (/^MITECO embalses/i.test(api.fuente) && res)
    return { titulo: `${t("Reserva de los embalses", "Reservoir storage")} (${ambito})`, unidad: "%", decimales: 0, puntos: res.historia };
  return null;
}

function FichaApi({ api, papel, serie, dias }: {
  api: ApiFuente; papel: FuenteDatos | undefined; serie: SerieFuente | null; dias: { dia: string; descargas: number }[];
}) {
  return (
    <details className="modelo-fila">
      <summary className="modelo-columnas">
        <span className="modelo-nombre">
          {td(api.fuente)}
          <small>{api.dominio ?? t("sin dominio", "no domain")} · {td(api.naturaleza) || t("sin clasificar", "unclassified")}</small>
        </span>
        <span className="modelo-cifra">{num(api.descargas)}</span>
        <span className="modelo-cifra">{num(api.megabytes, 1)}</span>
      </summary>
      <div className="modelo-detalle fuente-detalle">
        <div className="fuente-visual">
          <div className="fuente-aporta">
            <h4 className="datos-h4">{`${t("Qué aporta", "What")} ${papel?.fuente ?? t("esta fuente", "this source")}${t("", " contributes")}`}</h4>
            {papel && papel.indicadores.length > 0 && (
              <ul className="importa-ind">
                {papel.indicadores.map((ind) => (
                  <li key={ind.columna}><span>{conGlosario(td(ind.nombre))}</span><strong>{pctPeso(ind.peso)}</strong></li>
                ))}
              </ul>
            )}
            {papel && papel.modelos.length > 0 && (
              <ul className="fuente-modelos">
                {papel.modelos.map((m) => <li key={m.nombre}><span>{td(m.nombre)}</span> <small>{ETIQUETA_USO[m.uso]}</small></li>)}
              </ul>
            )}
            {(!papel || (!papel.indicadores.length && !papel.modelos.length)) && <p className="dato-linea">{t("No entra en la clase ni en los modelos.", "It does not feed the class or the models.")}</p>}
          </div>
          {serie ? <MiniSerie serie={serie} /> : dias.length >= 5 ? (
            <div>
              <h4 className="datos-h4">{t("Descargas por día", "Downloads per day")}</h4>
              <ColumnasDias dias={dias} />
            </div>
          ) : (
            <div>
              <h4 className="datos-h4">{t("Descargas", "Downloads")}</h4>
              <p className="fuente-descargas">
                <strong>{num(api.descargas)}</strong> {api.descargas === 1 ? t("descarga", "download") : t("descargas", "downloads")}
                {api.primera_descarga && <> {t("entre el", "between")} {fecha(api.primera_descarga, false)} {t("y el", "and")} {fecha(api.ultima_descarga, false)}</>}
                {" · "}{num(api.ficheros)} {api.ficheros === 1 ? t("fichero", "file") : t("ficheros", "files")} {t("guardados", "saved")}
              </p>
            </div>
          )}
        </div>
        <dl className="modelo-operaciones">
          <div><dt>{t("Origen", "Origin")}</dt><dd>{api.dominio ?? "—"}</dd></div>
          {api.url_ejemplo && (
            <div>
              <dt>Endpoint</dt>
              <dd><a href={api.url_ejemplo} target="_blank" rel="noopener noreferrer">{api.url_ejemplo}</a></dd>
            </div>
          )}
          <div><dt>{t("Acceso", "Access")}</dt><dd>{td(api.acceso) || "—"}</dd></div>
          <div><dt>{t("Código", "Code")}</dt><dd>{td(api.modulo)}</dd></div>
          <div><dt>{t("Ficheros", "Files")}</dt><dd>{num(api.ficheros)} {t("en", "in")} data/raw</dd></div>
          <div><dt>{t("Descargas", "Downloads")}</dt><dd>{fecha(api.primera_descarga)} → {fecha(api.ultima_descarga)}</dd></div>
        </dl>
        <p><strong>{t("Caché y optimización.", "Cache and optimisation.")}</strong> {td(api.estrategia_cache) || t("Sin ficha en el catálogo (cpd.capas.CATALOGO_APIS).", "No entry in the catalogue (cpd.capas.CATALOGO_APIS).")}</p>
      </div>
    </details>
  );
}

function Esquema({ nombre, objetos }: { nombre: string; objetos: ObjetoBbdd[] }) {
  const filas = objetos.reduce((s, o) => s + o.filas, 0);
  return (
    <details className="modelo-fila">
      <summary className="modelo-columnas">
        <span className="modelo-nombre">
          {nombre}
          <small>{DESCRIPCION_ESQUEMA[nombre] ?? t("Esquema del almacén", "Warehouse schema")}</small>
        </span>
        <span className="modelo-cifra">{num(objetos.length)}</span>
        <span className="modelo-cifra">{num(filas)}</span>
      </summary>
      <div className="modelo-detalle">
        <table className="datos-tabla">
          <caption className="sr-only">{t("Tablas del esquema", "Tables in schema")} {nombre}</caption>
          <thead><tr><th scope="col">{t("Tabla", "Table")}</th><th scope="col">{t("Tipo", "Type")}</th><th scope="col">{t("Filas", "Rows")}</th><th scope="col">{t("Columnas", "Columns")}</th></tr></thead>
          <tbody>
            {objetos.map((o) => (
              <tr key={o.tabla}><th scope="row">{o.tabla}</th><td>{o.tipo === "vista" ? t("vista", "view") : o.tipo === "tabla" ? t("tabla", "table") : o.tipo}</td><td>{num(o.filas)}</td><td>{num(o.columnas)}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}

export function CatalogoDatos({ datos, cargando, zona, volver, prediccion, previsiones, codigo, onTipo }: {
  datos: DatosApis | null; cargando: boolean; zona?: string; volver: string;
  prediccion?: Prediccion; previsiones?: Previsiones | null; codigo?: string | null; onTipo?: (tipo: string) => void;
}) {
  const titulo = useRef<HTMLHeadingElement>(null);
  const [busqueda, setBusqueda] = useState("");
  useEffect(() => { titulo.current?.focus({ preventScroll: true }); }, []);

  // El idioma entra en las dependencias de lo memorizado que lleva texto.
  const idioma = idiomaActivo();
  const consulta = normalizar(busqueda.trim());
  // Se busca en el nombre original (español) y en el traducido, para que valga en los dos idiomas.
  const apis = useMemo(() => (datos?.apis ?? []).filter((a) =>
    normalizar(`${a.fuente} ${td(a.fuente)} ${a.dominio ?? ""} ${a.modulo}`).includes(consulta)), [datos, consulta, idioma]);
  const dias = useMemo(() => {
    const porDia = new Map<string, number>();
    for (const d of datos?.descargas_dia ?? []) porDia.set(d.dia, (porDia.get(d.dia) ?? 0) + d.descargas);
    return [...porDia].sort(([a], [b]) => a.localeCompare(b)).map(([dia, descargas]) => ({ dia, descargas }));
  }, [datos]);
  const tipo = tipoActivo(prediccion);
  const fuentes = useMemo(() => (prediccion && tipo && datos
    ? fuentesConPapel(datos.apis.map((a) => a.fuente), factoresDecision(prediccion, tipo), previsiones?.fichas ?? []) : []),
  [prediccion, tipo, datos, previsiones, idioma]);
  const papelDe = (api: ApiFuente) => fuentes.find((f) => f.fuente === familiaFuente(api.fuente));
  const codigoEjemplo = codigo ?? "28";
  const ambito = prediccion?.provincias.get(codigoEjemplo)?.ambito_hidrografico ?? null;
  // Agrupadas por organismo: primero el que más pesa en la clase; dentro, la API con más descargas.
  const apisOrdenadas = [...apis].sort((a, b) => (papelDe(b)?.peso ?? 0) - (papelDe(a)?.peso ?? 0)
    || familiaFuente(a.fuente).localeCompare(familiaFuente(b.fuente), "es") || b.descargas - a.descargas);
  const diasDe = (api: ApiFuente) => (datos?.descargas_dia ?? []).filter((d) => d.fuente === api.fuente)
    .sort((a, b) => a.dia.localeCompare(b.dia)).map((d) => ({ dia: d.dia, descargas: d.descargas }));
  const esquemas = useMemo(() => {
    const grupos = new Map<string, ObjetoBbdd[]>();
    for (const o of datos?.bbdd.objetos ?? []) grupos.set(o.esquema, [...(grupos.get(o.esquema) ?? []), o]);
    return [...grupos];
  }, [datos]);

  const volverA = <a className="volver" href={volver}><Flecha /> {zona ? `${t("Ficha de", "Profile of")} ${zona}` : t("Mapa de provincias", "Map of provinces")}</a>;
  if (!datos) {
    return (
      <section className="modelos" aria-labelledby="titulo-datos">
        {volverA}
        <header className="ficha-cab">
          <h2 id="titulo-datos" tabIndex={-1} ref={titulo}>{t("Datos, APIs y base de datos", "Data, APIs and database")}</h2>
        </header>
        {cargando ? <p role="status">{t("Cargando datos…", "Loading data…")}</p> : (
          <p role="status">
            {t("No hay panel de datos en esta versión. Genéralo con", "There is no data panel in this version. Generate it with")} <code>python -m cpd.almacen</code> {t("o publica una versión nueva con", "or publish a new version with")} <code>python -m cpd.publicar</code>.
          </p>
        )}
      </section>
    );
  }

  const k = datos.kpis;
  const totalCapas = datos.capas.reduce((s, c) => s + c.megabytes, 0) || 1;
  const pq = datos.formatos.find((f) => f.formato === "Parquet" && f.motor === "DuckDB");
  const csv = datos.formatos.find((f) => f.formato === "CSV" && f.motor === "DuckDB");
  const tam = Object.fromEntries(datos.formatos.map((f) => [f.formato, f.megabytes])) as Record<string, number>;
  const alDia = datos.watermarks.filter((w) => w.dias_desde != null && w.dias_desde <= DIAS_AL_DIA).length;

  const guardadas = tablasGuardadas(datos.bbdd.objetos);
  const filasBbdd = guardadas.reduce((s, o) => s + o.filas, 0);
  const ordenFrescura = [...datos.watermarks].sort((a, b) => (a.dias_desde ?? 0) - (b.dias_desde ?? 0));

  return (
    <section className="modelos datos pagina-contenido" aria-labelledby="titulo-datos">
      <header className="pagina-cab">
        {volverA}
        <div className="pagina-titulo">
          <h2 id="titulo-datos" tabIndex={-1} ref={titulo}>{t("Datos, APIs y base de datos", "Data, APIs and database")}</h2>
          <p className="sub">{t("Qué datos deciden más, de dónde salen y cómo se guardan. Almacén construido el", "Which data matters most, where it comes from and how it is stored. Warehouse built on")} {fecha(k.construido_en)}.</p>
        </div>
        {prediccion?.tipos && onTipo && (
          <SelectorTipo tipos={prediccion.tipos} activo={prediccion.tipoActivo} onTipo={onTipo} compacto />
        )}
      </header>

      {fuentes.length > 0 && tipo && (
        <section className="seccion seccion-clave" aria-labelledby="datos-pesan">
          <h3 id="datos-pesan" className="seccion-titulo">{t("Qué datos pesan más en la clase", "Which data weighs most in the class")} <span className="h-nota">{t("CPD", "Data centre")} {tipo.nombre}</span></h3>
          <RankingFuentes fuentes={fuentes} />
          <p className="dato-linea">
            {t(
              "Peso: parte de la idoneidad que sale de cada fuente (suma de sus indicadores). Las demás alimentan previsiones, filtros o el contexto de la ficha. Cambia el tipo de CPD arriba y cambia el reparto.",
              "Weight: the share of suitability that comes from each source (the sum of its indicators). The others feed forecasts, filters or the context of the profile. Change the data centre type above and the split changes.",
            )}
          </p>
        </section>
      )}
      <div className="datos-kpis">
        <Indicador etiqueta={t("Fuentes", "Sources")} valor={num(k.fuentes)} />
        <Indicador etiqueta={t("Descargas", "Downloads")} valor={num(k.descargas)} />
        <Indicador etiqueta={t("Tablas", "Tables")} valor={num(k.tablas)} />
        <Indicador etiqueta={t("Filas", "Rows")} valor={num(k.filas)} />
        <Indicador etiqueta={t("Datos originales", "Original data")} valor={num(k.megabytes_bronze)} unidad="MB" />
        <Indicador etiqueta={t("Base de datos", "Database")} valor={num(datos.bbdd.megabytes, 1)} unidad="MB" />
      </div>

      <section className="seccion" aria-labelledby="datos-fuentes">
        <div className="seccion-cab">
          <h3 id="datos-fuentes" className="seccion-titulo">{t("Cada fuente, por dentro", "Each source, inside")} <span className="h-nota">{t("qué aporta, qué trae y cómo se descarga", "what it contributes, what it brings and how it is downloaded")}</span></h3>
          <Buscador className="modelos-buscador" texto={t("Buscar fuente o dominio", "Search source or domain")}
            etiqueta={t("Buscar fuente", "Search source")} valor={busqueda} onCambio={setBusqueda} />
        </div>
        <div>
          <div className="modelo-columnas modelo-cabecera" aria-hidden="true">
            <span>{t("Fuente", "Source")}</span><span>{t("Descargas", "Downloads")}</span><span>MB</span>
          </div>
          {apisOrdenadas.length ? apisOrdenadas.map((a, i) => {
            const familia = familiaFuente(a.fuente);
            const papel = papelDe(a);
            const nuevaFamilia = i === 0 || familiaFuente(apisOrdenadas[i - 1]!.fuente) !== familia;
            return (
              <Fragment key={a.fuente}>
                {nuevaFamilia && (
                  <p className="fuente-grupo">
                    <span>{familia}</span>
                    {papel && papel.peso > 0 ? <strong>{pctPeso(papel.peso)} <small>{t("de la clase", "of the class")}</small></strong> : <small>{t("sin peso directo", "no direct weight")}</small>}
                  </p>
                )}
                <FichaApi api={a} papel={papel} serie={serieDeFuente(a, previsiones, codigoEjemplo, ambito)} dias={diasDe(a)} />
              </Fragment>
            );
          })
            : <p role="status">{t("Ninguna fuente coincide con", "No source matches")} «{busqueda}».</p>}
        </div>
      </section>
      <section className="seccion" aria-labelledby="datos-capas">
        <h3 id="datos-capas" className="seccion-titulo">{t("Cómo viajan los datos", "How the data travels")} <span className="h-nota">{t("de la API al mapa", "from the API to the map")}</span></h3>
        <ol className="flujo flujo-datos">
          <li>
            <span className="flujo-titulo">{t("APIs y descargas", "APIs and downloads")}</span>
            <strong className="flujo-cifra">{num(datos.apis.length)}</strong>
            <span className="flujo-unidad">{t("fuentes", "sources")} · {num(k.descargas)} {t("descargas", "downloads")}</span>
            <span className="flujo-texto">{t("Reintentos, caché y peticiones en paralelo", "Retries, caching and parallel requests")}</span>
          </li>
          {datos.capas.map((c) => (
            <li key={c.capa}>
              <span className="flujo-titulo"><span className={`muestra capa-${c.capa}`} aria-hidden="true" /> {conGlosario(ETIQUETA_CAPA[c.capa] ?? c.capa)}</span>
              <strong className="flujo-cifra">{num(c.megabytes, c.megabytes < 10 ? 1 : 0)}<small> MB</small></strong>
              <span className="flujo-unidad">{num(c.ficheros)} {t("ficheros", "files")} · {c.formatos}</span>
              <span className="mini-pila" aria-hidden="true">
                <span className={`capa-${c.capa}`} style={{ flexGrow: Math.max(c.megabytes / totalCapas, 0.02) }} />
                <span className="mini-resto" style={{ flexGrow: Math.max(1 - c.megabytes / totalCapas, 0) }} />
              </span>
              <span className="flujo-texto">{conGlosario(td(c.que_es))}</span>
            </li>
          ))}
          <li>
            <span className="flujo-titulo">{t("Almacén", "Warehouse")} {conGlosario(datos.bbdd.motor.split(" ")[0] ?? "")}</span>
            <strong className="flujo-cifra">{num(guardadas.length)}</strong>
            <span className="flujo-unidad">{t("tablas", "tables")} · {num(filasBbdd)} {t("filas", "rows")}</span>
            <span className="flujo-texto">{conGlosario(t("Modelo en estrella para entrenar y publicar", "Star schema for training and publishing"))}</span>
          </li>
        </ol>
      </section>

      <div className="rejilla-2 rejilla-arriba">
        <section className="seccion" aria-labelledby="datos-frescura">
          <h3 id="datos-frescura" className="seccion-titulo">
            {t("Frescura de los datos", "Data freshness")} <span className="h-nota">{num(alDia)} {t("de", "of")} {num(datos.watermarks.length)} {t("tablas con dato del último mes", "tables with data from the last month")}</span>
          </h3>
          <Frescura filas={ordenFrescura} />
          <p className="dato-linea">{t("Días desde el último dato", "Days since the latest data")} ({conGlosario("watermark")}). {t("Población, renta y PIB son anuales.", "Population, income and GDP are annual.")}</p>
        </section>
        <section className="seccion" aria-labelledby="datos-bbdd">
          <h3 id="datos-bbdd" className="seccion-titulo">{t("Base de datos", "Database")} <span className="h-nota">{datos.bbdd.motor} · {datos.bbdd.fichero}</span></h3>
          <Comparativa items={esquemas.map(([nombre, objetos]) => ({ etiqueta: nombre, valor: tablasGuardadas(objetos).reduce((s, o) => s + o.filas, 0) })).filter((e) => e.valor > 0)}
            unidad={t("filas", "rows")} />
          <div>
            <div className="modelo-columnas modelo-cabecera" aria-hidden="true">
              <span>{t("Esquema", "Schema")}</span><span>{t("Tablas", "Tables")}</span><span>{t("Filas", "Rows")}</span>
            </div>
            {esquemas.map(([nombre, objetos]) => <Esquema key={nombre} nombre={nombre} objetos={objetos} />)}
          </div>
        </section>
      </div>

      <div className="rejilla-2 rejilla-arriba">
        <section className="seccion" aria-labelledby="datos-apis">
          <h3 id="datos-apis" className="seccion-titulo">{t("Descargas por fuente", "Downloads per source")} <span className="h-nota">{num(datos.apis.length)} {t("fuentes y APIs", "sources and APIs")}</span></h3>
          <Comparativa items={datos.apis.map((a) => ({ etiqueta: td(a.fuente), valor: a.descargas }))} unidad={t("desc.", "dl.")} />
        </section>
        <section className="seccion" aria-labelledby="datos-volumen">
          <h3 id="datos-volumen" className="seccion-titulo">{t("Volumen descargado", "Volume downloaded")}</h3>
          <Comparativa items={[...datos.apis].filter((a) => a.megabytes > 0).sort((a, b) => b.megabytes - a.megabytes)
            .map((a) => ({ etiqueta: td(a.fuente), valor: a.megabytes }))} unidad="MB" decimales={1} />
        </section>
      </div>

      <section className="seccion" aria-labelledby="datos-dias">
        <h3 id="datos-dias" className="seccion-titulo">{t("Descargas por día", "Downloads per day")}</h3>
        <ColumnasDias dias={dias} />
      </section>

      <div className="rejilla-2 rejilla-arriba">
        {pq && csv && (
          <section className="seccion" aria-labelledby="datos-formatos">
            <h3 id="datos-formatos" className="seccion-titulo">{t("CSV frente a Parquet", "CSV versus Parquet")} <span className="h-nota">{pq.tabla}, {t("media de", "mean of")} {pq.columna}</span></h3>
            <div className="veces">
              <p><strong>{num((tam.CSV ?? 0) / (tam.Parquet || 1), 1)}×</strong> <span>{t("menos espacio con Parquet", "less space with Parquet")}</span></p>
              <p><strong>{num(csv.segundos / (pq.segundos || 1), 0)}×</strong> <span>{t("más rápida la consulta en DuckDB", "faster query in DuckDB")}</span></p>
            </div>
            <h4 className="datos-h4">{t("Tamaño del fichero", "File size")}</h4>
            <Comparativa items={[{ etiqueta: "CSV", valor: tam.CSV ?? null }, { etiqueta: "Parquet", valor: tam.Parquet ?? null }]}
              unidad="MB" decimales={2} />
            <h4 className="datos-h4">{t("Tiempo de la consulta (menos es mejor)", "Query time (lower is better)")}</h4>
            <Comparativa items={datos.formatos.map((f) => ({ etiqueta: `${f.formato} · ${f.motor}`, valor: f.segundos * 1000 }))}
              unidad="ms" decimales={1} />
            <p className="dato-linea">{conGlosario(t("Parquet guarda por columnas y comprimido: DuckDB solo lee la columna que necesita.", "Parquet stores data by column and compressed: DuckDB only reads the column it needs."))}</p>
          </section>
        )}
        <section className="seccion" aria-labelledby="datos-bronze">
          <h3 id="datos-bronze" className="seccion-titulo">{t("Datos originales por carpeta", "Original data by folder")} <span className="h-nota">{t("capa Bronze, data/raw", "Bronze layer, data/raw")}</span></h3>
          <Comparativa items={datos.bronze.filter((b) => b.megabytes > 0).map((b) => ({ etiqueta: td(b.carpeta), valor: b.megabytes }))}
            unidad="MB" decimales={1} />
        </section>
      </div>

    </section>
  );
}

/** Días desde el último dato de cada tabla, en escala logarítmica, con la franja del último mes. */
function Frescura({ filas }: { filas: DatosApis["watermarks"] }) {
  const conDias = filas.filter((w) => w.dias_desde != null);
  if (!conDias.length) return null;
  const maximo = Math.max(...conDias.map((w) => w.dias_desde!), DIAS_AL_DIA);
  const escala = (d: number) => (Math.log10(Math.max(d, 0) + 1) / Math.log10(maximo + 1)) * 100;
  const marcas = [0, 7, 31, 90, 365, 730].filter((d) => d <= maximo);
  return (
    <div className="frescura">
      <div className="frescura-fila frescura-cab" aria-hidden="true">
        <span />
        <span className="frescura-eje">{marcas.map((d) => <span key={d} style={{ left: `${escala(d)}%` }}>{d === 0 ? t("hoy", "today") : d >= 365 ? `${num(d / 365)} ${t("a", "y")}` : `${d} d`}</span>)}</span>
        <span />
      </div>
      <ul>
        {conDias.map((w) => (
          <li key={w.tabla} className={`frescura-fila${w.dias_desde! <= DIAS_AL_DIA ? " al-dia" : ""}`}>
            <span className="frescura-et">{w.tabla}</span>
            <span className="frescura-pista" aria-hidden="true">
              <i className="frescura-mes" style={{ width: `${escala(DIAS_AL_DIA)}%` }} />
              <i className="frescura-punto" style={{ left: `${escala(w.dias_desde!)}%` }} />
            </span>
            <span className="frescura-v">{num(w.dias_desde)} d<span className="sr-only"> {t("desde el", "since")} {fecha(w.watermark, false)}</span></span>
          </li>
        ))}
      </ul>
    </div>
  );
}
