import { useEffect, useId, useLayoutEffect, useRef, useState, type KeyboardEvent, type ReactNode } from "react";
import { t } from "../i18n";
import { buscarPorTecleo, filtrarOpciones, moverIndice } from "./listas";

/** Chevrón de los desplegables: gira al abrir. */
function Chevron() {
  return (
    <svg className="chevron" width="12" height="8" viewBox="0 0 12 8" aria-hidden="true" focusable="false">
      <path d="M1 1.5 6 6.5l5-5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="square" />
    </svg>
  );
}

/** Marca de la opción elegida. */
function Marca() {
  return (
    <svg className="desplegable-marca" width="14" height="11" viewBox="0 0 14 11" aria-hidden="true" focusable="false">
      <path d="M1.5 5.5 5.2 9 12.5 1.5" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="square" />
    </svg>
  );
}

/** Lupa de los buscadores. */
function Lupa() {
  return (
    <svg className="lupa" width="15" height="15" viewBox="0 0 15 15" aria-hidden="true" focusable="false">
      <circle cx="6.2" cy="6.2" r="4.7" fill="none" stroke="currentColor" strokeWidth="1.5" />
      <path d="m9.7 9.7 4 4" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="square" />
    </svg>
  );
}

/** Cruz del botón de borrar. */
function Cruz() {
  return (
    <svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true" focusable="false">
      <path d="m1.5 1.5 7 7m0-7-7 7" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="square" />
    </svg>
  );
}

export interface OpcionDesplegable {
  id: string;
  etiqueta: string;
  /** Segunda línea, más pequeña (qué significa la opción). */
  detalle?: string;
  /** Muestra visual a la izquierda (por ejemplo, los cuatro colores de una paleta). */
  muestra?: ReactNode;
}

/** Rectángulo visible para una lista abierta: la ventana recortada por cada antecesor que recorta (paneles con scroll). */
function zonaVisible(desde: HTMLElement): { arriba: number; abajo: number; izquierda: number; derecha: number } {
  const zona = { arriba: 0, abajo: window.innerHeight, izquierda: 0, derecha: window.innerWidth };
  for (let el = desde.parentElement; el; el = el.parentElement) {
    const estilo = getComputedStyle(el);
    if (/(auto|scroll|hidden|clip)/.test(`${estilo.overflowX} ${estilo.overflowY}`)) {
      const r = el.getBoundingClientRect();
      zona.arriba = Math.max(zona.arriba, r.top);
      zona.abajo = Math.min(zona.abajo, r.bottom);
      zona.izquierda = Math.max(zona.izquierda, r.left);
      zona.derecha = Math.min(zona.derecha, r.right);
    }
  }
  return zona;
}

/** Tecla que escribe un carácter (sin modificadores ni espacio). */
const imprimible = (e: KeyboardEvent) => e.key.length === 1 && e.key !== " " && !e.ctrlKey && !e.metaKey && !e.altKey;

/**
 * Lista desplegable propia en lugar del <select> nativo, que en Windows abre una lista del sistema con otra letra y
 * otros colores. Sigue el patrón combobox de WAI-ARIA: con el foco en el botón, ↓ ↑ Intro y Espacio abren; dentro,
 * ↓ ↑ Inicio Fin y Re/Av Pág mueven, Intro o Espacio eligen, Esc cierra y teclear salta a la opción que empieza por
 * esas letras. Con `buscar`, la lista lleva un campo para filtrar (listas largas, como las 52 provincias).
 */
export function Desplegable({ opciones, valor, onCambio, etiqueta, etiquetaVisible = false, buscar, alinear = "inicio", className, title }: {
  opciones: OpcionDesplegable[];
  valor: string;
  onCambio: (id: string) => void;
  /** Nombre del control (se lee en voz alta; visible a la izquierda si `etiquetaVisible`). */
  etiqueta: string;
  etiquetaVisible?: boolean;
  /** Texto del campo de filtro; sin él, la lista no lleva buscador. */
  buscar?: string;
  /** Borde con el que se alinea la lista abierta: «fin» para controles pegados a la derecha. */
  alinear?: "inicio" | "fin";
  className?: string;
  title?: string;
}) {
  const base = useId();
  const idEtiqueta = `${base}-et`;
  const idValor = `${base}-valor`;
  const idLista = `${base}-lista`;
  const idOpcion = (i: number) => `${base}-op-${i}`;
  const [abierto, setAbierto] = useState(false);
  const [activo, setActivo] = useState(-1);
  const [filtro, setFiltro] = useState("");
  /** Si la lista abierta no cabe por su lado, se alinea con el otro borde del botón; si no cabe debajo, se abre hacia arriba. */
  const [volteada, setVolteada] = useState(false);
  const [haciaArriba, setHaciaArriba] = useState(false);
  /** Alto máximo de la lista abierta cuando no cabe entera en ningún lado (px); null si cabe. */
  const [altoMax, setAltoMax] = useState<number | null>(null);
  const raiz = useRef<HTMLDivElement>(null);
  const boton = useRef<HTMLButtonElement>(null);
  const campo = useRef<HTMLInputElement>(null);
  const caja = useRef<HTMLDivElement>(null);
  const lista = useRef<HTMLUListElement>(null);
  const tecleo = useRef({ texto: "", hasta: 0 });

  const visibles = buscar ? filtrarOpciones(opciones, filtro) : opciones;
  const elegida = Math.max(0, opciones.findIndex((o) => o.id === valor));
  const actual = opciones[elegida];

  const abrir = (indice = elegida) => {
    setFiltro("");
    setActivo(indice);
    setAbierto(true);
  };
  const cerrar = (devolverFoco = true) => {
    setAbierto(false);
    setVolteada(false);
    setHaciaArriba(false);
    setAltoMax(null);
    setFiltro("");
    if (devolverFoco) boton.current?.focus();
  };
  const elegir = (i: number) => {
    const opcion = visibles[i];
    if (opcion && opcion.id !== valor) onCambio(opcion.id);
    cerrar();
  };
  /** Letras seguidas en menos de 0,6 s se juntan («ca» → Cáceres); una sola letra pasa a la siguiente que empieza por ella. */
  const saltoPorTecleo = (tecla: string) => {
    const ahora = Date.now();
    const estado = tecleo.current;
    estado.texto = ahora < estado.hasta ? estado.texto + tecla : tecla;
    estado.hasta = ahora + 600;
    const desde = estado.texto.length > 1 ? Math.max(activo, 0) : activo + 1;
    return buscarPorTecleo(visibles.map((o) => o.etiqueta), estado.texto, desde);
  };

  // Pulsar fuera cierra sin robar el foco a lo que se pulsó.
  useEffect(() => {
    if (!abierto) return;
    const fuera = (e: PointerEvent) => {
      if (raiz.current && !raiz.current.contains(e.target as Node)) cerrar(false);
    };
    document.addEventListener("pointerdown", fuera);
    return () => document.removeEventListener("pointerdown", fuera);
  }, [abierto]);

  // Con buscador, el foco pasa al campo al abrir.
  useEffect(() => {
    if (abierto && buscar) campo.current?.focus();
  }, [abierto, buscar]);

  // Al abrir: si la lista se sale de lo visible por un lado, se alinea con el otro borde del botón; si no cabe debajo
  // y arriba hay más sitio, se abre hacia arriba.
  useLayoutEffect(() => {
    if (!abierto || !caja.current || !boton.current) return;
    const r = caja.current.getBoundingClientRect();
    const b = boton.current.getBoundingClientRect();
    const zona = zonaVisible(caja.current);
    if (r.right > zona.derecha - 8 || r.left < zona.izquierda + 8) setVolteada(true);
    const abajo = zona.abajo - b.bottom - 14;
    const arriba = b.top - zona.arriba - 14;
    const subir = r.height > abajo && arriba > abajo;
    const sitio = subir ? arriba : abajo;
    setHaciaArriba(subir);
    setAltoMax(r.height > sitio ? Math.max(sitio, 160) : null);
  }, [abierto]);

  // La opción activa, siempre a la vista. Solo se desplaza la lista: scrollIntoView movería también la página.
  useLayoutEffect(() => {
    const ul = lista.current;
    const li = abierto && activo >= 0 ? ul?.children[activo] as HTMLElement | undefined : undefined;
    if (!ul || !li) return;
    if (li.offsetTop < ul.scrollTop) ul.scrollTop = li.offsetTop;
    else if (li.offsetTop + li.offsetHeight > ul.scrollTop + ul.clientHeight) ul.scrollTop = li.offsetTop + li.offsetHeight - ul.clientHeight;
  }, [abierto, activo, filtro, altoMax]);

  /** Teclas con la lista abierta, desde el botón o desde el campo de filtro. */
  const navegar = (e: KeyboardEvent<HTMLElement>) => {
    const nuevo = moverIndice(activo, visibles.length, e.key, !buscar);
    if (nuevo != null) {
      e.preventDefault();
      setActivo(nuevo);
    } else if (e.key === "Enter" || (e.key === " " && !buscar)) {
      e.preventDefault();
      if (activo >= 0) elegir(activo);
      else cerrar();
    } else if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      cerrar();
    } else if (e.key === "Tab") {
      cerrar(false);
    } else if (!buscar && imprimible(e)) {
      const i = saltoPorTecleo(e.key);
      if (i >= 0) setActivo(i);
    }
  };

  const teclaBoton = (e: KeyboardEvent<HTMLButtonElement>) => {
    if (abierto) {
      navegar(e);
      return;
    }
    if (["ArrowDown", "ArrowUp", "Enter", " "].includes(e.key)) {
      e.preventDefault();
      abrir();
    } else if (e.key === "Home" || e.key === "End") {
      e.preventDefault();
      abrir(e.key === "Home" ? 0 : opciones.length - 1);
    } else if (!buscar && imprimible(e)) {
      const i = saltoPorTecleo(e.key);
      if (i >= 0) abrir(i);
    }
  };

  return (
    <div ref={raiz} className={`desplegable desplegable-${alinear}${abierto ? " abierto" : ""}${className ? ` ${className}` : ""}`}>
      <span id={idEtiqueta} className={etiquetaVisible ? "desplegable-et" : "sr-only"}>{etiqueta}</span>
      <span className="desplegable-ancla">
      <button ref={boton} type="button" className="desplegable-boton" title={title}
        role={buscar ? undefined : "combobox"} aria-haspopup="listbox" aria-expanded={abierto} aria-controls={idLista}
        aria-labelledby={buscar ? `${idEtiqueta} ${idValor}` : idEtiqueta}
        aria-activedescendant={!buscar && abierto && activo >= 0 ? idOpcion(activo) : undefined}
        onClick={() => (abierto ? cerrar() : abrir())} onKeyDown={teclaBoton}
        onKeyUp={(e) => { if (e.key === " ") e.preventDefault(); }}>
        {actual?.muestra}
        <span id={idValor} className="desplegable-valor">{actual?.etiqueta}</span>
        <Chevron />
      </button>
      {abierto && (
        <div ref={caja} className={`desplegable-caja${volteada ? " volteada" : ""}${haciaArriba ? " arriba" : ""}`}
          style={altoMax != null ? { maxHeight: altoMax } : undefined}>
          {buscar && (
            <label className="desplegable-buscar">
              <Lupa />
              <input ref={campo} type="text" role="combobox" aria-label={buscar} aria-autocomplete="list" aria-expanded="true"
                aria-controls={idLista} aria-activedescendant={activo >= 0 ? idOpcion(activo) : undefined}
                placeholder={buscar} value={filtro} autoComplete="off" spellCheck={false}
                onChange={(e) => {
                  setFiltro(e.target.value);
                  setActivo(filtrarOpciones(opciones, e.target.value).length ? 0 : -1);
                }}
                onKeyDown={navegar} />
            </label>
          )}
          <ul ref={lista} id={idLista} role="listbox" aria-labelledby={idEtiqueta} tabIndex={-1}
            onMouseDown={(e) => e.preventDefault()}>
            {visibles.map((o, i) => (
              <li key={o.id} id={idOpcion(i)} role="option" aria-selected={o.id === valor}
                className={i === activo ? "activa" : undefined}
                onPointerMove={() => { if (i !== activo) setActivo(i); }} onClick={() => elegir(i)}>
                {o.muestra}
                <span className="desplegable-texto">
                  <span>{o.etiqueta}</span>
                  {o.detalle && <small>{o.detalle}</small>}
                </span>
                {o.id === valor && <Marca />}
              </li>
            ))}
          </ul>
          {visibles.length === 0 && (
            <p className="desplegable-vacio" role="status">{t(`Nada coincide con «${filtro}».`, `Nothing matches “${filtro}”.`)}</p>
          )}
        </div>
      )}
      </span>
    </div>
  );
}

/**
 * Buscador de texto con lupa y botón de borrar. Esc borra lo escrito (y no llega a otros atajos de la página mientras
 * haya texto). El botón nativo de borrar de los campos de búsqueda se oculta para que se vea igual en todos los navegadores.
 */
export function Buscador({ valor, onCambio, texto, etiqueta, className }: {
  valor: string;
  onCambio: (valor: string) => void;
  /** Texto de ayuda dentro del campo. */
  texto: string;
  /** Nombre que se lee en voz alta, si es distinto del texto de ayuda. */
  etiqueta?: string;
  className?: string;
}) {
  const campo = useRef<HTMLInputElement>(null);
  return (
    <div className={`buscador${valor ? " con-texto" : ""}${className ? ` ${className}` : ""}`}>
      <label className="buscador-campo">
        <Lupa />
        <span className="sr-only">{etiqueta ?? texto}</span>
        <input ref={campo} type="search" value={valor} placeholder={texto} autoComplete="off" spellCheck={false}
          onChange={(e) => onCambio(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Escape" && valor) {
              e.preventDefault();
              e.stopPropagation();
              onCambio("");
            }
          }} />
      </label>
      {valor && (
        <button type="button" className="buscador-borrar" aria-label={t("Borrar la búsqueda", "Clear the search")}
          onClick={() => { onCambio(""); campo.current?.focus(); }}>
          <Cruz />
        </button>
      )}
    </div>
  );
}
