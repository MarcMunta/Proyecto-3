import { useEffect, useRef, useState } from "react";
import type { Precios } from "../live/redata";
import type { EnVivo } from "../live/usePolling";
import { punteroObsoleto } from "../data/publicacion";
import type { EstadoPublicacion } from "../data/useDatos";
import { num } from "../format";
import { IDIOMAS, t, td, type Idioma } from "../i18n";
import { OPCIONES_PALETA, PALETAS, type Paleta } from "../model/colores";
import { Desplegable } from "./Controles";
import { Flap } from "./Flap";
import { Vivo } from "./Piezas";

/** Fecha y avisos de la publicación en una píldora que se despliega: no ocupa la cabecera si no se pide. */
function EstadoDatos({ fecha, avisos }: { fecha: string; avisos: string[] }) {
  const caja = useRef<HTMLDetailsElement>(null);
  const [abierto, setAbierto] = useState(false);
  useEffect(() => {
    if (!abierto) return;
    const fuera = (e: MouseEvent) => {
      if (caja.current && !caja.current.contains(e.target as Node)) caja.current.open = false;
    };
    document.addEventListener("click", fuera);
    return () => document.removeEventListener("click", fuera);
  }, [abierto]);
  if (!avisos.length) return <p className="estado-datos estado-datos-solo" title={t("Último mes completo de los datos", "Last complete month of the data")}>{t("Panel", "Data")} {fecha}</p>;
  return (
    <details className="estado-datos" ref={caja} onToggle={(e) => setAbierto(e.currentTarget.open)}
      onKeyDown={(e) => {
        if (e.key === "Escape" && caja.current?.open) {
          caja.current.open = false;
          e.preventDefault();
        }
      }}>
      <summary title={t("Último mes completo de los datos y avisos de la publicación", "Last complete month of the data and publication warnings")}>
        {t("Panel", "Data")} {fecha}
        <span className="estado-datos-n">{num(avisos.length)} {avisos.length === 1 ? t("aviso", "warning") : t("avisos", "warnings")}</span>
      </summary>
      <div className="estado-datos-caja" role="status">
        {avisos.map((aviso) => <p key={aviso}>{td(aviso)}</p>)}
      </div>
    </details>
  );
}

/** Idioma: control segmentado ES | EN (cada botón dice su idioma en su propia lengua). */
function SelectorIdioma({ idioma, onIdioma }: { idioma: Idioma; onIdioma: (i: Idioma) => void }) {
  return (
    <div className="selector-idioma" role="group" aria-label={t("Idioma", "Language")}>
      {IDIOMAS.map((i) => (
        <button key={i.id} type="button" lang={i.id} aria-pressed={idioma === i.id} title={i.nombre} onClick={() => onIdioma(i.id)}>
          {i.corto}
        </button>
      ))}
    </div>
  );
}

/** Los cuatro colores de clase de una paleta, de alta a no rentable, para verla antes de elegirla. */
function MuestraPaleta({ paleta }: { paleta: Paleta }) {
  const c = PALETAS[paleta];
  return (
    <span className="muestra-paleta" aria-hidden="true">
      {[c.alta, c.media, c.baja, c.no_rentable].map((color, i) => <i key={i} style={{ background: color }} />)}
    </span>
  );
}

/** Visión del color: lista con la paleta normal y tres pensadas para daltonismo; cada opción enseña sus cuatro colores. */
function SelectorPaleta({ paleta, onPaleta }: { paleta: Paleta; onPaleta: (p: Paleta) => void }) {
  return (
    <Desplegable className="selector-paleta" alinear="fin" etiqueta={t("Colores para daltonismo", "Colour-blind colours")}
      valor={paleta} onCambio={(id) => onPaleta(id as Paleta)}
      opciones={OPCIONES_PALETA.map((o) => ({ id: o.id, etiqueta: o.nombre(), detalle: o.detalle(), muestra: <MuestraPaleta paleta={o.id} /> }))} />
  );
}

/**
 * Cabecera: marca a la izquierda, las tres secciones (mapa, modelos, datos) como un control segmentado y, a la derecha,
 * la luz nacional en directo, el estado de los datos, el idioma y los colores para daltonismo.
 */
export function Franja({ precios, demo, publicacion, enlaces, paleta = "normal", onPaleta, idioma = "es", onIdioma }: {
  precios: EnVivo<Precios>; demo: boolean; publicacion: EstadoPublicacion | null;
  /** Secciones de la web; la activa se marca como página actual. */
  enlaces: { href: string; etiqueta: string; activa?: boolean }[];
  /** Paleta de clases del mapa y su selector (normal, rojo-verde, azul-amarillo o un solo tono). */
  paleta?: Paleta;
  onPaleta?: (p: Paleta) => void;
  /** Idioma de la web y su selector. */
  idioma?: Idioma;
  onIdioma?: (i: Idioma) => void;
}) {
  const ahora = precios.datos?.spotAhora;
  const avisos = publicacion?.tipo === "versionada"
    ? [
        ...(punteroObsoleto(publicacion.puntero) ? [t("Publicación de más de siete días.", "Published more than seven days ago.")] : []),
        ...(publicacion.puntero.avisos ?? []).map((a) => a.replace("demanda_ccaa_mwh", "la demanda eléctrica por comunidad")),
      ]
    : [];
  return (
    <header className="cabecera">
      <a className="marca" href={enlaces[0]?.href ?? "#/"}>
        <span className="marca-sigla" aria-hidden="true">CPD</span>
        <h1>{t("¿Dónde construir un centro de datos en España?", "Where to build a data centre in Spain?")}</h1>
      </a>
      <nav aria-label={t("Secciones", "Sections")} className="pestanas">
        {enlaces.map((e) => (
          <a key={e.etiqueta} href={e.href} aria-current={e.activa ? "page" : undefined}>{e.etiqueta}</a>
        ))}
      </nav>
      <div className="cabecera-derecha">
        <div className="cabecera-luz" aria-label={t("Precio de la luz en directo (mercado nacional)", "Live electricity price (Spanish market)")}>
          <span className="cabecera-et">{t("Luz nacional", "Electricity")}</span>
          {ahora ? (
            <>
              <Flap texto={num(ahora.v, 1)} />
              <span className="unidad">€/MWh</span>
              <Vivo momento={ahora.t} />
            </>
          ) : precios.error ? (
            <span className="sin-conexion">{t("sin conexión", "offline")}</span>
          ) : (
            <span className="unidad">{t("cargando…", "loading…")}</span>
          )}
        </div>
        {demo && (
          <p className="sello" title={t("Los indicadores municipales son sintéticos; los límites, la luz y el tiempo son reales.", "Municipal indicators are synthetic; boundaries, electricity and weather are real.")}>
            {t("Datos de demostración", "Demo data")}
          </p>
        )}
        {publicacion?.tipo === "versionada" && <EstadoDatos fecha={publicacion.puntero.fecha_panel ?? t("sin fecha", "no date")} avisos={avisos} />}
        {publicacion?.tipo === "respaldo" && (
          <p className="estado-datos estado-datos-solo sello-aviso" role="status" title={td(publicacion.motivo)}>{t("Datos de respaldo", "Fallback data")}</p>
        )}
        {onIdioma && <SelectorIdioma idioma={idioma} onIdioma={onIdioma} />}
        {onPaleta && <SelectorPaleta paleta={paleta} onPaleta={onPaleta} />}
      </div>
    </header>
  );
}
