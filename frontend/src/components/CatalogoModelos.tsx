import { useEffect, useMemo, useRef, useState } from "react";
import type { Prediccion, ProvinciaPrediccion } from "../data/prediccion";
import type { EvaluacionModelo, Previsiones } from "../data/previsiones";
import { ACIERTO_MINIMO } from "../data/previsiones";
import type { GeoProvincias } from "../data/types";
import { normalizar, num } from "../format";
import { idiomaActivo, t, td } from "../i18n";
import { CascadaVan, CurvaVanPrecio, DesgloseClase, FlujoDecision, PesosPorTipo, PuntosAcierto } from "./Calculos";
import { etiquetaCpd, EvaluacionesModelos, legible } from "./EvaluacionesModelos";
import { contarFuentes, ImportanciaModelos, ListaFichas, peorAcierto, tipoActivo } from "./FichasModelos";
import { ModelosFrenteReal } from "./ExamenReal";
import { FasesCpd } from "./FasesCpd";
import { ModelosQuitados } from "./ModelosQuitados";
import { factoresDecision, RankingFactores } from "./Importancia";
import { Buscador, Desplegable } from "./Controles";
import { Flecha } from "./Piezas";
import { PrecioLuz } from "./PrecioLuz";
import { SelectorTipo } from "./TipoCpd";
import { ZonasSismicas } from "./ZonasSismicas";

function EscenariosCalculados({ previsiones }: { previsiones: Previsiones }) {
  const escenario = previsiones.escenarioDemanda;
  const socio = previsiones.socioeconomico;
  if (!escenario && !socio) return null;
  return (
    <details className="seccion plegable modelos-escenarios">
      <summary><h3 className="seccion-titulo">{t("Otros cálculos por escenario", "Other calculations by scenario")} <span className="h-nota">{t("no cambian la clase", "they do not change the class")}</span></h3></summary>
      <div className="rejilla-2">
        {escenario && (
          <div className="formula-tarjeta">
            <h4>{t("Demanda adicional por acceso a la red", "Additional demand from grid access")}</h4>
            <p className="modelo-formula">{t("Energía anual (TWh) = potencia otorgada (MW) × 8.760 h × factor de utilización ÷ 1.000.000",
              `Annual energy (TWh) = granted power (MW) × ${num(8760)} h × utilisation factor ÷ ${num(1000000)}`)}</p>
            {escenario.mwOtorgados !== null && escenario.factor !== null && escenario.twhOtorgados !== null && (
              <p className="modelo-formula">{num(escenario.mwOtorgados)} × {num(8760)} × {num(escenario.factor, 2)} ÷ {num(1000000)} ≈ <strong>{num(escenario.twhOtorgados, 1)} {t("TWh/año", "TWh/year")}</strong></p>
            )}
          </div>
        )}
        {socio && (
          <div className="formula-tarjeta">
            <h4>{t("Empleo e impacto económico", "Jobs and economic impact")}</h4>
            <p className="modelo-formula">{t("Empleo de operación = plantilla directa + empleo indirecto en proveedores", "Operating jobs = direct staff + indirect jobs at suppliers")}</p>
            {socio.empleoDirecto !== null && socio.empleoIndirecto !== null && (
              <p className="modelo-formula">{num(socio.empleoDirecto, 1)} + {num(socio.empleoIndirecto, 1)} ≈ <strong>{num(socio.empleoDirecto + socio.empleoIndirecto, 1)}</strong> {t("empleos a tiempo completo", "full-time jobs")}</p>
            )}
            <p className="dato-linea">{t("Tablas input-output del INE.", "INE input-output tables.")}</p>
          </div>
        )}
      </div>
    </details>
  );
}

function SelectorProvincia({ provincias, valor, onCambio }: {
  provincias: ProvinciaPrediccion[]; valor: string; onCambio: (codigo: string) => void;
}) {
  return (
    <Desplegable className="selector-provincia" etiqueta={t("Provincia", "Province")} etiquetaVisible
      buscar={t("Buscar provincia", "Search province")} valor={valor} onCambio={onCambio}
      opciones={provincias.map((p) => ({ id: p.codigo, etiqueta: p.nombre }))} />
  );
}

/** Primera frase de la descripción del tipo de CPD: por qué ese reparto de pesos. */
const lema = (s: string) => s.match(/^[^.;]+/)?.[0]?.trim() ?? s;

/**
 * Página completa de modelos y cálculos (sin mapa): primero qué pesa más en la clase y por qué; después cómo se pasa
 * de los datos al color, cuánto decide y cuánto acierta cada modelo, el cálculo de una provincia y la ficha de cada
 * modelo con sus gráficos.
 */
export function CatalogoModelos({ previsiones, prediccion, geo, cargando, zona, codigo, volver, onTipo }: {
  previsiones: Previsiones | null; prediccion?: Prediccion; geo?: GeoProvincias; cargando: boolean; zona?: string; codigo?: string | null;
  volver: string; onTipo?: (tipo: string) => void;
}) {
  const titulo = useRef<HTMLHeadingElement>(null);
  const [busqueda, setBusqueda] = useState("");
  useEffect(() => { titulo.current?.focus({ preventScroll: true }); }, []);
  const control = previsiones?.control ?? [];
  const fichas = previsiones?.fichas ?? [];
  const tipo = tipoActivo(prediccion);
  const consulta = normalizar(busqueda.trim());
  const coincide = (fila: EvaluacionModelo) => normalizar(fila.modelo).includes(consulta) || normalizar(legible(fila.modelo)).includes(consulta);
  const filas = control.filter(coincide);
  const fichasVisibles = fichas.filter((f) => normalizar(f.nombre).includes(consulta) || normalizar(td(f.nombre)).includes(consulta)
    || f.filas.some((x) => normalizar(x).includes(consulta) || normalizar(legible(x)).includes(consulta)));
  const hayFichas = fichas.length > 0;
  const total = hayFichas ? fichas.length : control.length;
  const visibles = hayFichas ? fichasVisibles.length : filas.length;
  const cumplen = control.filter((f) => (peorAcierto(f) ?? 0) >= ACIERTO_MINIMO).length;
  // Los textos de los factores dependen del idioma: si cambia, se vuelven a calcular.
  const idioma = idiomaActivo();
  const factores = useMemo(() => (prediccion && tipo ? factoresDecision(prediccion, tipo) : []), [prediccion, tipo, idioma]);

  // Provincia de ejemplo (cálculo y gráficos de las fichas): la de la ficha abierta o, si no hay, la de mayor idoneidad.
  const provincias = useMemo(() => (prediccion ? [...prediccion.provincias.values()] : [])
    .sort((a, b) => a.nombre.localeCompare(b.nombre, "es")), [prediccion]);
  const mejor = useMemo(() => [...provincias].sort((a, b) => (b.score_idoneidad ?? -1) - (a.score_idoneidad ?? -1))[0]?.codigo,
    [provincias]);
  const [elegida, setElegida] = useState<string | null>(null);
  const codigoEjemplo = elegida ?? codigo ?? mejor ?? null;
  const ejemplo = codigoEjemplo ? prediccion?.provincias.get(codigoEjemplo) : undefined;
  const selector = provincias.length > 0 && codigoEjemplo
    ? <SelectorProvincia provincias={provincias} valor={codigoEjemplo} onCambio={setElegida} /> : null;

  return (
    <section className="modelos pagina-contenido" aria-labelledby="titulo-modelos">
      <header className="pagina-cab">
        <a className="volver" href={volver}><Flecha /> {zona ? t(`Ficha de ${zona}`, `${zona} sheet`) : t("Mapa de provincias", "Map of provinces")}</a>
        <div className="pagina-titulo">
          <h2 id="titulo-modelos" tabIndex={-1} ref={titulo}>{t("Modelos y cálculos", "Models and calculations")}</h2>
          <p className="sub">{t("Qué decide el color de cada provincia, por qué, y cuánto se puede fiar uno de cada modelo.", "What decides the colour of each province, why, and how far each model can be trusted.")}</p>
        </div>
        {prediccion?.tipos && onTipo && (
          <SelectorTipo tipos={prediccion.tipos} activo={prediccion.tipoActivo} onTipo={onTipo} compacto />
        )}
      </header>
      {cargando && <p role="status">{t("Cargando modelos…", "Loading models…")}</p>}
      {!cargando && !control.length && <p role="status">{t("No hay evaluaciones disponibles para esta versión.", "No evaluations are available for this version.")}</p>}

      {tipo && factores.length > 0 && (
        <section className="seccion seccion-clave" aria-labelledby="s-pesa">
          <h3 id="s-pesa" className="seccion-titulo">{t("Qué pesa más en la clase", "What weighs most in the class")} <span className="h-nota">{etiquetaCpd(tipo.nombre)}</span></h3>
          <p className="lema">{lema(td(tipo.descripcion))}.</p>
          <RankingFactores factores={factores} />
          <p className="dato-linea">
            {t("Peso: parte de la idoneidad, de la que sale la clase. Separa: puntos de idoneidad entre la mejor y la peor provincia por esa pieza. Pulsa una fila para ver sus indicadores y de qué fuente salen.",
            "Weight: share of suitability, from which the class comes. Spread: suitability points between the best and the worst province for that piece. Press a row to see its indicators and which source they come from.")}
          </p>
          {prediccion?.tipos && (
            <details className="plegable">
              <summary>{t("Comparar los pesos con los otros tipos de CPD", "Compare the weights with the other data-centre types")}</summary>
              <PesosPorTipo tipos={prediccion.tipos} activo={prediccion.tipoActivo} onTipo={onTipo} />
            </details>
          )}
        </section>
      )}

      {prediccion && <FasesCpd prediccion={prediccion} />}

      <section className="seccion" aria-labelledby="s-decision">
        <h3 id="s-decision" className="seccion-titulo">{t("De los datos al color del mapa", "From the data to the map colour")}</h3>
        <FlujoDecision tipo={tipo} prediccion={prediccion} fuentes={contarFuentes(fichas)} modelos={fichas.length}
          cumplen={cumplen} evaluaciones={control.length} />
      </section>

      <div className="rejilla-2 rejilla-arriba">
        {tipo?.importancia?.length ? <div className="seccion"><ImportanciaModelos tipo={tipo} fichas={fichas} /></div> : null}
        {control.length > 0 && (
          <section className="seccion" aria-labelledby="s-acierto">
            <h3 id="s-acierto" className="seccion-titulo">{t("Cuánto acierta cada modelo", "How accurate each model is")}</h3>
            <PuntosAcierto filas={control} />
          </section>
        )}
      </div>

      {previsiones?.precioLuz && <PrecioLuz luz={previsiones.precioLuz} nombres={previsiones.nombresModelo} />}

      {previsiones && (
        <ModelosFrenteReal examen={previsiones.examenMunicipal} pue={previsiones.pueReal} nombres={previsiones.nombresModelo}
          provincias={prediccion?.provincias} />
      )}

      {previsiones?.sismico && (
        <ZonasSismicas s={previsiones.sismico} geo={geo} nombres={previsiones.nombresModelo} provincia={codigoEjemplo}
          contraste={fichas.find((f) => f.id === "sismico")?.grupos[0]?.contraste ?? null} />
      )}

      {prediccion && ejemplo && (
        <section className="seccion" aria-labelledby="s-ejemplo">
          <div className="seccion-cab">
            <h3 id="s-ejemplo" className="seccion-titulo">{t("El cálculo completo de una provincia", "The full calculation for one province")}</h3>
            {selector}
          </div>
          <div className="rejilla-2 rejilla-arriba">
            <DesgloseClase d={ejemplo} tipo={tipo} prediccion={prediccion} />
            <div className="pila-secciones">
              <CascadaVan d={ejemplo} tipo={tipo} prediccion={prediccion} />
              <CurvaVanPrecio d={ejemplo} prediccion={prediccion} />
            </div>
          </div>
        </section>
      )}

      {previsiones && total > 0 && (
        <section className="seccion" aria-labelledby="modelos-evaluacion">
          <div className="seccion-cab">
            <h3 id="modelos-evaluacion" className="seccion-titulo">
              {hayFichas ? t("Cada modelo, por dentro", "Each model, inside") : t("Evaluaciones", "Evaluations")} <span className="h-nota">{num(total)}</span>
            </h3>
            <div className="seccion-controles">
              {hayFichas && selector}
              <Buscador className="modelos-buscador" texto={t("Buscar modelo", "Search model")} valor={busqueda} onCambio={setBusqueda} />
            </div>
          </div>
          {visibles === 0 ? <p role="status">{t(`Ningún modelo coincide con «${busqueda}».`, `No model matches “${busqueda}”.`)}</p> : hayFichas ? (
            <ListaFichas fichas={fichasVisibles} control={control} previsiones={previsiones} prediccion={prediccion} tipo={tipo}
              provincia={ejemplo} />
          ) : (
            <EvaluacionesModelos filas={filas} previsiones={previsiones} />
          )}
        </section>
      )}
      {hayFichas && <ModelosQuitados />}
      {previsiones && <EscenariosCalculados previsiones={previsiones} />}
    </section>
  );
}
