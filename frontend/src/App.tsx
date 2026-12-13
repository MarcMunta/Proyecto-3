import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import metaJson from "./data/provincias.json";
import type { ProvinciaMeta } from "./data/types";
import { useDatos, usePrevisiones } from "./data/useDatos";
import { useDatosApis } from "./data/datosApis";
import { conTipo } from "./data/prediccion";
import { aplicarPaleta, paletaActiva, paletaValida, type Paleta } from "./model/colores";
import { aplicarIdioma, idiomaActivo, t, type Idioma } from "./i18n";
import { demanda as pedirDemanda, mix as pedirMix, precios as pedirPrecios } from "./live/redata";
import { tiempoCapitales } from "./live/openmeteo";
import { usePolling } from "./live/usePolling";
import { Ficha } from "./components/Ficha";
import { Franja } from "./components/Franja";
import { GlosarioFlotante } from "./components/Glosario";
import { Ranking } from "./components/Ranking";
import { useMovimientoReducido } from "./components/useMovimientoReducido";

const MapaEspana = lazy(() => import("./components/MapaEspana").then((m) => ({ default: m.MapaEspana })));

const CatalogoModelos = lazy(() => import("./components/CatalogoModelos").then((m) => ({ default: m.CatalogoModelos })));
const CatalogoDatos = lazy(() => import("./components/CatalogoDatos").then((m) => ({ default: m.CatalogoDatos })));

const META = metaJson as ProvinciaMeta[];

/** Preferencias que se recuerdan en este navegador (si el almacenamiento falla, se usan los valores por defecto). */
function leerPreferencia(clave: string): string | null {
  try { return window.localStorage.getItem(clave); } catch { return null; }
}
function guardarPreferencia(clave: string, valor: string): void {
  try { window.localStorage.setItem(clave, valor); } catch { /* sin almacenamiento: no se recuerda */ }
}
const META_POR_CODIGO = new Map(META.map((m) => [m.codigo, m]));
const CINCO_MIN = 5 * 60_000;

interface Ruta {
  provincia: string | null;
  sitio: string | null;
  modelos?: boolean;
  datos?: boolean;
}

/** Enlace al mapa, a una zona o a los paneles laterales de modelos y de datos. */
function leerRuta(): Ruta {
  if (window.location.hash === "#/modelos") return { provincia: null, sitio: null, modelos: true };
  if (window.location.hash === "#/datos") return { provincia: null, sitio: null, datos: true };
  const m = window.location.hash.match(/^#\/provincia\/(\d{2})(?:\/(\d{5}))?(\/modelos|\/datos)?$/);
  if (!m || !META_POR_CODIGO.has(m[1]!)) return { provincia: null, sitio: null };
  return { provincia: m[1]!, sitio: m[2] ?? null, modelos: m[3] === "/modelos", datos: m[3] === "/datos" };
}

function hashRuta({ provincia, sitio, modelos, datos }: Ruta): string {
  const panel = datos ? "datos" : modelos ? "modelos" : "";
  if (!provincia) return panel ? `#/${panel}` : "#/";
  return `#/provincia/${provincia}${sitio ? `/${sitio}` : ""}${panel ? `/${panel}` : ""}`;
}

function useRuta(): [Ruta, (r: Ruta) => void] {
  const [ruta, setRuta] = useState<Ruta>(leerRuta);
  useEffect(() => {
    const alCambiar = () => setRuta(leerRuta());
    window.addEventListener("hashchange", alCambiar);
    return () => window.removeEventListener("hashchange", alCambiar);
  }, []);
  const ir = useCallback((r: Ruta) => {
    const hash = hashRuta(r);
    if (window.location.hash !== hash) window.location.hash = hash;
    setRuta(r);
  }, []);
  return [ruta, ir];
}

export function App() {
  const { datos, error } = useDatos();
  const [tipoCpd, setTipoCpd] = useState<string | null>(() => leerPreferencia("cpd-tipo"));
  const [paleta, setPaleta] = useState<Paleta>(() => paletaValida(leerPreferencia("cpd-paleta")));
  // Idioma: el guardado en el navegador o ?lang=en en la dirección (útil para enseñar la web en inglés).
  const [idioma, setIdioma] = useState<Idioma>(() => {
    const pedido = new URLSearchParams(window.location.search).get("lang") ?? leerPreferencia("cpd-idioma");
    return pedido === "en" ? "en" : "es";
  });
  // Paleta e idioma se aplican antes de pintar: los componentes leen colores y textos durante el render.
  if (paletaActiva() !== paleta) aplicarPaleta(paleta);
  if (idiomaActivo() !== idioma) aplicarIdioma(idioma);
  const elegirTipo = useCallback((tipo: string) => { setTipoCpd(tipo); guardarPreferencia("cpd-tipo", tipo); }, []);
  const cambiarPaleta = useCallback((nueva: Paleta) => { setPaleta(nueva); guardarPreferencia("cpd-paleta", nueva); }, []);
  const cambiarIdioma = useCallback((nuevo: Idioma) => { setIdioma(nuevo); guardarPreferencia("cpd-idioma", nuevo); }, []);
  // Cifras del tipo de CPD elegido (escala): el mapa, la lista y la ficha usan esta vista.
  const vista = useMemo(() => (datos ? conTipo(datos.prediccion, tipoCpd) : null), [datos, tipoCpd]);
  const reducir = useMovimientoReducido();
  const [ruta, ir] = useRuta();
  const fichaAbierta = Boolean(ruta.provincia) && !ruta.modelos && !ruta.datos;
  const previsiones = usePrevisiones(datos?.publicacion, fichaAbierta || ruta.modelos === true || ruta.datos === true);
  const panelDatos = useDatosApis(datos?.publicacion, ruta.datos === true);
  const [resaltado, setResaltado] = useState<string | null>(null);
  const panel = useRef<HTMLElement>(null);

  const precios = usePolling(pedirPrecios, CINCO_MIN);
  const demanda = usePolling(pedirDemanda, CINCO_MIN, fichaAbierta);
  const mix = usePolling(pedirMix, 30 * 60_000, fichaAbierta);
  const tiempo = usePolling(useCallback((s: AbortSignal) => tiempoCapitales(META, s), []), 10 * 60_000, fichaAbierta);

  // El sello de demostración solo aparece cuando ya se sabe que no hay predicción real.
  const demo = datos ? datos.prediccion.tipo === "demo" : false;
  const sitios = useMemo(() => (datos && datos.prediccion.tipo === "demo" ? datos.viabilidad.municipios : []), [datos]);
  const porIne = useMemo(() => new Map(sitios.map((m) => [m.codigo_ine, m])), [sitios]);

  const elegirProvincia = useCallback((codigo: string | null) => ir({ provincia: codigo, sitio: null }), [ir]);
  const elegirSitio = useCallback(
    (ine: string) => {
      const m = porIne.get(ine);
      if (m) ir({ provincia: m.provincia_codigo, sitio: ine });
    },
    [ir, porIne],
  );

  useEffect(() => {
    const tecla = (e: KeyboardEvent) => {
      if (e.key !== "Escape" || e.defaultPrevented || (e.target instanceof HTMLInputElement && e.target.type === "search")) return;
      if (ruta.modelos || ruta.datos) ir({ provincia: ruta.provincia, sitio: ruta.sitio });
      else if (ruta.provincia) elegirProvincia(null);
    };
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [ruta.provincia, ruta.sitio, ruta.modelos, ruta.datos, elegirProvincia, ir]);

  useEffect(() => {
    panel.current?.scrollTo({ top: 0, behavior: "instant" });
    if (datos && (ruta.provincia || ruta.modelos || ruta.datos) && window.matchMedia("(max-width: 900px)").matches) {
      panel.current?.scrollIntoView({ block: "start", behavior: reducir ? "auto" : "smooth" });
    }
    setResaltado(null);
  }, [ruta.provincia, ruta.modelos, ruta.datos, datos, reducir]);

  const meta = ruta.provincia ? META_POR_CODIGO.get(ruta.provincia) : undefined;

  const enlaceDetalle = hashRuta({ ...ruta, modelos: false, datos: false });
  const enlaceModelos = hashRuta({ ...ruta, modelos: true, datos: false });
  const enlaceDatos = hashRuta({ ...ruta, modelos: false, datos: true });
  const enPanel = ruta.modelos || ruta.datos;
  // Las tres secciones siempre visibles; la provincia elegida se conserva al cambiar de una a otra.
  const enlaces = [
    { href: enlaceDetalle, etiqueta: t("Mapa", "Map"), activa: !enPanel },
    { href: enlaceModelos, etiqueta: t("Modelos", "Models"), activa: ruta.modelos === true },
    { href: enlaceDatos, etiqueta: t("Datos", "Data"), activa: ruta.datos === true },
  ];

  const errorCarga = error && (
    <div className="error-carga" role="alert">
      <h2>{t("No se han podido cargar los datos del mapa", "The map data could not be loaded")}</h2>
      <p>{error}</p>
      <p>
        {t("Genera los ficheros con", "Generate the files with")} <code>npm run data</code> {t("y", "and")} <code>npm run geo</code>{" "}
        {t("dentro de", "inside")} <code>frontend/</code> {t("y recarga.", "and reload.")}
      </p>
    </div>
  );
  const creditos = datos && (
    <footer className="creditos">
      <p>
        {t(
          "Límites © EuroGeographics, Eurostat GISCO LAU 2024 · Luz, demanda, mix y capacidad de acceso: Red Eléctrica de España (REE), uso informativo y no comercial, con la fecha de cada dato · Tiempo: Open-Meteo (CC BY 4.0)",
          "Boundaries © EuroGeographics, Eurostat GISCO LAU 2024 · Electricity price, demand, mix and grid access capacity: Red Eléctrica de España (REE), informative and non-commercial use, with the date of each value · Weather: Open-Meteo (CC BY 4.0)",
        )}
      </p>
      <p>
        {t(
          "Fuentes de los modelos: INE · SEPE · MITECO · NASA POWER (CC BY 4.0) · MIBGAS · Natura 2000: Agencia Europea de Medio Ambiente (CC BY 4.0) · NCSE-02: Agencia Estatal Boletín Oficial del Estado · Subestaciones: © colaboradores de OpenStreetMap (ODbL) · Centros de datos: PeeringDB (solo agregados por provincia) · Sismos: EMSC (CC BY 4.0). Detalle de cada fuente en el panel «Datos».",
          "Model sources: INE · SEPE · MITECO · NASA POWER (CC BY 4.0) · MIBGAS · Natura 2000: European Environment Agency (CC BY 4.0) · NCSE-02: Agencia Estatal Boletín Oficial del Estado · Substations: © OpenStreetMap contributors (ODbL) · Data centres: PeeringDB (province totals only) · Earthquakes: EMSC (CC BY 4.0). Details of each source in the «Data» panel.",
        )}
      </p>
    </footer>
  );

  // Modelos y Datos no necesitan el mapa: ocupan toda la pantalla.
  if (enPanel) {
    return (
      <div className="app">
        <Franja precios={precios} demo={demo} publicacion={datos?.publicacion ?? null} enlaces={enlaces}
          paleta={paleta} onPaleta={cambiarPaleta} idioma={idioma} onIdioma={cambiarIdioma} />
        <main className="pagina" ref={panel} aria-label={ruta.datos ? t("Datos, APIs y base de datos", "Data, APIs and database") : t("Modelos y cálculos", "Models and calculations")}>
          {errorCarga}
          {ruta.datos ? (
            <Suspense fallback={<p role="status">{t("Cargando datos…", "Loading data…")}</p>}>
              <CatalogoDatos datos={panelDatos.datos} cargando={!error && panelDatos.estado === "cargando"}
                zona={meta?.nombre} volver={enlaceDetalle} prediccion={vista ?? datos?.prediccion}
                previsiones={previsiones.datos} codigo={ruta.provincia} onTipo={elegirTipo} />
            </Suspense>
          ) : (
            <Suspense fallback={<p role="status">{t("Cargando modelos…", "Loading models…")}</p>}>
              <CatalogoModelos previsiones={previsiones.datos} prediccion={vista ?? datos?.prediccion} geo={datos?.geo}
                cargando={!error && previsiones.estado === "cargando"} zona={meta?.nombre} codigo={ruta.provincia}
                volver={enlaceDetalle} onTipo={elegirTipo} />
            </Suspense>
          )}
          {creditos}
        </main>
        <GlosarioFlotante />
      </div>
    );
  }

  return (
    <div className="app">
      <Franja precios={precios} demo={demo} publicacion={datos?.publicacion ?? null} enlaces={enlaces}
        paleta={paleta} onPaleta={cambiarPaleta} idioma={idioma} onIdioma={cambiarIdioma} />
      <main className="escena">
        {datos ? (
          <Suspense fallback={<div className="mapa-marco mapa-espera"><p>{t("Cargando mapa…", "Loading map…")}</p></div>}>
            <MapaEspana
              geo={datos.geo}
              contexto={datos.contexto}
              prediccion={vista ?? datos.prediccion}
              sitios={sitios}
              seleccion={ruta.provincia}
              sitio={ruta.sitio}
              resaltado={resaltado}
              reducirMovimiento={reducir}
              paleta={paleta}
              idioma={idioma}
              onProvincia={elegirProvincia}
              onSitio={elegirSitio}
            />
          </Suspense>
        ) : (
          <div className="mapa-marco mapa-espera">{error ? null : <p>{t("Cargando mapa…", "Loading map…")}</p>}</div>
        )}
        <aside className="panel" ref={panel} aria-label={t("Detalle", "Details")}>
          {errorCarga}
          {datos && meta ? (
            <Ficha
              key={meta.codigo}
              meta={meta}
              geoProps={datos.geo.features.find((f) => f.properties.codigo === meta.codigo)?.properties}
              prediccion={vista ?? datos.prediccion}
              onTipo={elegirTipo}
              previsiones={previsiones.datos}
              estadoPrevisiones={previsiones.estado}
              enlaceModelos={enlaceModelos}
              viabilidad={datos.viabilidad}
              sitio={ruta.sitio}
              onSitio={elegirSitio}
              onVolver={() => elegirProvincia(null)}
              precios={precios}
              demanda={demanda}
              mix={mix}
              tiempo={tiempo}
            />
          ) : datos ? (
            <Ranking meta={META} prediccion={vista ?? datos.prediccion} onProvincia={elegirProvincia} onResaltar={setResaltado}
              onTipo={elegirTipo} />
          ) : null}
          {creditos}
        </aside>
      </main>
      <GlosarioFlotante />
    </div>
  );
}
