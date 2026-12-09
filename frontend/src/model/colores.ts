import type { ClaseRentabilidad } from "../data/prediccion";
import type { Estado } from "../data/types";
import { t, td } from "../i18n";

// Mismos valores que las variables CSS de styles.css (el mapa WebGL no lee CSS).
export const C = {
  suelo: "#111214",
  superficie: "#17181b",
  contexto: "#1b1c1f",
  linea: "#26282c",
  texto: "#f1ecdf",
  texto2: "#b6b0a3",
  sinDatos: "#2b2d32",
  rayado: "#4f525a",
} as const;

/**
 * Idoneidad: verde (alta) → amarillo (media) → naranja (baja) → rojo (descartada: no viable o VAN ≤ 0).
 * Tonos validados con scripts/validate_palette.js de la skill dataviz sobre #111214, todos los pares:
 * daltonismo ΔE ≥ 11 (deutan/protan), visión normal ΔE ≥ 15,2, contraste ≥ 3:1 con el fondo.
 * Nunca va solo: cada clase lleva además su icono de barras y su nombre.
 */
export type Paleta = "normal" | "rojoVerde" | "azulAmarillo" | "daltonico";

export const PALETAS: Record<Paleta, Record<ClaseRentabilidad, string>> = {
  normal: { alta: "#40b97a", media: "#dcbc55", baja: "#e47b2f", no_rentable: "#b8383f" },
  /**
   * Modo daltónico: un solo tono (azul) que solo cambia de claridad, de claro (alta) a oscuro (no rentable). No depende
   * de distinguir colores, así que sirve para deuteranopía, protanopía y tritanopía. Validada con el validador de
   * paletas de la skill dataviz en modo ordinal sobre #111214: claridad monótona, saltos ≥ 0,06, tono único (6°) y el
   * extremo oscuro a 2,67:1 del fondo. Los iconos de barras y los nombres siguen acompañando al color.
   */
  daltonico: { alta: "#cce3fd", media: "#84b9f3", baja: "#338ced", no_rentable: "#1757ac" },
  /**
   * Rojo-verde (protanopía y deuteranopía, el daltonismo más común): azul, turquesa, ámbar y morado. Buscados en OKLCH
   * y comprobados con validate_palette.js de la skill dataviz sobre #111214, todos los pares: protan/deutan ΔE ≥ 15,3,
   * visión normal ΔE ≥ 16,4, claridad dentro de la banda oscura (0,48-0,70), croma ≥ 0,10 y contraste ≥ 3:1.
   */
  rojoVerde: { alta: "#468bfe", media: "#1cabb1", baja: "#925d0b", no_rentable: "#874f9f" },
  /**
   * Azul-amarillo (tritanopía): verde azulado, oliva, rosa y rojo. Mismo validador y mismas reglas: tritan ΔE ≥ 19,6,
   * visión normal ΔE ≥ 19,8, banda de claridad, croma ≥ 0,10 y contraste ≥ 3:1.
   */
  azulAmarillo: { alta: "#38ad93", media: "#556e1c", baja: "#bd7db7", no_rentable: "#be2b1d" },
};

/** Opciones del selector de visión del color, en el orden en que se muestran. */
export const OPCIONES_PALETA: { id: Paleta; nombre: () => string; detalle: () => string }[] = [
  { id: "normal", nombre: () => t("Color normal", "Normal colour"), detalle: () => t("Verde, amarillo, naranja y rojo", "Green, yellow, orange and red") },
  {
    id: "rojoVerde",
    nombre: () => t("Rojo-verde", "Red-green"),
    detalle: () => t("Protanopía y deuteranopía: azul, turquesa, ámbar y morado", "Protanopia and deuteranopia: blue, teal, amber and purple"),
  },
  {
    id: "azulAmarillo",
    nombre: () => t("Azul-amarillo", "Blue-yellow"),
    detalle: () => t("Tritanopía: verde azulado, oliva, rosa y rojo", "Tritanopia: blue-green, olive, pink and red"),
  },
  {
    id: "daltonico",
    nombre: () => t("Un solo tono", "Single hue"),
    detalle: () => t("Solo cambia la claridad del azul: vale para cualquier tipo", "Only the lightness of blue changes: works for any type"),
  },
];

/** Paleta guardada en el navegador (los valores antiguos o desconocidos vuelven a la normal). */
export function paletaValida(valor: string | null): Paleta {
  return OPCIONES_PALETA.some((o) => o.id === valor) ? (valor as Paleta) : "normal";
}

/** Paleta activa (la cambia aplicarPaleta). El mapa WebGL y los componentes leen estos valores. */
export const COLOR_CLASE: Record<ClaseRentabilidad, string> = { ...PALETAS.normal };

let activa: Paleta = "normal";
export const paletaActiva = (): Paleta => activa;

/** Cambia los colores de clase en todo el mapa y en las variables CSS (--alta, --media, --baja, --no-rentable). */
export function aplicarPaleta(paleta: Paleta): void {
  activa = paleta;
  Object.assign(COLOR_CLASE, PALETAS[paleta]);
  if (typeof document !== "undefined") {
    const raiz = document.documentElement;
    raiz.dataset.paleta = paleta;
    raiz.style.setProperty("--alta", COLOR_CLASE.alta);
    raiz.style.setProperty("--media", COLOR_CLASE.media);
    raiz.style.setProperty("--baja", COLOR_CLASE.baja);
    raiz.style.setProperty("--no-rentable", COLOR_CLASE.no_rentable);
  }
}

// Getters: el nombre se lee en el idioma activo cada vez que se usa NOMBRE_CLASE[clase].
export const NOMBRE_CLASE: Record<ClaseRentabilidad, string> = {
  get alta() { return t("Alta", "High"); },
  get media() { return t("Media", "Medium"); },
  get baja() { return t("Baja", "Low"); },
  get no_rentable() { return t("Descartada", "Discarded"); },
};

/** Las copias antiguas y la demo agrupaban el descarte técnico y el financiero. */
export function nombreClaseDe(clase: ClaseRentabilidad, estado?: Estado | null, legado = false): string {
  if (clase !== "no_rentable" || !legado) return NOMBRE_CLASE[clase];
  return estado ? (estado === "No viable" ? td("No viable") : t("VAN ≤ 0", "NPV ≤ 0")) : t("Descarte o VAN ≤ 0", "Discarded or NPV ≤ 0");
}

/** Número de barras encendidas del icono (como la cobertura de un móvil). */
export const BARRAS_CLASE: Record<ClaseRentabilidad, number> = {
  alta: 3,
  media: 2,
  baja: 1,
  no_rentable: 0,
};

export const ORDEN_CLASE: ClaseRentabilidad[] = ["alta", "media", "baja", "no_rentable"];

export const colorClase = (c: ClaseRentabilidad | null | undefined) => (c ? COLOR_CLASE[c] : C.sinDatos);
