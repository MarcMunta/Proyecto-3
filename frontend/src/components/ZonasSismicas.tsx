/**
 * Zonas de unos 25 km con algún terremoto en 12 meses: mapa del examen (lo que dijo el modelo y lo que pasó) y de los
 * próximos 12 meses. Un solo tono, de apagado a claro: más claro, más probable.
 */
import type { Position } from "geojson";
import { useId, useMemo, useState } from "react";
import type { ContrasteModelo } from "../data/previsiones";
import type { Sismico } from "../data/sismico";
import { aciertosZonas, REGLAS_SISMICO } from "../data/sismico";
import type { GeoProvincias } from "../data/types";
import { mesLegible, num } from "../format";
import { t, td } from "../i18n";
import { pIgual } from "./EstadisticaModelo";
import { pctN } from "./EvaluacionesModelos";
import { conGlosario, nombreModelo } from "./Glosario";
import { Barra } from "./Piezas";

/** Límites de los tramos de color (%). */
const TRAMOS = [2, 5, 10, 20, 40];
const tramo = (p: number) => TRAMOS.filter((l) => p >= l).length;
const textoTramo = (i: number) => (i === 0 ? `< ${pctN(TRAMOS[0]!)}` : i === TRAMOS.length ? `> ${pctN(TRAMOS.at(-1)!)}` : `${TRAMOS[i - 1]}-${pctN(TRAMOS[i]!)}`);
const TOPE = 100;
/** Ventanas del mapa en grados (oeste, sur, este, norte): península y Baleares, y Canarias en un recuadro más pequeño. */
const PENINSULA = { o: -9.5, s: 34.5, e: 4.5, n: 43.95 };
const CANARIAS = { o: -18.3, s: 27.45, e: -13.2, n: 29.55 };
const ANCHO = 620;

interface Proyeccion { x: (lon: number) => number; y: (lat: number) => number; k: number; cos: number }
const COS = Math.cos((40 * Math.PI) / 180);
const K = ANCHO / ((PENINSULA.e - PENINSULA.o) * COS);
const ALTO = Math.round((PENINSULA.n - PENINSULA.s) * K);
const principal: Proyeccion = { k: K, cos: COS, x: (lon) => (lon - PENINSULA.o) * COS * K, y: (lat) => (PENINSULA.n - lat) * K };
const KC = K * 0.62, COSC = Math.cos((28.5 * Math.PI) / 180);
const ALTO_C = (CANARIAS.n - CANARIAS.s) * KC;
const recuadro: Proyeccion = { k: KC, cos: COSC, x: (lon) => 8 + (lon - CANARIAS.o) * COSC * KC, y: (lat) => ALTO - 8 - ALTO_C + (CANARIAS.n - lat) * KC };
const proyeccion = (lon: number) => (lon < -12 ? recuadro : principal);

type Vista = "prueba" | "prevista";

/** Mapa de zonas recortado por el contorno de las provincias; en el examen, un círculo por cada terremoto que llegó después. */
function MapaZonas({ s, geo, vista, provincia }: { s: Sismico; geo: GeoProvincias | undefined; vista: Vista; provincia: string | null }) {
  const id = useId().replace(/:/g, "");
  const contornos = useMemo(() => (geo?.features ?? []).map((f) => {
    const g = f.geometry;
    const anillo = (r: Position[]) => {
      const p = proyeccion(r[0]![0]!);
      return `M${r.map(([lon, lat]) => `${p.x(lon!).toFixed(1)} ${p.y(lat!).toFixed(1)}`).join("L")}Z`;
    };
    return { codigo: f.properties.codigo, d: (g.type === "Polygon" ? [g.coordinates] : g.coordinates).flatMap((poli) => poli.map(anillo)).join("") };
  }), [geo]);
  const todas = contornos.map((c) => c.d).join("");
  const elegida = contornos.find((c) => c.codigo === provincia);
  const n = s.terremotosPrueba.length;
  return (
    <svg className="zonas-mapa" viewBox={`0 0 ${ANCHO} ${ALTO}`} role="img"
      aria-label={vista === "prueba"
        ? t(`Mapa de España con la probabilidad que el modelo dio a cada zona y los ${num(n)} terremotos que llegaron después. Las cifras por provincia están en la tabla.`,
          `Map of Spain with the probability the model gave each zone and the ${num(n)} earthquakes that came afterwards. The figures by province are in the table.`)
        : t("Mapa de España con la probabilidad de cada zona en los próximos 12 meses. Las cifras por provincia están en la tabla.",
          "Map of Spain with the probability of each zone over the next 12 months. The figures by province are in the table.")}>
      {todas && <clipPath id={`${id}-tierra`}><path d={todas} /></clipPath>}
      <g clipPath={todas ? `url(#${id}-tierra)` : undefined}>
        {s.celdas.map((c) => {
          const p = proyeccion(c.lon), w = s.lado * p.cos * p.k, h = s.lado * p.k, v = c[vista];
          return (
            <rect key={`${c.lat},${c.lon}`} x={p.x(c.lon - s.lado / 2)} y={p.y(c.lat + s.lado / 2)} width={w + 0.4} height={h + 0.4} className={`zona-${tramo(v)}`}>
              <title>{pctN(v, v < 10 ? 1 : 0)}{vista === "prueba" ? (c.hubo ? t(" · hubo terremoto", " · there was an earthquake") : t(" · no hubo", " · there was none")) : ""}</title>
            </rect>
          );
        })}
      </g>
      {contornos.map((c) => <path key={c.codigo} d={c.d} className="zonas-borde" />)}
      {elegida && <path d={elegida.d} className="zonas-elegida" />}
      <rect x={1} y={ALTO - 16 - ALTO_C} width={recuadro.x(CANARIAS.e) + 4} height={ALTO_C + 15} className="zonas-recuadro" />
      {vista === "prueba" && s.terremotosPrueba.map((e, i) => {
        const p = proyeccion(e.lon);
        const r = 3 + 2.4 * (e.magnitud - s.magnitud);
        return (
          <g key={i} className="zonas-terremoto">
            <circle cx={p.x(e.lon)} cy={p.y(e.lat)} r={r} className="zonas-halo" />
            <circle cx={p.x(e.lon)} cy={p.y(e.lat)} r={r}><title>{t(`Terremoto de magnitud ${num(e.magnitud, 1)}`, `Earthquake of magnitude ${num(e.magnitud, 1)}`)}</title></circle>
          </g>
        );
      })}
    </svg>
  );
}

/** Qué dijo el modelo y qué pasó, agrupando las zonas por la probabilidad que les dio. */
export function CalibracionSismica({ s }: { s: Sismico }) {
  if (!s.calibracion.length) return null;
  return (
    <div>
      <h5 className="datos-h4">{t("¿Se puede creer la probabilidad?", "Can the probability be trusted?")}</h5>
      <table className="datos-tabla examen-tabla">
        <thead><tr>
          <th scope="col">{t("El modelo dijo", "The model said")}</th><th scope="col">{t("Media", "Mean")}</th><th scope="col">{t("Pasó en", "It happened in")}</th><th scope="col">{t("Zonas", "Zones")}</th>
        </tr></thead>
        <tbody>
          {s.calibracion.map((c) => (
            <tr key={c.desde}><th scope="row">{num(c.desde)}-{pctN(c.hasta)}</th><td>{pctN(c.prevista, 1)}</td><td>{pctN(c.observada, 1)}</td><td>{num(c.celdas)}</td></tr>
          ))}
        </tbody>
      </table>
      {s.calibracion.every((c) => c.prevista > c.observada) && (
        <p className="dato-linea">{t("El orden es bueno, pero se pasa un poco en todos los grupos.", "The order is right, but it is a little too high in every group.")}</p>
      )}
    </div>
  );
}

/** Sección de la página de modelos: en qué zonas tiembla más el suelo, con su examen y los próximos 12 meses. */
export function ZonasSismicas({ s, geo, nombres, contraste, provincia }: {
  s: Sismico; geo: GeoProvincias | undefined; nombres: Record<string, string>; contraste: ContrasteModelo | null; provincia: string | null;
}) {
  const [vista, setVista] = useState<Vista>("prueba");
  const { dentro, total } = aciertosZonas(s, TOPE);
  const azar = (TOPE / s.celdas.length) * total;
  const mes = (f: string) => mesLegible(f.slice(0, 7));
  const ejemplo = s.provincias.find((p) => p.codigo === provincia);
  const reglas = s.captura.filter((c) => REGLAS_SISMICO.includes(c.modelo)).sort((a, b) => b.pct - a.pct);
  const mejorRegla = reglas[0] ? { nombre: td(nombreModelo(reglas[0].modelo, nombres)).toLowerCase(), zonas: Math.round((reglas[0].pct * total) / 100) } : null;
  const ganadas = s.ventanas.filter((v) => v.mejora > 0).length;
  const maxMejora = Math.max(1, ...s.ventanas.map((v) => v.mejora));
  const vistas: { id: Vista; nombre: string }[] = [
    { id: "prueba", nombre: t("Examen: lo que pasó", "Exam: what happened") },
    { id: "prevista", nombre: t("Próximos 12 meses", "Next 12 months") },
  ];
  return (
    <section className="seccion" aria-labelledby="s-sismico">
      <h3 id="s-sismico" className="seccion-titulo">{t("Dónde tiembla más el suelo", "Where the ground shakes most")}</h3>
      <p className="aciertos-resumen">
        <strong>{num(dentro)} {t("de", "of")} {num(total)}</strong>{" "}
        {t(`zonas que temblaron en el último año estaban entre las ${num(TOPE)} que el modelo ponía primero, de ${num(s.celdas.length)}. Al azar habrían sido ${num(azar)}.`,
          `zones that shook in the last year were among the ${num(TOPE)} that the model ranked first, out of ${num(s.celdas.length)}. At random it would have been ${num(azar)}.`)}
      </p>
      <div className="rejilla-2 rejilla-arriba zonas-rejilla">
        <figure className="zonas">
          <div className="selector-idioma conmutador" role="group" aria-label={t("Periodo del mapa", "Map period")}>
            {vistas.map((v) => <button key={v.id} type="button" aria-pressed={vista === v.id} onClick={() => setVista(v.id)}>{v.nombre}</button>)}
          </div>
          <MapaZonas s={s} geo={geo} vista={vista} provincia={provincia} />
          <figcaption>
            <p className="zonas-leyenda">
              {[...TRAMOS, 0].map((_, i) => <span key={i}><i className={`zona-${i}`} aria-hidden="true" />{textoTramo(i)}</span>)}
              {vista === "prueba" && <span><i className="zonas-terremoto-ley" aria-hidden="true" />{t(`terremoto de magnitud ${num(s.magnitud)} o más`, `earthquake of magnitude ${num(s.magnitud)} or more`)}</span>}
            </p>
            <p className="dato-linea">
              {vista === "prueba"
                ? t(`Color: probabilidad que el modelo dio con datos hasta antes de ${mes(s.prueba.desde)}. Círculos: los terremotos que llegaron después, hasta ${mes(s.prueba.hasta)}.`,
                  `Colour: probability the model gave with data from before ${mes(s.prueba.desde)}. Circles: the earthquakes that came afterwards, up to ${mes(s.prueba.hasta)}.`)
                : t(`Probabilidad de algún terremoto de magnitud ${num(s.magnitud)} o más en cada zona de 25 km, de ${mes(s.prevision.desde)} a ${mes(s.prevision.hasta)}.`,
                  `Probability of at least one earthquake of magnitude ${num(s.magnitud)} or more in each 25 km zone, from ${mes(s.prevision.desde)} to ${mes(s.prevision.hasta)}.`)}
            </p>
          </figcaption>
        </figure>
        <div className="pila-secciones">
          <div className="examen-lectura">
            <p>{conGlosario(t(
              `Aprende de ${num(s.terremotos)} terremotos desde ${s.desde?.slice(0, 4) ?? ""}, con la posición de cada uno. Se equivoca menos que la mejor regla sencilla («${td(nombreModelo(s.referencia, nombres)).toLowerCase()}») en ${num(ganadas)} de los ${num(s.ventanas.length)} años examinados${contraste?.pValor != null ? ` (${pIgual(contraste.pValor)})` : ""}.`,
              `It learns from ${num(s.terremotos)} earthquakes since ${s.desde?.slice(0, 4) ?? ""}, with the position of each. It is wrong less than the best simple rule (“${td(nombreModelo(s.referencia, nombres)).toLowerCase()}”) in ${num(ganadas)} of the ${num(s.ventanas.length)} years tested${contraste?.pValor != null ? ` (${pIgual(contraste.pValor)})` : ""}.`))}</p>
            {mejorRegla && (
              <p>{t(`En señalar las ${num(TOPE)} primeras zonas no hay ${mejorRegla.zonas >= dentro ? "ventaja" : "mucha ventaja"}: la regla «${mejorRegla.nombre}» acierta ${num(mejorRegla.zonas)}. Lo que mejora el modelo es la probabilidad de cada zona.`,
                `At naming the top ${num(TOPE)} zones there is ${mejorRegla.zonas >= dentro ? "no" : "little"} advantage: the rule “${mejorRegla.nombre}” gets ${num(mejorRegla.zonas)} right. What the model improves is the probability of each zone.`)}</p>
            )}
            {ejemplo && ejemplo.tranquila != null && (
              <p>{t(`En ${ejemplo.nombre}: ${pctN(ejemplo.probabilidad)} de probabilidad de alguno en el próximo año. El ${pctN(ejemplo.tranquila)} de su superficie es zona tranquila (menos de un ${pctN(s.tranquila)}).`,
                `In ${ejemplo.nombre}: ${pctN(ejemplo.probabilidad)} probability of at least one in the next year. ${pctN(ejemplo.tranquila)} of its area is a quiet zone (under ${pctN(s.tranquila)}).`)}</p>
            )}
            <p>{conGlosario(t("Sirve para elegir la zona dentro de una provincia. No cambia el color del mapa: ahí manda la norma sísmica oficial, que mide con qué fuerza puede temblar, no cada cuánto.",
              "It helps to choose the zone inside a province. It does not change the map colour: that follows the official seismic code, which measures how hard the ground can shake, not how often."))}</p>
          </div>
          <div>
            <h5 className="datos-h4">{t("Cuánto menos se equivoca que la regla", "How much less wrong it is than the rule")} <span className="h-nota">{t("cada año, examinado sin haberlo visto", "each year, tested unseen")}</span></h5>
            <div className="barras">
              {s.ventanas.map((v) => <Barra key={v.desde} etiqueta={t(`Hasta ${mes(v.hasta)}`, `Up to ${mes(v.hasta)}`)} valor={v.mejora} max={maxMejora} texto={pctN(v.mejora, 1)} />)}
            </div>
          </div>
        </div>
      </div>
      <details className="plegable">
        <summary>{t("Todas las provincias y el detalle del examen", "All provinces and the detail of the exam")}</summary>
        <div className="rejilla-2 rejilla-arriba zonas-detalle">
          <div className="zonas-tabla">
            <table className="datos-tabla">
              <thead><tr>
                <th scope="col">{t("Provincia", "Province")}</th><th scope="col">{t("Algún terremoto", "At least one")}</th><th scope="col">{t("Zona tranquila", "Quiet zone")}</th><th scope="col">{t("Norma (g)", "Code (g)")}</th>
              </tr></thead>
              <tbody>
                {s.provincias.map((p) => (
                  <tr key={p.codigo}><th scope="row">{p.nombre}</th><td>{pctN(p.probabilidad)}</td><td>{p.tranquila == null ? "—" : pctN(p.tranquila)}</td><td>{num(p.aceleracion, 2)}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="pila-secciones">
            <CalibracionSismica s={s} />
            <div className="examen-lectura">
              <p>{t("Ceuta y Melilla salen muy bajas porque solo se cuentan los terremotos con el epicentro dentro de su territorio, que es muy pequeño.", "Ceuta and Melilla come out very low because only earthquakes with their epicentre inside their very small territory are counted.")}</p>
              {s.spearmanNorma != null && <p>{conGlosario(t(`El orden de las provincias se parece al de la norma oficial sin haberla visto (correlación ${num(s.spearmanNorma, 2)}).`,
                `The order of the provinces resembles that of the official code, which the model never saw (correlation ${num(s.spearmanNorma, 2)}).`))}</p>}
              <p>{t("No predice terremotos: ni el día ni la fuerza. Desde 2015 hay muy pocos grandes para poder aprender de ellos.", "It does not predict earthquakes: neither the day nor the strength. Since 2015 there have been too few large ones to learn from.")}</p>
            </div>
          </div>
        </div>
      </details>
    </section>
  );
}
